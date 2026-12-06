"""Tiny SQLite storage for client forms and their answers."""
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing

DB = os.getenv("BRIEFLENS_DB", "briefs.db")


def _connect():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS forms (token TEXT PRIMARY KEY, "
                 "created REAL, questions TEXT, answers TEXT)")
    return conn


def create_form(questions):
    """Save the client questions and return a long random token for the link."""
    token = secrets.token_urlsafe(16)
    with closing(_connect()) as conn, conn:
        conn.execute("INSERT INTO forms VALUES (?, ?, ?, NULL)",
                     (token, time.time(), json.dumps(questions)))
    return token


def get_form(token):
    with closing(_connect()) as conn:
        row = conn.execute("SELECT questions, answers FROM forms WHERE token = ?",
                           (token,)).fetchone()
    if not row:
        return None
    return {"questions": json.loads(row[0]),
            "answers": json.loads(row[1]) if row[1] else None}


def save_answers(token, answers):
    """Save once. Returns False if the form does not exist or was already answered."""
    with closing(_connect()) as conn, conn:
        done = conn.execute("UPDATE forms SET answers = ? WHERE token = ? AND answers IS NULL",
                            (json.dumps(answers), token)).rowcount
    return done == 1


def delete_form(token):
    with closing(_connect()) as conn, conn:
        conn.execute("DELETE FROM forms WHERE token = ?", (token,))
