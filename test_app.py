from streamlit.testing.v1 import AppTest

import logic
import store


def test_invented_quote_is_rejected():
    out = logic.check_items([{"field": "Budget", "label": "Confirmed", "point": "5000",
                              "quote": "5000 rupees"}], "I need a website")
    assert next(i for i in out if i["field"] == "Budget")["label"] == "Missing"
    assert len(out) == len(logic.FIELDS)


def test_partial_word_is_not_a_quote():
    assert not logic.quote_exists("web", "I need a website")


def test_only_approved_items_reach_brief():
    items = logic.check_items(logic.SAMPLE_ITEMS, logic.SAMPLE_REQUEST)
    assert "A website" not in logic.build_brief(items)
    items[0]["approved"] = True
    assert "Project type: A website" in logic.build_brief(items)


def start_sample():
    at = AppTest.from_file("app.py").run()
    at.toggle[0].set_value(True).run()
    at.button[0].click().run()
    assert not at.exception
    return at


def test_screen_in_sample_mode():
    at = start_sample()
    assert at.radio[0].value == "🔎 2. Review"
    at.checkbox[0].check().run()
    at.radio[0].set_value("📄 4. Brief").run()
    assert "Project type: A website" in at.text_area[-1].value


def test_request_survives_changing_steps():
    at = start_sample()
    at.radio[0].set_value("💬 3. Ask the client").run()
    at.radio[0].set_value("📝 1. Request").run()
    assert at.text_area[0].value == logic.SAMPLE_REQUEST


def test_client_reply_needs_exact_quote_and_approval():
    items = logic.check_items(logic.SAMPLE_ITEMS, logic.SAMPLE_REQUEST)
    budget = next(i for i in items if i["field"] == "Budget")
    assert not logic.confirm_from_answer(budget, "Around 10000", "20000", "20000")
    assert logic.confirm_from_answer(budget, "Around 10000", "10000", "About 10000")
    assert "About 10000" not in logic.build_brief(items)


def test_passcode_blocks_screen(monkeypatch):
    monkeypatch.setenv("APP_PASSCODE", "abc")
    at = AppTest.from_file("app.py").run()
    assert not at.button
    at.text_input[0].input("abc").run()
    assert at.button


def test_form_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", str(tmp_path / "t.db"))
    items = logic.check_items(logic.SAMPLE_ITEMS, logic.SAMPLE_REQUEST)
    questions = logic.form_questions(items)
    assert "Style and design" not in [q["field"] for q in questions]  # team decision
    assert all(q["options"] for q in questions)
    token = store.create_form(questions)
    assert len(token) >= 20
    assert store.get_form("wrong") is None
    assert store.save_answers(token, {"Budget": "Rs 10,000 to Rs 50,000", "Deadline": "Not sure"})
    assert not store.save_answers(token, {"Budget": "changed"})  # only once
    form = store.get_form(token)
    budget = next(i for i in items if i["field"] == "Budget")
    assert logic.use_answer(budget, form["answers"]["Budget"])
    deadline = next(i for i in items if i["field"] == "Deadline")
    assert not logic.use_answer(deadline, form["answers"]["Deadline"])  # "Not sure" stays open
    assert "(client answer)" not in logic.build_brief(items)  # not approved yet
    budget["approved"] = True
    assert "Budget: Rs 10,000 to Rs 50,000 (client answer)" in logic.build_brief(items)
    store.delete_form(token)
    assert store.get_form(token) is None


def test_client_page_shows_only_questions(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", str(tmp_path / "t.db"))
    monkeypatch.setenv("APP_PASSCODE", "secret-pass")
    items = logic.check_items(logic.SAMPLE_ITEMS, logic.SAMPLE_REQUEST)
    token = store.create_form(logic.form_questions(items))
    at = AppTest.from_file("app.py")
    at.query_params["form"] = token
    at.run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "Style and design" not in page and logic.SAMPLE_REQUEST not in page
    assert not at.text_input[0].label.lower().startswith("team passcode")
    for radio in at.radio:
        radio.set_value("Not sure")
    at.button[0].click().run()
    assert store.get_form(token)["answers"]
    assert any("Thank you" in s.value for s in at.success)


def test_bad_form_link(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", str(tmp_path / "t.db"))
    at = AppTest.from_file("app.py")
    at.query_params["form"] = "nonsense"
    at.run()
    assert at.error and not at.exception


def test_ai_options_are_cleaned():
    assert logic.clean_options(["  Yes ", "", 5, "x" * 100], "Budget") == ["Yes", "x" * 60]
    assert logic.clean_options("junk", "Budget") == logic.FIELD_OPTIONS["Budget"]
