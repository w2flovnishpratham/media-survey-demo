"""Draw Media_Report.pptx from the commentary workbook only."""
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

from . import DIRECTIONS, SENTIMENTS

INK, MUTED, ACCENT, PALE, WHITE = (RGBColor.from_string(c) for c in ("14213D", "5B6478", "1F5FBF", "F2F5FA", "FFFFFF"))
COLORS = {"positive": "2E8B6F", "negative": "C8553D", "mixed": "D9A441", "neutral": "9AA3B2"}
MAX_CAMPAIGNS = 8


def clip(text, n=34):
    return text if len(text) <= n else text[:n - 1] + "…"


def text(slide, x, y, w, h, value, size=16, bold=False, color=INK, anchor=MSO_ANCHOR.TOP):
    frame = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for i, line in enumerate(value if isinstance(value, list) else [value]):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        run = p.add_run()
        run.text = line
        run.font.size, run.font.bold, run.font.color.rgb, run.font.name = Pt(size), bold, color, "Calibri"
        p.space_after = Pt(6)


def box(slide, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color if isinstance(color, RGBColor) else RGBColor.from_string(color)
    shape.line.fill.background()
    shape.shadow.inherit = False


def add_slide(prs, footer, title):
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # title-only: keeps a real title placeholder
    holder = slide.shapes.title
    holder.left, holder.top, holder.width, holder.height = Inches(.6), Inches(.35), Inches(12.1), Inches(.9)
    holder.text_frame.word_wrap = True
    holder.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    holder.text = title
    p = holder.text_frame.paragraphs[0]
    p.alignment = 1
    p.font.size, p.font.bold, p.font.color.rgb, p.font.name = Pt(28), True, INK, "Calibri"
    text(slide, .6, 7.0, 10, .35, footer, 10, color=MUTED)
    text(slide, 12.2, 7.0, .6, .35, str(len(prs.slides)), 10, color=MUTED)
    return slide


def chart(slide, rows, labels, x, y, w, h):
    data = CategoryChartData()
    data.categories = labels
    for s in SENTIMENTS:
        data.add_series(s.title(), [r[s] or None for r in rows])
    c = slide.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    c.has_legend, c.legend.position, c.legend.include_in_layout = True, XL_LEGEND_POSITION.TOP, False
    c.legend.font.size = Pt(12)
    c.category_axis.reverse_order = True
    c.category_axis.tick_labels.font.size = Pt(13)
    c.category_axis.format.line.fill.background()
    c.value_axis.visible = c.value_axis.has_major_gridlines = False
    c.value_axis.minimum_scale, c.value_axis.maximum_scale = 0, max(r["total"] for r in rows)
    plot = c.plots[0]
    plot.gap_width, plot.overlap, plot.has_data_labels = 55, 100, True
    plot.data_labels.font.size, plot.data_labels.font.color.rgb = Pt(12), WHITE
    for series in plot.series:
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = RGBColor.from_string(COLORS[series.name.lower()])


def points_slide(prs, footer, title, points, empty, insights):
    slide = add_slide(prs, footer, title)
    if not points:
        text(slide, .6, 1.6, 12, 1, empty, 18, color=MUTED)
    for i, p in enumerate(points):
        y = 1.45 + i * 1.36
        box(slide, .6, y, 12.1, 1.22, PALE)
        text(slide, .75, y + .08, 3.2, 1.0, [p["theme"], f"{p['count']} comment{'s' * (p['count'] != 1)}"], 16, True)
        insight = insights.get((p["kind"], p["theme"]))
        if insight:
            text(slide, 4.0, y + .03, 8.6, .35, insight, 14, True)
        text(slide, 4.0, y + (.35 if insight else .08), 8.6, .5, f"“{p['quote']}”", 11 if insight else 13)
        text(slide, 4.0, y + .84, 8.6, .35, f"{p['id']} | {DIRECTIONS[p['direction']]} | {clip(p['campaign'])}", 10, color=MUTED)


def fill(path, period, footer, counts, points, quotes, narrative):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    insights = {(n["kind"], n["theme"]): n["text"] for n in narrative}
    summary = [n["text"] for n in narrative if n["kind"] == "summary"]
    overall = next(c for c in counts if c["cut"] == "overall")
    by_dir = {c["name"]: c for c in counts if c["cut"] == "direction"}
    campaigns = sorted((c for c in counts if c["cut"] == "campaign"), key=lambda c: -c["total"])
    strengths = [p for p in points if p["kind"] == "strength"]
    opps = [p for p in points if p["kind"] == "opportunity"]

    slide = prs.slides.add_slide(prs.slide_layouts[5])
    box(slide, 0, 0, 13.333, 7.5, INK)
    holder = slide.shapes.title
    slide.shapes._spTree.append(holder._element)  # bring the title in front of the background
    holder.left, holder.top, holder.width, holder.height = Inches(.9), Inches(2.3), Inches(11), Inches(1.2)
    holder.text = "Media Survey Report"
    p = holder.text_frame.paragraphs[0]
    p.alignment, p.font.size, p.font.bold, p.font.color.rgb, p.font.name = 1, Pt(48), True, WHITE, "Calibri"
    text(slide, .9, 3.5, 11, .6, f"Agency and client feedback, {period}", 22, color=WHITE)
    text(slide, .9, 6.5, 11, .5, footer, 14, color=RGBColor.from_string("B9C6DE"))

    slide = add_slide(prs, footer, f"{overall['total']} comments: {overall['positive']} positive, {overall['negative']} negative, {overall['mixed']} mixed")
    for i, s in enumerate(SENTIMENTS):
        x = .6 + i * 3.06
        box(slide, x, 1.5, 2.9, 1.7, COLORS[s])
        text(slide, x + .15, 1.55, 2.6, 1, str(overall[s]), 44, True, WHITE)
        text(slide, x + .15, 2.55, 2.6, .5, s.title(), 16, color=WHITE)
    lines = [f"{DIRECTIONS[d]}: {c['total']} comments, {c['positive']} positive, {c['negative']} negative, {c['mixed']} mixed, {c['neutral']} neutral."
             for d, c in by_dir.items()]
    lines += summary
    if strengths and not summary:
        lines.append(f"Most frequent positive theme: {strengths[0]['theme']} ({strengths[0]['count']} comments).")
    if opps and not summary:
        lines.append(f"Most frequent theme to improve: {opps[0]['theme']} ({opps[0]['count']} negative or mixed comments).")
    text(slide, .6, 3.65, 12.1, 3, lines, 18)

    slide = add_slide(prs, footer, "Sentiment by feedback direction")
    chart(slide, list(by_dir.values()), [f"{DIRECTIONS[d]} ({c['total']})" for d, c in by_dir.items()], .6, 1.4, 12.1, 5.3)

    slide = add_slide(prs, footer, "Sentiment by campaign")
    shown = campaigns if len(campaigns) <= MAX_CAMPAIGNS else campaigns[:MAX_CAMPAIGNS - 1]
    rest = campaigns[len(shown):]
    if rest:
        shown = shown + [{"name": f"{len(rest)} other campaigns", **{k: sum(c[k] for c in rest) for k in [*SENTIMENTS, "total"]}}]
    chart(slide, shown, [f"{clip(str(c['name']))} ({c['total']})" for c in shown], .6, 1.4, 12.1, 5.3)

    points_slide(prs, footer, "Strengths: where feedback is positive", strengths, "No positive comments were found.", insights)
    points_slide(prs, footer, "Opportunities: where feedback is negative or mixed", opps, "No negative or mixed comments were found.", insights)
    for d, label in DIRECTIONS.items():
        slide = add_slide(prs, footer, f"In their words: {label[0].lower() + label[1:]}")
        for i, q in enumerate([q for q in quotes if q["direction"] == d]):
            y = 1.45 + i * 1.36
            box(slide, .6, y, .08, 1.15, COLORS[q["sentiment"]])
            text(slide, .85, y, 11.8, .8, f"“{q['quote']}”", 16)
            text(slide, .85, y + .8, 11.8, .35, f"{q['sentiment'].title()} | {clip(q['campaign'])} | {q['id']}", 11, color=MUTED)
    prs.save(path)
