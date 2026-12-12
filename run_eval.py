"""Compare BriefLens with a single plain AI prompt on 10 unclear requests.

Run (needs your Gemini key):   python evaluation/run_eval.py
Output: evaluation/results.json and evaluation/RESULTS.md

--mock runs with a fake AI only to check that this script works. Never report mock numbers.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logic  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PLAIN_PROMPT = "Turn this client request into a clear project brief:\n\n"
TECH = ["wordpress", "react", "shopify", "wix", "django", "flutter", "node", "php", "figma", "stripe", "razorpay"]


def invented_specifics(output, request):
    """Heuristic: numbers, currency amounts and tool names in the output that are not in the request."""
    req = request.lower()
    numbers = {n.strip(".,") for n in re.findall(r"\d[\d,.]*", output) if n.strip(".,") not in req}
    tools = {t for t in TECH if t in output.lower() and t not in req}
    return sorted(numbers | tools)


def score_brieflens(items, case):
    """Compare BriefLens output with the hand-labelled expectations for one request."""
    by = {i["field"]: i for i in items}
    wrongly_confirmed = [f for f in case["not_confirmed"] if by[f]["label"] == "Confirmed"]
    missed = [f for f, q in case["confirmed"].items() if by[f]["label"] != "Confirmed"]
    return {"wrongly_confirmed": wrongly_confirmed, "missed_confirmed": missed,
            "labels": {i["field"]: i["label"] for i in items}}


def rejected_by_code(raw, request):
    """AI items that claimed a quote the request does not contain (the code caught them)."""
    return [i.get("field") for i in raw if isinstance(i, dict)
            and i.get("label") in ("Confirmed", "Unclear") and not logic.quote_exists(str(i.get("quote") or ""), request)]


def agreement(labels_a, labels_b):
    same = sum(labels_a[f] == labels_b[f] for f in labels_a)
    return round(100 * same / len(labels_a))


def plain_ai(request, key):
    from google import genai
    return genai.Client(api_key=key).models.generate_content(
        model=logic.MODEL, contents=PLAIN_PROMPT + request).text


def mock_ai(request, key):
    return [{"field": "Project type", "label": "Confirmed", "point": "x", "quote": request.split()[0]}]


def main():
    mock = "--mock" in sys.argv
    key = os.getenv("GEMINI_API_KEY")
    if not key and not mock:
        sys.exit("Set GEMINI_API_KEY first (see README).")
    cases = json.load(open(os.path.join(HERE, "requests.json"), encoding="utf-8"))
    results = []
    for case in cases:
        request, row = case["request"], {"id": case["id"], "request": case["request"]}
        try:
            raw1 = mock_ai(request, key) if mock else logic.ask_ai(request, key)
            time.sleep(1 if not mock else 0)
            raw2 = mock_ai(request, key) if mock else logic.ask_ai(request, key)
            items = logic.check_items(raw1, request)
            row["briefens"] = score_brieflens(items, case)
            row["briefens"]["rejected_by_code"] = rejected_by_code(raw1, request)
            row["briefens"]["agreement_between_two_runs_percent"] = agreement(
                row["briefens"]["labels"], score_brieflens(logic.check_items(raw2, request), case)["labels"])
        except Exception as error:
            row["briefens"] = {"error": type(error).__name__}
        try:
            text = "(mock)" if mock else plain_ai(request, key)
            row["plain"] = {"output": text, "possible_invented_specifics": invented_specifics(text, request)}
        except Exception as error:
            row["plain"] = {"error": type(error).__name__}
        results.append(row)
        print("done", case["id"])
    json.dump({"mock": mock, "model": logic.MODEL, "results": results},
              open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    write_report(results, mock)


def write_report(results, mock):
    lines = ["# BriefLens vs one plain AI prompt", "",
             "MOCK RUN: NOT REAL RESULTS" if mock else f"Model: {logic.MODEL}", "",
             "| # | BriefLens wrongly confirmed | BriefLens missed confirmed | Rejected by code | Agreement of 2 runs | "
             "Plain prompt possible invented specifics | Reviewer: wrong or invented points (fill in) |",
             "|---|---|---|---|---|---|---|"]
    for r in results:
        b, p = r["briefens"], r["plain"]
        if "error" in b or "error" in p:
            lines.append(f'| {r["id"]} | error: {b.get("error", "")} {p.get("error", "")} | | | | | |')
            continue
        lines.append(f'| {r["id"]} | {", ".join(b["wrongly_confirmed"]) or "none"} | {", ".join(b["missed_confirmed"]) or "none"} | '
                     f'{", ".join(map(str, b["rejected_by_code"])) or "none"} | {b["agreement_between_two_runs_percent"]}% | '
                     f'{", ".join(p["possible_invented_specifics"]) or "none"} |  |')
    open(os.path.join(HERE, "RESULTS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
