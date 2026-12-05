import os

import streamlit as st

import logic

st.set_page_config(page_title="BriefLens", layout="wide")
st.title("BriefLens")
st.caption("Use sample text only. Remove names, phone numbers and private details: "
           "the request is sent to an AI service.")

def secret(name):
    try:
        return st.secrets[name]
    except Exception:  # no secrets file, or name not set
        return os.getenv(name)


passcode = secret("APP_PASSCODE")
if passcode and st.text_input("Team passcode", type="password") != str(passcode):
    st.info("Enter the team passcode to continue.")
    st.stop()

sample = st.toggle("Sample mode (hand-written example, no AI)")
request = st.text_area("Client request", value=logic.SAMPLE_REQUEST if sample else "")

if st.button("Review request", type="primary"):
    key = secret("GEMINI_API_KEY")
    if not request.strip():
        st.warning("Paste a request first.")
    elif not sample and not key:
        st.error("No GEMINI_API_KEY set. See README, or turn on Sample mode.")
    else:
        try:
            raw = logic.SAMPLE_ITEMS if sample else logic.ask_ai(request, key)
            st.session_state.review = logic.check_items(raw, request)
            st.session_state.source = request
            st.session_state.run = st.session_state.get("run", 0) + 1
        except Exception as error:  # keep the pasted text and allow retry
            st.error(f"The AI review failed. Please try again. ({type(error).__name__})")

if "review" in st.session_state and st.button("Clear this review"):
    del st.session_state["review"]
    st.rerun()

if "review" in st.session_state:
    items, run = st.session_state.review, st.session_state.run
    left, right = st.columns(2)
    with left:
        st.subheader("Original request")
        st.text(st.session_state.source)
        words = logic.vague_words(st.session_state.source)
        if words:
            st.warning("Vague words: " + ", ".join(words))
    with right:
        st.subheader("Review and approve")
        for n, item in enumerate(items):
            with st.container(border=True):
                st.markdown(f'**{item["label"]}: {item["field"]}**')
                if item["quote"]:
                    st.text(f'Quote: "{item["quote"]}"')
                if item["label"] == "Confirmed":
                    item["point"] = st.text_input("Point", item["point"], key=f"p{run}_{n}")
                    item["approved"] = st.checkbox("The quote supports this point", value=item.get("approved", False), key=f"a{run}_{n}")
                else:
                    item["question"] = st.text_input("Question or decision", item["question"],
                                                     key=f"q{run}_{n}")

    open_fields = [i["field"] for i in items if i["label"] != "Confirmed"]
    if open_fields:
        with st.expander("Add the client's reply"):
            field = st.selectbox("Which point does it answer?", open_fields)
            answer = st.text_area("Client's reply")
            quote = st.text_input("Exact words from the reply")
            point = st.text_input("What it confirms")
            if st.button("Use this reply"):
                item = next(i for i in items if i["field"] == field)
                if logic.confirm_from_answer(item, answer, quote, point):
                    st.session_state.run += 1  # fresh widgets
                    st.rerun()
                st.error("Fill in the point, and copy the words exactly from the reply.")

    client, team = logic.split_gaps(items)
    st.subheader("Questions for the client")
    st.caption("Use the copy icon at the top right of the box.")
    st.code("\n".join(f'{n}. [{i["priority"]}] {i["question"]}'
                      for n, i in enumerate(client, 1)) or "No open questions", language=None)
    st.subheader("Decisions for the team")
    for i in team:
        st.write(f'- {i["field"]}: {i["question"]}')

    st.subheader("Editable brief and checklist")
    draft = logic.build_brief(items)
    # A new key whenever approvals change, so the brief refreshes.
    edited = st.text_area("Edit if needed (approving more items resets edits)", draft,
                          height=420, key=f"brief{run}_{hash(draft)}")
    st.code(edited, language=None)
