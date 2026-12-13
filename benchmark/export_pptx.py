"""Build the PowerPoint scorecard (returned as bytes for download)."""

from io import BytesIO

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

from . import config
from .calculations import BOTTOM, TOP, Benchmark
from .summary import build_summary

NAVY = RGBColor(0x1F, 0x2A, 0x44)
GREY = RGBColor(0x66, 0x66, 0x66)
GREEN = RGBColor(0xD8, 0xF0, 0xDC)
RED = RGBColor(0xF9, 0xDA, 0xD5)


def _text(slide, left, top, width, height, lines, size=16, colour=NAVY, bold=False):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    for i, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.text = line
        paragraph.font.size = Pt(size)
        paragraph.font.color.rgb = colour
        paragraph.font.bold = bold
        paragraph.space_after = Pt(6)
    return box


def _new_slide(deck, title, disclaimer):
    """Blank slide with a heading and the SIMULATED footer."""
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    _text(slide, Inches(0.5), Inches(0.3), Inches(12.3), Inches(0.7), [title], size=28, bold=True)
    _text(slide, Inches(0.5), Inches(7.0), Inches(12.3), Inches(0.4),
          [disclaimer], size=10, colour=GREY)
    return slide


def _scorecard_slide(deck, benchmark):
    slide = _new_slide(deck, "Scorecard", config.disclaimer_for(benchmark.company))
    headers = ["KPI", "Company", "Peer Q1", "Median", "Q3", "Percentile",
               "Gap to top quartile", "Position"]
    widths = [3.2, 1.3, 1.1, 1.1, 1.1, 1.1, 1.7, 1.7]
    table = slide.shapes.add_table(
        len(benchmark.results) + 1, len(headers),
        Inches(0.5), Inches(1.2), Inches(sum(widths)), Inches(5.4),
    ).table

    def write(row, col, text, fill=None):
        cell = table.cell(row, col)
        cell.text = text
        cell.text_frame.paragraphs[0].font.size = Pt(11)
        if fill is not None:
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill

    for col, (header, width) in enumerate(zip(headers, widths)):
        table.columns[col].width = Inches(width)
        write(0, col, header)

    for row, r in enumerate(benchmark.results, start=1):
        fmt = r.kpi.format
        gap = "n/a" if r.gap is None else f"{r.gap:,.{r.kpi.decimals}f}"
        cells = [r.kpi.name, fmt(r.value), fmt(r.q1), fmt(r.median), fmt(r.q3),
                 f"{r.percentile:.0f}", gap, r.position]
        for col, text in enumerate(cells):
            write(row, col, text)
        if r.position in (TOP, BOTTOM) and r.kpi.direction != config.CONTEXT:
            write(row, 7, r.position, GREEN if r.position == TOP else RED)


def _percentile_slide(deck, benchmark):
    slide = _new_slide(
        deck, "Performance percentile (higher is better)",
        config.disclaimer_for(benchmark.company),
    )
    scored = [r for r in benchmark.results if r.kpi.direction != config.CONTEXT]
    scored.sort(key=lambda r: r.percentile)

    chart_data = CategoryChartData()
    chart_data.categories = [r.kpi.name for r in scored]
    chart_data.add_series("Percentile", [round(r.percentile) for r in scored])
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.2),
        Inches(12.3), Inches(5.6), chart_data,
    ).chart
    chart.has_legend = False
    chart.has_title = False
    chart.value_axis.minimum_scale = 0
    chart.value_axis.maximum_scale = 100
    chart.value_axis.has_major_gridlines = False
    plot = chart.plots[0]
    plot.vary_by_categories = False
    plot.has_data_labels = True
    plot.data_labels.number_format = "0"
    plot.data_labels.number_format_is_linked = False


def build_pptx(benchmark: Benchmark) -> bytes:
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    summary = build_summary(benchmark)
    company = benchmark.company

    disclaimer = config.disclaimer_for(company)

    slide = _new_slide(deck, "Peer benchmark scorecard (simulated peer data)", disclaimer)
    _text(slide, Inches(0.5), Inches(1.6), Inches(12), Inches(3), [
        company["company_name"],
        f"{company['size_band']} company | {company['therapy_area']} | {company['region']}",
        f"Peer group: {benchmark.peer_filter.describe()} ({benchmark.n_peers} companies)",
    ], size=22)
    _text(slide, Inches(0.5), Inches(4.6), Inches(12), Inches(1.5),
          [summary["headline"]], size=18)

    slide = _new_slide(deck, "Strengths and gaps", disclaimer)
    _text(slide, Inches(0.5), Inches(1.2), Inches(6), Inches(0.5),
          ["Strengths (top quartile)"], size=18, bold=True)
    _text(slide, Inches(0.5), Inches(1.8), Inches(6), Inches(5),
          summary["strengths"] or ["No performance KPI is in the top quartile."], size=13)
    _text(slide, Inches(6.9), Inches(1.2), Inches(6), Inches(0.5),
          ["Gaps (bottom quartile)"], size=18, bold=True)
    _text(slide, Inches(6.9), Inches(1.8), Inches(6), Inches(5),
          summary["gaps"] or ["No performance KPI is in the bottom quartile."], size=13)

    _scorecard_slide(deck, benchmark)
    _percentile_slide(deck, benchmark)

    buffer = BytesIO()
    deck.save(buffer)
    return buffer.getvalue()
