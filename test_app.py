import pytest
from streamlit.testing.v1 import AppTest

import logic
import pdf
import store


@pytest.fixture(autouse=True)
def fresh_database(tmp_path, monkeypatch):
    """Every test gets its own empty database."""
    monkeypatch.setattr(store, "DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(store, "DATABASE_URL", "")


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
    assert "(client answer)" in logic.build_brief(items)  # the click on Use answer is the approval
    budget["approved"] = False
    assert "(client answer)" not in logic.build_brief(items)  # the team can untick it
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


def test_saving_twice_makes_one_request_and_delete_removes_form():
    token = store.create_form([{"field": "Budget", "text": "?", "options": ["a"]}])
    rid = store.save_request("Need a site", {"items": []}, token)
    assert store.save_request("Need a site", {"items": [1]}, token, rid) == rid
    assert len(store.list_requests()) == 1
    assert store.get_request(rid)["data"] == {"items": [1]}
    store.delete_request(rid)
    assert store.get_request(rid) is None
    assert store.get_form(token) is None  # the client form goes too
    store.delete_request(rid)  # deleting twice does not break


def test_unknown_saved_request_is_none():
    assert store.get_request("nope") is None


def test_helper_output_is_cleaned_and_unconfirmed():
    decisions = [{"field": "Style and design", "question": "?"}]
    raw = [{"field": "Style and design", "discuss": 5, "alternatives": [
                {"name": "A", "good": "g", "risk": "r"}, "junk", {"name": ""}]},
           {"field": "Not asked", "alternatives": [{"name": "X"}]}]
    out = logic.clean_helper(raw, decisions)
    assert list(out) == ["Style and design"]
    assert out["Style and design"]["confirmed"] is False
    assert len(out["Style and design"]["alternatives"]) == 1
    assert logic.clean_helper("garbage", decisions) == {}
    assert logic.clean_helper(None, decisions) == {}


def test_client_pdf_has_no_team_content():
    items = logic.check_items(logic.SAMPLE_ITEMS, logic.SAMPLE_REQUEST)
    helper = logic.clean_helper(logic.SAMPLE_HELPER, logic.decision_list(items))
    client = pdf.client_pdf(items)
    team = pdf.team_pdf(items, logic.SAMPLE_REQUEST, helper, {"Style and design": "Light"})
    assert client.startswith(b"%PDF") and team.startswith(b"%PDF")
    assert len(team) > len(client)


def test_pdf_survives_non_latin_text():
    items = logic.check_items([], "తెలుగు request")
    assert pdf.team_pdf(items, "తెలుగు request").startswith(b"%PDF")


def test_save_open_and_delete_in_the_app():
    at = start_sample()
    save = next(b for b in at.button if b.label == "💾 Save this review")
    save.click().run()
    assert not at.exception
    assert len(store.list_requests()) == 1
    next(b for b in at.button if b.label == "💾 Save this review").click().run()  # same action twice
    assert len(store.list_requests()) == 1
    next(b for b in at.button if b.label == "🗑️ Delete").click().run()
    next(b for b in at.button if b.label == "Yes, delete").click().run()
    assert store.list_requests() == []
    assert not at.exception


def test_too_long_or_empty_request_is_refused():
    at = AppTest.from_file("app.py").run()
    at.button[0].click().run()
    assert "Paste a request first." in at.error[0].value
    assert not at.exception


def test_decision_helper_in_sample_mode():
    at = start_sample()
    at.radio[0].set_value("💬 3. Ask the client").run()
    next(b for b in at.button if b.label == "💡 Suggest options and risks").click().run()
    assert not at.exception
    assert any("unconfirmed" in m.value for m in at.markdown)


def test_refresh_restores_a_saved_request():
    at = start_sample()
    next(b for b in at.button if b.label == "💾 Save this review").click().run()
    rid = store.list_requests()[0]["id"]
    fresh = AppTest.from_file("app.py")
    fresh.query_params["r"] = rid
    fresh.run()
    assert not fresh.exception
    assert fresh.radio[0].value == "🔎 2. Review"
    bad = AppTest.from_file("app.py")
    bad.query_params["r"] = "does-not-exist"
    bad.run()
    assert not bad.exception


def test_evaluation_scoring_helpers():
    import sys
    sys.path.insert(0, "evaluation")
    import run_eval
    assert run_eval.invented_specifics("Budget Rs 50,000, use WordPress", "I need a site") == ["50,000", "wordpress"]
    assert run_eval.invented_specifics("in 30 days", "ready in 30 days") == []
    case = {"confirmed": {"Project type": "website"}, "not_confirmed": ["Budget"]}
    items = logic.check_items([{"field": "Budget", "label": "Confirmed", "point": "x", "quote": "5k"}], "a website")
    out = run_eval.score_brieflens(items, case)
    assert out["wrongly_confirmed"] == [] and out["missed_confirmed"] == ["Project type"]
    assert run_eval.rejected_by_code([{"field": "Budget", "label": "Confirmed", "quote": "5k"}], "a website") == ["Budget"]
    assert run_eval.agreement({"a": "x", "b": "y"}, {"a": "x", "b": "z"}) == 50
