# BriefLens (Round 3) - Team Silicon spark

Turns a vague client request into a clear brief. Every Confirmed point is quoted from the client,
and a person approves it. **One request, two views:** a client view and a private team view.

## Try it in 2 minutes (no key needed)
1. Open the live app link. No login is needed.
2. Turn on **Sample mode** and click **Review request**.
3. Tick **The quote supports this point**, then click **Next** through steps 3 and 4.

## Run it on your own computer
1. Install Python 3.10 or newer.
2. `pip install -r requirements.txt`
3. (Optional, for real AI) set your key. Never write it in the code or upload it.
   - Windows PowerShell: `$env:GEMINI_API_KEY="your-key"`
   - Mac/Linux: `export GEMINI_API_KEY="your-key"`
4. `python -m streamlit run app.py`
5. Tests: `python -m pytest -q`

Without a key, use **Sample mode**. Without `DATABASE_URL`, saved requests use a local SQLite file.

## How it works (4 steps)
1. **Request:** paste the client's message (up to 4000 characters).
2. **Review:** points are labelled Confirmed, Unclear or Missing, with quotes. A person approves.
3. **Ask the client:** open questions go to a copyable list or a private **client form** link.
   Team decisions are never sent to the client. The **Decision helper** suggests options and risks.
4. **Brief:** **Client view** (editable brief, client PDF) and **Team view** (quotes, decisions, team PDF).

### Saved requests
Click **Save this review** (top of the page). Saved requests appear in the sidebar. **Open** loads one,
**Delete** removes it with its client form and answers (after a confirmation). Saving again updates the same
entry, never a duplicate. After a page refresh, the same request opens again from the page link.

### Client form
The team clicks **Create client form** and sends the link. The client sees only the questions, each with
suggested answers, "Other" and "Not sure". The team clicks **Use answer**: the client's own words become a Confirmed point in the brief (the client chose them, no AI reads them). The team can untick it in step 2.

### Decision helper
For each open team decision (or one you add), the AI suggests 2 to 3 alternatives, with a benefit and a
risk, and a question to ask the client. These are always marked **unconfirmed** and never become
brief facts. The team writes its own decision after talking to the client; it appears only in the team view.

### Two PDFs
- **Client PDF:** the brief and checklist only. Nothing from the team.
- **Team PDF:** original request, quotes, decisions, unconfirmed suggestions, brief.
  (The built-in PDF font supports Latin letters only; other characters appear as "?".)

## Architecture
Browser -> app.py (screens) -> logic.py (AI calls, quote check, brief) -> Gemini API
                            -> store.py (client forms and saved requests) -> PostgreSQL (hosted) or SQLite (local)
                            -> pdf.py (client and team PDFs)

## Main technical decisions
- A fixed field list, so missing details are not skipped.
- Code rejects quotes that are not in the source; a person approves the meaning.
- Only approved Confirmed items appear as facts in the brief.
- AI suggestions from the decision helper are checked for shape and always marked unconfirmed.
- A failed AI or database call shows a message and keeps the user's work.
- The client page reads only the form's questions, never the request or team notes.
- One storage module with two back ends, using the same SQL, so tests run on SQLite and the
  live app can use a hosted PostgreSQL database.

## Deploy (Streamlit Community Cloud)
Main file: `app.py`. In the app's Secrets box add the lines below. (Optional: `APP_PASSCODE = "your-passcode"` adds a team login; leave it out for open access.)

    GEMINI_API_KEY = "your-key"
    APP_URL = "https://your-app.streamlit.app"
    DATABASE_URL = "postgresql://user:password@host:5432/dbname"

`DATABASE_URL` is a free PostgreSQL database (for example Supabase or Neon). Tables are created
automatically. Without it, saved data is kept in a local file and can be lost when the app restarts.

## Testing
- `python -m pytest -q`: automated tests for the quote check, approval, client form, saved requests
  (save twice, open, delete, refresh), decision helper cleaning, PDFs, passcode, empty and bad input.
  They do not test live AI output.
- `python evaluation/run_eval.py`: runs 10 unclear requests through BriefLens (twice) and through one plain
  AI prompt, then writes `evaluation/RESULTS.md`. Needs `GEMINI_API_KEY`. See `evaluation/` and the PDF.

## Known limits
- AI output can be wrong; every point needs a person's review.
- The vague-word list is small and fixed.
- No user accounts. Without a passcode, saved requests are visible to everyone who opens the app, so use sample data only.
- Anyone with a form link can answer that form once.
- Use sample data only: requests are sent to an AI service.

## Roadmap
1. Separate team accounts and an owner for each saved request.
2. More languages (Hindi, Telugu) for requests and PDFs.
3. Send the client form by email and notify the team when answered.
4. A larger test set and a tracked accuracy score for each model change.
5. Editable field list for other project types (apps, branding).

## AI assistance disclosure
Claude (AI) wrote the starter code, the client form, the Round 3 features, tests and this README.
Gemini is the model used inside the product.

## Team contribution
Both members contributed equally and worked together.

| Member | Role | What I actually did |
|---|---|---|
| Lakshmi Sruthi Viswanadha | Research and Design Lead | Gave the UI and UX input and researched which colour
combination works best. Talked with friends to gather their
opinions and used them to shape the design. |
| Hasika Dasari | Prototype and Presentation Lead | Built the prototype and improved the app. Set up the GitHub
repository, deployed the app on Streamlit Cloud, and set up
the database. |
