"""Build the Excel scorecard (returned as bytes for download)."""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from . import config
from .calculations import Benchmark
from .summary import build_summary

HEADER_FILL = PatternFill("solid", fgColor="1F2A44")
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADERS = ["KPI", "Unit", "Better when", "Company", "Peer Q1", "Peer median",
           "Peer Q3", "Percentile", "Rank", "Gap to top quartile", "Position"]
DIRECTION_TEXT = {"higher": "Higher", "lower": "Lower", "context": "Depends on strategy"}


def _header_row(sheet, row, headers):
    for col, header in enumerate(headers, start=1):
        cell = sheet.cell(row, col, header)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def build_excel(benchmark: Benchmark) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Scorecard"
    company = benchmark.company

    sheet["A1"] = "Peer benchmark scorecard (SIMULATED DATA)"
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = f"Company: {company['company_name']}"
    sheet["A3"] = f"Peer group: {benchmark.peer_filter.describe()} ({benchmark.n_peers} companies)"
    sheet["A4"] = config.DISCLAIMER

    _header_row(sheet, 6, HEADERS)
    for row, r in enumerate(benchmark.results, start=7):
        values = [r.kpi.name, r.kpi.unit, DIRECTION_TEXT[r.kpi.direction], r.value,
                  r.q1, r.median, r.q3, r.percentile, r.rank,
                  "n/a" if r.gap is None else r.gap, r.position]
        for col, value in enumerate(values, start=1):
            cell = sheet.cell(row, col, value)
            if isinstance(value, float):
                cell.number_format = "#,##0.00"

    for letter, width in zip("ABCDEFGHIJK", [34, 9, 20, 12, 12, 12, 12, 11, 7, 18, 18]):
        sheet.column_dimensions[letter].width = width
    sheet.freeze_panes = "B7"

    notes = book.create_sheet("Summary")
    notes.column_dimensions["A"].width = 120
    summary = build_summary(benchmark)
    lines = [config.DISCLAIMER, "", summary["headline"], "", "Strengths",
             *(summary["strengths"] or ["None in the top quartile."]), "", "Gaps",
             *(summary["gaps"] or ["None in the bottom quartile."]), "", "Context",
             *summary["context"]]
    for row, line in enumerate(lines, start=1):
        cell = notes.cell(row, 1, line)
        cell.alignment = Alignment(wrap_text=True)
        if line in ("Strengths", "Gaps", "Context"):
            cell.font = Font(bold=True)

    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()
