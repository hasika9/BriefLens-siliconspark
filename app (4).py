import html
import logging
import os
import time

import streamlit as st

import logic
import pdf
import store

st.set_page_config(page_title="BriefLens", page_icon="🔍", layout="wide")

STEPS = ["📝 1. Request", "🔎 2. Review", "💬 3. Ask the client", "📄 4. Brief"]
OTHER, NOT_SURE = "Other (write below)", "Not sure"
BADGES = {"Confirmed": ("#2f5d46", "#e3efe6", "✔"), "Unclear": ("#7a5c1e", "#f6ecd6", "⚠"),
          "Missing": ("#8a4355", "#f6e2e8", "?")}
ICONS = {"Project type": "🧩", "Pages": "📑", "Features": "⚙️", "Content provider": "🖼️",
         "Deadline": "📅", "Budget": "💰", "Hosting and domain": "🌐",
         "Definition of done": "🏁", "Style and design": "🎨"}


def icon(field):
    return ICONS.get(field, "•")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp {font-family: 'Inter', system-ui, sans-serif;}
.block-container {max-width: 1100px; padding-top: 3.5rem;}
.hero {display: flex; align-items: center; gap: .9rem; background: #ffffff; color: #23264a;
       padding: 1.1rem 1.4rem; border-radius: 16px; margin-bottom: 1.2rem; border: 1px solid #e3e5f3;}
.hero .logo {width: 42px; height: 42px; border-radius: 12px; background: #5a60b0; color: #fff;
             display: flex; align-items: center; justify-content: center; font-size: 1.3rem; flex: 0 0 42px;}
.hero .title {font-size: 1.6rem; font-weight: 700; line-height: 1.2; letter-spacing: -0.01em;}
.hero .sub {color: #5d6285; margin-top: .15rem;}
.badge {display: inline-block; padding: .12rem .7rem; border-radius: 999px;
        font-size: .8rem; font-weight: 600; margin-right: .5rem;}
.quote {border-left: 3px solid #9aa0d6; padding: .3rem .8rem; margin: .3rem 0 .6rem;
        background: #eceefa; border-radius: 0 8px 8px 0; color: #23264a; font-style: italic;}
.pill {display: inline-block; padding: .25rem .8rem .25rem .4rem; border-radius: 999px; margin: .15rem .4rem .15rem 0;
       background: #fff; border: 1px solid #e3e5f3; font-size: .85rem;}
.unconf {display: inline-block; padding: .1rem .7rem; border-radius: 999px; border: 1px dashed #c9a24a;
         background: #fbf5e4; color: #6b4a00; font-size: .78rem; font-weight: 600;}
.planned {display: inline-block; padding: .1rem .7rem; border-radius: 999px; border: 1px dashed #9aa0d6;
          background: #f3f4fc; color: #4b5199; font-size: .78rem; font-weight: 600;}
div[data-testid="stRadio"] label {font-weight: 600;}
div[data-testid="stRadio"] [role="radiogroup"] {background: #eceefa; padding: 4px; border-radius: 12px; gap: 2px;}
button[kind="primary"] {background-color: #5a60b0; border-color: #5a60b0; border-radius: 12px; font-weight: 600;}
button[kind="primary"]:hover {background-color: #4b5199; border-color: #4b5199;}
button[kind="secondary"] {border-radius: 12px; border-color: #d5d8ee;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-color: #e3e5f3; border-radius: 16px; background: #fff;}
button[data-baseweb="tab"] {font-weight: 600;}
/* Always look light, even when the browser or Streamlit uses a dark theme. */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background: #f7f7fc !important; color: #23264a !important;}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {background: #eceefa !important;}
.stApp p, .stApp span, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp small, .stApp div[data-testid="stMarkdownContainer"], .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stWidgetLabel"] * {color: #23264a;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {color: #5d6285 !important;}
[data-testid="stHeader"] * {color: #23264a !important; fill: #23264a !important;}
.stApp input, .stApp textarea, .stApp [data-baseweb="input"], .stApp [data-baseweb="textarea"],
.stApp [data-baseweb="base-input"] {background: #ffffff !important; color: #23264a !important;}
.stApp [data-baseweb="tab-list"], .stApp [data-testid="stCode"], .stApp pre, .stApp code {background: #eceefa !important; color: #23264a !important;}
.stApp button[kind="secondary"], .stApp [data-testid="stDownloadButton"] button {background: #ffffff !important; color: #23264a !important;}
[data-testid="stCodeBlock"], [data-testid="stCodeBlock"] pre {background: #eceefa !important;}
[data-testid="stCodeBlock"] button, [data-testid="stCodeCopyButton"] {background: #ffffff !important; color: #23264a !important; border: 1px solid #c4c8e2 !important; border-radius: 8px !important; opacity: 1 !important;}
[data-testid="stCodeBlock"] button svg, [data-testid="stCodeCopyButton"] svg {color: #23264a !important; fill: #23264a !important; stroke: #23264a !important;}
[data-testid="stExpander"] {background: #ffffff; border: 1px solid #e3e5f3 !important; border-radius: 12px;}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {color: #23264a !important;}
.stApp button[kind="primary"], .stApp button[kind="primary"] * {color: #ffffff !important;}
[data-testid="stAlert"], [data-testid="stAlert"] > div {background: #eceefa !important; border: 1px solid #d5d8ee; border-radius: 12px;}
[data-testid="stAlert"] *, [data-testid="stAlert"] p {color: #23264a !important;}
[data-testid="stRadio"] label, [data-testid="stRadio"] label * {color: #23264a !important;}
[data-testid="stRadio"] [data-baseweb="radio"] > div:first-child {background: #ffffff !important; border-color: #9aa0d6 !important;}
[data-testid="stRadio"] [data-baseweb="radio"] > div:first-child > div {background: #5a60b0 !important;}
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label *, [data-testid="stToggle"] label * {color: #23264a !important;}
[data-testid="stCheckbox"] [data-baseweb="checkbox"] > span:first-child {border-color: #9aa0d6 !important;}
</style>
""", unsafe_allow_html=True)


def secret(name):
    try:
        return st.secrets[name]
    except Exception:  # no secrets file, or name not set
        return os.getenv(name)


store.DATABASE_URL = secret("DATABASE_URL") or ""


def hero(title, sub):
    st.markdown(f'<div class="hero"><div class="logo">🔍</div><div><div class="title">{html.escape(title)}</div>'
                f'<div class="sub">{html.escape(sub)}</div></div></div>', unsafe_allow_html=True)


def badge(label):
    color, bg, symbol = BADGES[label]
    return f'<span class="badge" style="color:{color};background:{bg}">{symbol} {label}</span>'


def app_url():
    base = secret("APP_URL")
    if not base:
        try:
            base = st.context.url
        except Exception:
            base = ""
    return str(base or "").split("?")[0].rstrip("/")


# ---------------------------------------------------------------- client page
def client_view(token):
    """What the client sees: only the questions, nothing from the team."""
    hero("💬 A few quick questions", "Pick the closest answer. It takes about two minutes.")
    try:
        form = store.get_form(token)
    except Exception:
        st.error("The form could not be loaded right now. Please try again in a minute.")
        return
    if form is None:
        st.error("This link is not valid, or the form was deleted.")
        return
    if form["answers"] is not None:
        st.success("🎉 Thank you! Your answers have been sent.")
        return
    with st.form("client_form"):
        picked = []
        for n, q in enumerate(form["questions"]):
            with st.container(border=True):
                st.markdown(f"**{icon(q['field'])} {n + 1}. {q['text']}**")
                choice = st.radio("Choose one", q["options"] + [OTHER, NOT_SURE], index=None,
                                  key=f"c{n}", label_visibility="collapsed")
                other = st.text_input("If you chose Other, write your answer here",
                                      max_chars=300, key=f"o{n}")
            picked.append((q["field"], choice, other.strip()))
        sent = st.form_submit_button("📨 Send my answers", type="primary")
    if sent:
        answers, problem = {}, False
        for field, choice, other in picked:
            if choice is None or (choice == OTHER and not other):
                problem = True
            answers[field] = other if choice == OTHER else choice
        if problem:
            st.warning("Please answer every question. If you chose Other, write your answer.")
        else:
            try:
                saved = store.save_answers(token, answers)
            except Exception:
                st.error("Your answers could not be saved right now. Please try again in a minute.")
                return
            if saved:
                st.rerun()
            else:
                st.error("These answers could not be saved. Please ask your contact for a new link.")


token = st.query_params.get("form")
if token:
    client_view(str(token))
    st.stop()

# ------------------------------------------------------------------ team page
hero("BriefLens", "One request, two views. Every confirmed point is quoted.")
st.caption("🔒 Use sample text only. Remove names, phone numbers and private details: "
           "the request is sent to an AI service.")

passcode = secret("APP_PASSCODE")
if passcode and st.text_input("Team passcode", type="password") != str(passcode):
    st.info("Enter the team passcode to continue.")
    st.stop()

# Streamlit forgets widgets that are not on screen, so keep these between steps.
for _name in ("request", "sample", "newdec"):
    if _name in st.session_state:
        st.session_state[_name] = st.session_state[_name]

st.session_state.setdefault("step", STEPS[0])
st.session_state.setdefault("run", 0)
st.session_state.setdefault("helper", {})
st.session_state.setdefault("decided", {})
st.session_state.setdefault("extra", [])


def sample_toggled():
    st.session_state.request = logic.SAMPLE_REQUEST if st.session_state.sample else ""


def reset_review():
    for name in ("review", "source", "form_token", "request_id", "confirm_delete"):
        st.session_state.pop(name, None)
    st.session_state.helper, st.session_state.decided, st.session_state.extra = {}, {}, []
    st.query_params.pop("r", None)


def review_clicked():
    request, sample = st.session_state.get("request", ""), st.session_state.get("sample")
    key = secret("GEMINI_API_KEY")
    st.session_state.message = ""
    if not request.strip():
        st.session_state.message = "Paste a request first."
    elif len(request) > logic.MAX_REQUEST:
        st.session_state.message = f"The request is too long. Please keep it under {logic.MAX_REQUEST} characters."
    elif not sample and not key:
        st.session_state.message = "No GEMINI_API_KEY set. See README, or turn on Sample mode."
    else:
        try:
            raw = logic.SAMPLE_ITEMS if sample else logic.ask_ai(request, key)
            reviewed = logic.check_items(raw, request)
        except Exception as error:  # keep the pasted text and allow retry
            st.session_state.message = f"The AI review failed. Please try again. ({type(error).__name__})"
            return
        reset_review()
        st.session_state.review = reviewed
        st.session_state.source = request
        st.session_state.run += 1
        st.session_state.step = STEPS[1]


def clear_clicked():
    reset_review()
    st.session_state.step = STEPS[0]


def go(step):
    st.session_state.step = step


def open_saved(request_id):
    try:
        record = store.get_request(request_id)
    except Exception:
        record = None
    if not record or not isinstance(record["data"].get("items"), list):
        st.session_state.message = "That saved request could not be opened. It may have been deleted."
        st.query_params.pop("r", None)
        return
    data = record["data"]
    reset_review()
    st.session_state.request, st.session_state.sample = record["request"], False
    st.session_state.review, st.session_state.source = data["items"], record["request"]
    st.session_state.helper = data.get("helper", {})
    st.session_state.decided = data.get("decided", {})
    st.session_state.extra = data.get("extra", [])
    if record["form_token"]:
        st.session_state.form_token = record["form_token"]
    st.session_state.request_id = request_id
    st.query_params["r"] = request_id
    st.session_state.run += 1
    st.session_state.step = STEPS[1]
    st.session_state.message = ""


def ask_delete(request_id):
    st.session_state.confirm_delete = request_id


def cancel_delete():
    st.session_state.pop("confirm_delete", None)


def delete_saved(request_id):
    try:
        store.delete_request(request_id)
    except Exception:
        st.session_state.message = "The saved request could not be deleted. Please try again."
        return
    if st.session_state.get("request_id") == request_id:
        reset_review()
        st.session_state.step = STEPS[0]
    st.session_state.pop("confirm_delete", None)


# Open a saved request after a page refresh (the link keeps ?r=<id>).
if "restored" not in st.session_state:
    st.session_state.restored = True
    if st.query_params.get("r") and "review" not in st.session_state:
        open_saved(str(st.query_params["r"]))

# ------------------------------------------------------------ saved requests
with st.sidebar:
    st.markdown("### 📚 Saved requests")
    st.caption("✅ Kept permanently." if store.is_permanent()
               else "⏳ Temporary: can be lost when the app restarts.")
    try:
        saved_list = store.list_requests()
    except Exception as error:
        logging.exception("list_requests failed")
        saved_list = None
        st.warning(f"Saved requests could not be loaded right now ({type(error).__name__}).")
    if saved_list == []:
        st.caption("Nothing saved yet. Review a request, then click Save.")
    for rec in saved_list or []:
        label = " ".join(rec["request"].split())[:40] or "(empty)"
        with st.container(border=True):
            st.markdown(f"**{html.escape(label)}**", unsafe_allow_html=True)
            st.caption(time.strftime("%d %b %Y, %H:%M", time.gmtime(rec["updated"])) + " UTC")
            if st.session_state.get("confirm_delete") == rec["id"]:
                st.warning("Delete this request and its client form?")
                a, b = st.columns(2)
                a.button("Yes, delete", key=f"yes{rec['id']}", on_click=delete_saved, args=(rec["id"],))
                b.button("Cancel", key=f"no{rec['id']}", on_click=cancel_delete)
            else:
                a, b = st.columns(2)
                a.button("Open", key=f"open{rec['id']}", on_click=open_saved, args=(rec["id"],))
                b.button("🗑️ Delete", key=f"del{rec['id']}", on_click=ask_delete, args=(rec["id"],))

save_slot = st.container()
st.radio("Step", STEPS, horizontal=True, key="step", label_visibility="collapsed")
step = st.session_state.step
has_review = "review" in st.session_state

if step == STEPS[0]:
    st.toggle("🧪 Sample mode (hand-written example, no AI)", key="sample", on_change=sample_toggled)
    st.text_area("Client request", key="request", height=160, max_chars=logic.MAX_REQUEST,
                 placeholder='For example: "Build a modern website for my bakery before Diwali"')
    st.button("🔎 Review request", type="primary", on_click=review_clicked)
    if st.session_state.get("message"):
        st.error(st.session_state.message)
    if has_review:
        st.button("🧹 Clear this review", on_click=clear_clicked)

elif not has_review:
    st.info("Start with step 1: paste a request and click Review request.")
    if st.session_state.get("message"):
        st.error(st.session_state.message)

elif step == STEPS[1]:
    items, run = st.session_state.review, st.session_state.run
    counts = {lab: sum(i["label"] == lab for i in items) for lab in BADGES}
    st.markdown("".join(f'<span class="pill">{badge(l)} {n}</span>' for l, n in counts.items()),
                unsafe_allow_html=True)
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.subheader("📨 Original request")
        with st.container(border=True):
            st.write(st.session_state.source)
        words = logic.vague_words(st.session_state.source)
        if words:
            st.warning("🌫️ Vague words: " + ", ".join(words))
    with right:
        st.subheader("🔎 Review and approve")
        st.caption("☑ Tick a box only if the quoted words really support the point.")
        for n, item in enumerate(items):
            with st.container(border=True):
                st.markdown(f'{badge(item["label"])} **{icon(item["field"])} {html.escape(item["field"])}**',
                            unsafe_allow_html=True)
                if item["quote"]:
                    st.markdown(f'<div class="quote">&ldquo;{html.escape(item["quote"])}&rdquo;</div>',
                                unsafe_allow_html=True)
                if item.get("answer"):
                    st.caption("💬 Source: the client's answer")
                if item["label"] == "Confirmed":
                    item["point"] = st.text_input("Point", item["point"], key=f"p{run}_{n}")
                    item["approved"] = st.checkbox("The quote supports this point",
                                                   value=item.get("approved", False), key=f"a{run}_{n}")
                else:
                    item["question"] = st.text_input("Question or decision", item["question"],
                                                     key=f"q{run}_{n}")
    st.button("Next: ask the client  →", type="primary", on_click=go, args=(STEPS[2],))

elif step == STEPS[2]:
    items, run = st.session_state.review, st.session_state.run
    client, team = logic.split_gaps(items)
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("💬 Questions for the client")
        st.caption("Copy these, or send the form below.")
        PRIORITY = {"High": ("#8a2f45", "#f8e3e8"), "Medium": ("#6b4a00", "#f8edd0")}
        if not client:
            st.write("No open questions.")
        for n, i in enumerate(client, 1):
            color, bg = PRIORITY.get(i["priority"], PRIORITY["High"])
            st.markdown(f'<div style="display:flex;gap:.6rem;align-items:flex-start;margin:.35rem 0;">'
                        f'<span class="badge" style="color:{color};background:{bg};margin:0;flex:0 0 auto;">'
                        f'{html.escape(i["priority"])}</span><span>{n}. {html.escape(i["question"])}</span></div>',
                        unsafe_allow_html=True)
        with st.expander("📋 Copy as plain text"):
            st.code("\n".join(f'{n}. [{i["priority"]}] {i["question"]}' for n, i in enumerate(client, 1))
                    or "No open questions", language=None, wrap_lines=True)
    with right:
        st.subheader("🧠 Decisions for the team")
        for i in team:
            st.markdown(f'- {icon(i["field"])} **{i["field"]}**: {i["question"]}')
        for e in st.session_state.extra:
            st.markdown(f"- ✏️ **{html.escape(e)}**")
        if not team and not st.session_state.extra:
            st.write("None open. You can add one below.")
        st.text_input("Add a decision to think about (for example: Logo)", key="newdec", max_chars=60)

        def add_decision():
            text = " ".join(st.session_state.get("newdec", "").split())
            if text and text not in st.session_state.extra and len(st.session_state.extra) < 5:
                st.session_state.extra.append(text)
            st.session_state.newdec = ""
        st.button("➕ Add decision", on_click=add_decision)

    decisions = logic.decision_list(items, st.session_state.extra)
    st.subheader("💡 Decision helper")
    st.markdown('<span class="unconf">AI suggestion · unconfirmed</span> Options and risks to discuss '
                'with the client. Nothing here goes into the brief as a fact.', unsafe_allow_html=True)
    if not decisions:
        st.caption("No open team decisions. Add one above to get suggestions.")
    elif st.button("💡 Suggest options and risks"):
        key, sample = secret("GEMINI_API_KEY"), st.session_state.get("sample")
        if not sample and not key:
            st.error("No GEMINI_API_KEY set. See README, or turn on Sample mode.")
        else:
            try:
                with st.spinner("Thinking..."):
                    raw = logic.SAMPLE_HELPER if sample else logic.ask_helper(
                        st.session_state.source, decisions, key)
                new = logic.clean_helper(raw, decisions)
                if new:
                    st.session_state.helper.update(new)
                else:
                    st.warning("The AI gave no usable suggestions. Please try again.")
            except Exception as error:
                st.error(f"The suggestions failed. Please try again. ({type(error).__name__})")
    for d in decisions:
        h = st.session_state.helper.get(d["field"])
        if h:
            with st.container(border=True):
                st.markdown(f'**{html.escape(d["field"])}** <span class="unconf">unconfirmed</span>',
                            unsafe_allow_html=True)
                for a in h["alternatives"]:
                    st.markdown(f'**{html.escape(a["name"])}**  \n✔ {html.escape(a["good"])}  \n'
                                f'⚠ {html.escape(a["risk"])}')
                if h["discuss"]:
                    st.caption("💬 Ask the client: " + h["discuss"])
        if d["field"] in st.session_state.helper or d["field"] in st.session_state.extra:
            st.session_state.decided[d["field"]] = st.text_input(
                f'Our decision: {d["field"]}', st.session_state.decided.get(d["field"], ""),
                key=f'dec{run}_{d["field"]}', max_chars=200,
                help="Write this after talking to the client. It appears only in the team notes.")

    st.divider()
    st.subheader("🔗 Client form")
    token = st.session_state.get("form_token")
    questions = logic.form_questions(items)
    if token is None:
        st.write("Create a private link. The client sees only the questions, with suggested answers.")
        if st.button("🔗 Create client form", type="primary", disabled=not questions):
            try:
                st.session_state.form_token = store.create_form(questions)
                st.rerun()
            except Exception:
                st.error("The form could not be created right now. Please try again.")
        if not questions:
            st.caption("There are no open client questions, so no form is needed.")
    else:
        link = f"{app_url()}/?form={token}" if app_url() else f"(your app link)/?form={token}"
        st.success("✅ The form is ready. Send this link to the client.")
        st.code(link, language=None, wrap_lines=True)
        if not store.is_permanent():
            st.caption("⏳ Forms are kept on the app's temporary disk and can disappear when the app "
                       "restarts. Use sample data only.")
        try:
            form = store.get_form(token)
        except Exception:
            form = None
            st.warning("The form could not be loaded right now. Click Refresh to try again.")
            st.button("🔄 Refresh")
        if form is None:
            st.warning("This form is no longer stored.")
        elif form["answers"] is None:
            st.info("⏳ No answers yet. Click Refresh after the client sends them.")
            st.button("🔄 Refresh")
        else:
            st.markdown("**📥 Client answers**")
            for n, q in enumerate(form["questions"]):
                answer = form["answers"].get(q["field"], "")
                item = next((i for i in items if i["field"] == q["field"]), None)
                used = bool(item and item.get("answer"))
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1], vertical_alignment="center")
                    c1.markdown(f"{icon(q['field'])} {html.escape(q['text'])}<br/><b>{html.escape(answer)}</b>",
                                unsafe_allow_html=True)
                    if used:
                        c2.write("✔ Used")
                    elif c2.button("Use answer", key=f"use{run}_{n}",
                                   disabled=answer.lower() == "not sure"):
                        if item and logic.use_answer(item, answer):
                            st.session_state.run += 1
                            st.rerun()
            st.caption("Used answers become Confirmed and go into the brief. You can untick one in step 2.")
        if st.button("🗑️ Delete this form and its answers"):
            try:
                store.delete_form(token)
                st.session_state.pop("form_token")
                st.rerun()
            except Exception:
                st.error("The form could not be deleted right now. Please try again.")
    st.button("Next: brief  →", type="primary", on_click=go, args=(STEPS[3],))

else:
    items, run = st.session_state.review, st.session_state.run
    client_tab, team_tab = st.tabs(["👤 Client view", "👥 Team view"])
    draft = logic.build_brief(items)
    with client_tab:
        st.subheader("📄 Editable brief and checklist")
        st.caption("Only approved, Confirmed points appear as facts. Everything else is To be confirmed.")
        # A new key whenever approvals change, so the brief refreshes.
        edited = st.text_area("Edit if needed (approving more items resets edits)", draft,
                              height=420, key=f"brief{run}_{hash(draft)}")
        st.caption("Copy with the icon at the top right of the box.")
        st.code(edited, language=None, wrap_lines=True)
        st.download_button("⬇️ Download client PDF", pdf.client_pdf(items), "client-brief.pdf",
                           "application/pdf", key="dl_client")
    with team_tab:
        st.subheader("🔒 Private team notes")
        st.caption("Never shared with the client.")
        for i in items:
            if i["label"] != "Confirmed" or i["quote"]:
                with st.container(border=True):
                    st.markdown(f'{badge(i["label"])} **{icon(i["field"])} {html.escape(i["field"])}**',
                                unsafe_allow_html=True)
                    if i["quote"]:
                        st.markdown(f'<div class="quote">&ldquo;{html.escape(i["quote"])}&rdquo;</div>',
                                    unsafe_allow_html=True)
        for field, h in st.session_state.helper.items():
            with st.container(border=True):
                st.markdown(f'💡 **{html.escape(field)}** <span class="unconf">AI suggestion · unconfirmed</span>',
                            unsafe_allow_html=True)
                for a in h["alternatives"]:
                    st.markdown(f'- **{html.escape(a["name"])}**: {html.escape(a["good"])} '
                                f'Risk: {html.escape(a["risk"])}')
                if st.session_state.decided.get(field, "").strip():
                    st.markdown("✅ **Team decision:** " + html.escape(st.session_state.decided[field]))
        st.download_button("⬇️ Download team PDF",
                           pdf.team_pdf(items, st.session_state.source, st.session_state.helper,
                                        st.session_state.decided),
                           "team-notes.pdf", "application/pdf", key="dl_team")

# ------------------------------------------------------------------ save bar
if "review" in st.session_state:
    with save_slot:
        c1, c2 = st.columns([1, 3], vertical_alignment="center")
        if c1.button("💾 Save this review"):
            try:
                rid = store.save_request(
                    st.session_state.source,
                    {"items": st.session_state.review, "helper": st.session_state.helper,
                     "decided": st.session_state.decided, "extra": st.session_state.extra},
                    st.session_state.get("form_token"), st.session_state.get("request_id"))
                st.session_state.request_id = rid
                st.query_params["r"] = rid
                st.session_state.saved_note = "✅ Saved. It is listed in the sidebar."
            except Exception as error:
                logging.exception("save_request failed")
                st.session_state.saved_note = (f"⚠️ Could not save right now ({type(error).__name__}). "
                                               "Please try again.")
        c2.caption(st.session_state.pop("saved_note", "") or
                   ("Saved before. Click Save to update it." if st.session_state.get("request_id")
                    else "Not saved yet. Unsaved work is lost if you refresh."))
