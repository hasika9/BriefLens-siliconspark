"""Two PDFs from one review: a client PDF (brief only) and a private team PDF."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

import logic


def _text(value):
    """The built-in PDF font only has Latin letters, so other characters become '?'."""
    return escape(str(value).encode("latin-1", "replace").decode("latin-1"))


def _build(title, blocks):
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=styles["BodyText"], textColor="#5d6285", fontSize=9)
    story = [Paragraph(_text(title), styles["Title"])]
    for kind, text in blocks:
        style = {"h": styles["Heading2"], "small": small}.get(kind, styles["BodyText"])
        story += [Paragraph(_text(text), style), Spacer(1, 4)]
    SimpleDocTemplate(buffer, pagesize=A4, title=title).build(story)
    return buffer.getvalue()


def client_pdf(items):
    """Only approved, Confirmed points are facts. Nothing from the team is included."""
    blocks = [("small", "Points marked To be confirmed still need your answer.")]
    for line in logic.build_brief(items).splitlines()[1:]:
        if line == "CHECKLIST":
            blocks.append(("h", "Checklist"))
        elif line.strip():
            blocks.append(("p", line))
    return _build("Project brief", blocks)


def team_pdf(items, source, helper=None, decided=None):
    """Private: the original request, quotes, open decisions and unconfirmed AI suggestions."""
    helper, decided = helper or {}, decided or {}
    blocks = [("small", "Private team document. Do not share with the client."),
              ("h", "Original request"), ("p", source), ("h", "Review")]
    for i in items:
        text = f'{i["label"]}: {i["field"]}'
        if i["label"] == "Confirmed":
            text += f' - {i["point"]}' + ("" if i.get("approved") else " (not yet approved)")
        else:
            text += f' - {i["question"]}'
        blocks.append(("p", text))
        if i["quote"]:
            blocks.append(("small", f'Client said: "{i["quote"]}"'))
    if helper or decided:
        blocks.append(("h", "Team decisions"))
    for field, h in helper.items():
        blocks.append(("p", f"{field} (AI suggestion, unconfirmed)"))
        for a in h["alternatives"]:
            blocks.append(("small", f'{a["name"]}: {a["good"]} Risk: {a["risk"]}'))
        if h["discuss"]:
            blocks.append(("small", f'Ask the client: {h["discuss"]}'))
    for field, text in decided.items():
        if text.strip():
            blocks.append(("p", f"Team decision, {field}: {text}"))
    blocks += [("h", "Brief and checklist"), *[("p", l) for l in logic.build_brief(items).splitlines() if l]]
    return _build("Team notes", blocks)
