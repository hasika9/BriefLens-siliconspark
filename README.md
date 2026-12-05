# BriefLens (Round 2 starter) - Team Silicon spark

## Run it
1. `pip install -r requirements.txt`
2. Set your key. Never write it in the code or upload it.
   - Windows PowerShell: `$env:GEMINI_API_KEY="your-key"`
   - Mac/Linux: `export GEMINI_API_KEY="your-key"`
3. `python -m streamlit run app.py`

No key yet? Run step 3 and turn on **Sample mode**.

## Architecture
Browser -> app.py (screens) -> logic.py (AI call, checks, brief) -> Gemini API

## Main technical decisions
- A fixed list of fields, so missing details are not skipped.
- Code rejects quotes that are not in the request; a person approves meaning.
- Only approved Confirmed items appear as facts in the brief.
- Failed AI calls keep the pasted text.

## Services, models and libraries
Python, Streamlit, google-genai, Google Gemini API (default model `gemini-3.5-flash`,
change with GEMINI_MODEL). No external dataset. No template.

## AI assistance disclosure
Claude (AI) wrote the starter code, tests and this README. (Add your own changes and any other tools.)

## Not built yet
Saving requests (SQLite), deleting saved requests,
decision helper with risks and alternatives, client form, two PDFs.
Do not use real client data. Set APP_PASSCODE before sharing a link, or anyone
can use up your API quota.

## Deploy (Streamlit Community Cloud)
Main file: app.py. In the app's Secrets box add:

    GEMINI_API_KEY = "your-key"
    APP_PASSCODE = "your-passcode"

## Team contribution
| Member | Role | What I actually did |
|---|---|---|
| Lakshmi Sruthi Viswanadha | Research and Design Lead | Designed the workflow, installed and ran the app, tried sample requests |
| Hasika Dasari | Prototype and Presentation Lead | Set up the GitHub repository |

## User testing (fill in with real results only)
| Date | Tester (role) | Request tried | What worked | What confused them | Change made |
|---|---|---|---|---|---|
