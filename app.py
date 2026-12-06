import html
import os

import streamlit as st

import logic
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
.planned {display: inline-block; padding: .1rem .7rem; border-radius: 999px; border: 1px dashed #9aa0d6;
          background: #f3f4fc; color: #4b5199; font-size: .78rem; font-weight: 600;}
div[data-testid="stRadio"] label {font-weight: 600;}
div[data-testid="stRadio"] [role="radiogroup"] {background: #eceefa; padding: 4px; border-radius: 12px; gap: 2px;}
button[kind="primary"] {background-color: #5a60b0; border-color: #5a60b0; border-radius: 12px; font-weight: 600;}
button[kind="primary"]:hover {background-color: #4b5199; border-color: #4b5199;}
button[kind="secondary"] {border-radius: 12px; border-color: #d5d8ee;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-color: #e3e5f3; border-radius: 16px; background: #fff;}
button[data-baseweb="tab"] {font-weight: 600;}
</style>
""", unsafe_allow_html=True)


def secret(name):
    try:
        return st.secrets[name]
    except Exception:  # no secrets file, or name not set
        return os.getenv(name)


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
    form = store.get_form(token)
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
        elif store.save_answers(token, answers):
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
for _name in ("request", "sample"):
    if _name in st.session_state:
        st.session_state[_name] = st.session_state[_name]

st.session_state.setdefault("step", STEPS[0])
st.session_state.setdefault("run", 0)


def sample_toggled():
    st.session_state.request = logic.SAMPLE_REQUEST if st.session_state.sample else ""


def review_clicked():
    request, sample = st.session_state.get("request", ""), st.session_state.get("sample")
    key = secret("GEMINI_API_KEY")
    st.session_state.message = ""
    if not request.strip():
        st.session_state.message = "Paste a request first."
    elif not sample and not key:
        st.session_state.message = "No GEMINI_API_KEY set. See README, or turn on Sample mode."
    else:
        try:
            raw = logic.SAMPLE_ITEMS if sample else logic.ask_ai(request, key)
            st.session_state.review = logic.check_items(raw, request)
            st.session_state.source = request
            st.session_state.run += 1
            st.session_state.pop("form_token", None)
            st.session_state.step = STEPS[1]
        except Exception as error:  # keep the pasted text and allow retry
            st.session_state.message = f"The AI review failed. Please try again. ({type(error).__name__})"


def clear_clicked():
    for name in ("review", "source", "form_token"):
        st.session_state.pop(name, None)
    st.session_state.step = STEPS[0]


def go(step):
    st.session_state.step = step


st.radio("Step", STEPS, horizontal=True, key="step", label_visibility="collapsed")
step = st.session_state.step
has_review = "review" in st.session_state

if step == STEPS[0]:
    st.toggle("🧪 Sample mode (hand-written example, no AI)", key="sample", on_change=sample_toggled)
    st.text_area("Client request", key="request", height=160,
                 placeholder='For example: "Build a modern website for my bakery before Diwali"')
    st.button("🔎 Review request", type="primary", on_click=review_clicked)
    if st.session_state.get("message"):
        st.error(st.session_state.message)
    if has_review:
        st.button("🧹 Clear this review", on_click=clear_clicked)

elif not has_review:
    st.info("Start with step 1: paste a request and click Review request.")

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
        st.code("\n".join(f'{n}. [{i["priority"]}] {i["question"]}'
                          for n, i in enumerate(client, 1)) or "No open questions", language=None, wrap_lines=True)
    with right:
        st.subheader("🧠 Decisions for the team")
        for i in team:
            st.markdown(f'- {icon(i["field"])} **{i["field"]}**: {i["question"]}')
        if not team:
            st.write("None open.")
        st.markdown('<span class="planned">Planned for Round 3</span> AI options, risks and alternatives for each decision.',
                    unsafe_allow_html=True)

    st.divider()
    st.subheader("🔗 Client form")
    token = st.session_state.get("form_token")
    questions = logic.form_questions(items)
    if token is None:
        st.write("Create a private link. The client sees only the questions, with suggested answers.")
        if st.button("🔗 Create client form", type="primary", disabled=not questions):
            st.session_state.form_token = store.create_form(questions)
            st.rerun()
    else:
        link = f"{app_url()}/?form={token}" if app_url() else f"(your app link)/?form={token}"
        st.success("✅ The form is ready. Send this link to the client.")
        st.code(link, language=None, wrap_lines=True)
        st.caption("⏳ Forms are kept on the app's temporary disk and can disappear when the app "
                   "restarts. Use sample data only.")
        form = store.get_form(token)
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
                    c1.markdown(f"{icon(q['field'])} {q['text']}<br/><b>{html.escape(answer)}</b>", unsafe_allow_html=True)
                    if used:
                        c2.write("✔ Used")
                    elif c2.button("Use answer", key=f"use{run}_{n}",
                                   disabled=answer.lower() == "not sure"):
                        if item and logic.use_answer(item, answer):
                            st.session_state.run += 1
                            st.rerun()
            st.caption("Used answers become Confirmed. Approve them in step 2 before they reach the brief.")
        if st.button("🗑️ Delete this form and its answers"):
            store.delete_form(token)
            st.session_state.pop("form_token")
            st.rerun()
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
        st.markdown('<span class="planned">Planned for Round 3</span> Download the client PDF.', unsafe_allow_html=True)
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
        st.markdown('<span class="planned">Planned for Round 3</span> AI risks, alternatives and the team PDF.',
                    unsafe_allow_html=True)
