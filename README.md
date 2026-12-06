# BriefLens (Round 2) - Team Silicon spark

Turns a vague client request into a brief. Every Confirmed point is quoted from the client.

## Run it
1. `pip install -r requirements.txt`
2. Set your key. Never write it in the code or upload it.
   - Windows PowerShell: `$env:GEMINI_API_KEY="your-key"`
   - Mac/Linux: `export GEMINI_API_KEY="your-key"`
3. `python -m streamlit run app.py`

No key yet? Run step 3 and turn on **Sample mode** (a fixed example, no AI).

## How it works (4 steps)
1. **Request:** paste the client's message.
2. **Review:** points are labelled Confirmed, Unclear or Missing, with quotes. A person approves.
3. **Ask the client:** open questions go to a copyable list or a private **client form** link.
   Team decisions (such as style) are never sent to the client.
4. **Brief:** editable brief and checklist. Unapproved points show "To be confirmed".

### Client form
The team clicks **Create client form** and sends the link. The client sees only the questions,
each with suggested answers, "Other" and "Not sure". The team clicks **Use answer** to turn an
answer into a Confirmed point, then approves it in step 2. "Not sure" answers stay open.
The link holds a long random code. Forms can be deleted.

## Architecture
Browser -> app.py (screens) -> logic.py (AI call, checks, brief) -> Gemini API
                            -> store.py (SQLite: client forms and answers)

## Main technical decisions
- A fixed field list, so missing details are not skipped.
- Code rejects quotes that are not in the source; a person approves the meaning.
- Only approved Confirmed items appear as facts in the brief.
- A failed AI call keeps the pasted text.
- The client page reads only the form's questions, never the request or team notes.

## Services, models and libraries
Python, Streamlit, google-genai, sqlite3 (built in), Google Gemini API
(default `gemini-3.5-flash`, change with GEMINI_MODEL). No external dataset. No template.

## Deploy (Streamlit Community Cloud)
Main file: `app.py`. In the app's Secrets box add:

    GEMINI_API_KEY = "your-key"
    APP_PASSCODE = "your-passcode"

Optional: `APP_URL = "https://your-app.streamlit.app"` if the form link shows "(your app link)".

## Limits
- Form data is stored in a local SQLite file. On Streamlit Community Cloud it can be lost
  when the app restarts. Use sample data only; move to a hosted database for real clients.
- Anyone with a form link can answer that form once.
- Not built yet: saved request history, decision helper with risks and alternatives, two PDFs.

## AI assistance disclosure
Claude (AI) wrote the starter code, the form feature, the new screens, tests and this README.

## Team contribution
Both members contributed equally and worked together.

| Member | Role | What I actually did |
|---|---|---|
| Lakshmi Sruthi Viswanadha | Research and Design Lead | Shared equally: [edit to what you really did] |
| Hasika Dasari | Prototype and Presentation Lead | Shared equally: [edit to what you really did] |

## User testing
No structured testing yet. [Add date, tester role, request tried, what worked, what confused them, change made.]
