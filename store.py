"""Storage for client forms and saved requests.

If DATABASE_URL is set (a hosted PostgreSQL database, for example Supabase or Neon),
data survives app restarts. Otherwise a local SQLite file is used, which can be lost
when the app restarts. Both use the same SQL, so behaviour is the same.
"""
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing

DB = os.getenv("BRIEFLENS_DB", "briefs.db")
DATABASE_URL = os.getenv("DATABASE_URL", "")  # app.py may set this from the app secrets

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS forms (token TEXT PRIMARY KEY, created DOUBLE PRECISION, "
    "questions TEXT, answers TEXT)",
    "CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, created DOUBLE PRECISION, "
    "updated DOUBLE PRECISION, request TEXT, data TEXT, form_token TEXT)",
]


def is_permanent():
    """True when a hosted database is configured."""
    return bool(DATABASE_URL)


def _run(sql, params=(), fetch=None):
    """Run one statement. fetch: None, 'one' or 'all'. Returns (rows, rowcount)."""
    if DATABASE_URL:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=10)
        sql = sql.replace("?", "%s")
    else:
        conn = sqlite3.connect(DB, timeout=10)
    with closing(conn):
        with conn:  # commits on success, rolls back on error
            cur = conn.cursor()
            for statement in SCHEMA:
                cur.execute(statement)
            cur.execute(sql, params)
            rows = cur.fetchone() if fetch == "one" else cur.fetchall() if fetch == "all" else None
            return rows, cur.rowcount


# ------------------------------------------------------------------ client forms
def create_form(questions):
    """Save the client questions and return a long random token for the link."""
    token = secrets.token_urlsafe(16)
    _run("INSERT INTO forms VALUES (?, ?, ?, NULL)", (token, time.time(), json.dumps(questions)))
    return token


def get_form(token):
    row, _ = _run("SELECT questions, answers FROM forms WHERE token = ?", (token,), "one")
    if not row:
        return None
    return {"questions": json.loads(row[0]),
            "answers": json.loads(row[1]) if row[1] else None}


def save_answers(token, answers):
    """Save once. Returns False if the form does not exist or was already answered."""
    _, done = _run("UPDATE forms SET answers = ? WHERE token = ? AND answers IS NULL",
                   (json.dumps(answers), token))
    return done == 1


def delete_form(token):
    _run("DELETE FROM forms WHERE token = ?", (token,))


# ---------------------------------------------------------------- saved requests
def save_request(request, data, form_token=None, request_id=None):
    """Create a saved request, or update it when request_id exists. Returns the id.

    Saving twice never makes a duplicate: the same id is updated.
    """
    now = time.time()
    if request_id:
        _, done = _run("UPDATE requests SET updated = ?, request = ?, data = ?, form_token = ? "
                       "WHERE id = ?", (now, request, json.dumps(data), form_token, request_id))
        if done == 1:
            return request_id
    request_id = secrets.token_urlsafe(9)
    _run("INSERT INTO requests VALUES (?, ?, ?, ?, ?, ?)",
         (request_id, now, now, request, json.dumps(data), form_token))
    return request_id


def list_requests(limit=20):
    rows, _ = _run("SELECT id, updated, request FROM requests ORDER BY updated DESC LIMIT ?",
                   (limit,), "all")
    return [{"id": r[0], "updated": r[1], "request": r[2]} for r in rows]


def get_request(request_id):
    row, _ = _run("SELECT request, data, form_token FROM requests WHERE id = ?",
                  (request_id,), "one")
    if not row:
        return None
    return {"request": row[0], "data": json.loads(row[1]), "form_token": row[2]}


def delete_request(request_id):
    """Delete a saved request and its client form with the answers."""
    row, _ = _run("SELECT form_token FROM requests WHERE id = ?", (request_id,), "one")
    if row and row[0]:
        delete_form(row[0])
    _run("DELETE FROM requests WHERE id = ?", (request_id,))
