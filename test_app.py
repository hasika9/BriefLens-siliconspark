from streamlit.testing.v1 import AppTest

import logic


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


def test_screen_in_sample_mode():
    at = AppTest.from_file("app.py").run()
    at.toggle[0].set_value(True).run()
    at.button[0].click().run()
    assert not at.exception
    at.checkbox[0].check().run()
    assert "Project type: A website" in at.text_area[-1].value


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
