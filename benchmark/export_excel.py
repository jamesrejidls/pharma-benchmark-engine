"""Build the Excel scorecard (returned as bytes for download).

Sheets
  Summary    - headline counts and a KPI overview, all driven by formulas
  Scorecard  - quartiles, percentile, rank, gap and position as live formulas
  Peer data  - anonymised peer values that the formulas read

Changing a company value (yellow cells on the Scorecard) recalculates the
workbook. The formulas mirror benchmark/calculations.py.

Note on confidentiality: live formulas need peer values inside the file. They
carry no names or IDs and each column is sorted on its own, so rows cannot be
linked back to a company. That is acceptable for SIMULATED data; a real service
would not hand raw peer values to a client.
"""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config
from .calculations import (
    BOTTOM, CTX_ABOVE, CTX_BELOW, CTX_HIGH, CTX_LOW, LOWER_MID, TOP, UPPER, Benchmark,
)
from .summary import build_summary

HEADER_FILL = PatternFill("solid", fgColor="1F2A44")
HEADER_FONT = Font(bold=True, color="FFFFFF")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
BOLD = Font(bold=True)
HEADERS = ["KPI", "Unit", "Better when", "Company", "Peer count", "Peer Q1",
           "Peer median", "Peer Q3", "Percentile", "Rank", "Gap to top quartile",
           "Position"]
DIRECTION_TEXT = {"higher": "Higher", "lower": "Lower", "context": "Depends on strategy"}

FIRST_KPI_ROW = 7          # on the Scorecard sheet
FIRST_PEER_ROW = 3         # on the Peer data sheet


def _header_row(sheet, row, headers):
    for col, header in enumerate(headers, start=1):
        cell = sheet.cell(row, col, header)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def _text(sheet, row, col, value):
    """Write text that must never be treated as a formula."""
    cell = sheet.cell(row, col, value)
    cell.data_type = "s"
    return cell


def _widths(sheet, widths):
    for i, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(i)].width = width


def _title(sheet, heading, benchmark):
    company = benchmark.company
    _text(sheet, 1, 1, f"{heading} (SIMULATED PEER DATA)").font = Font(bold=True, size=14)
    _text(sheet, 2, 1, f"Company: {company['company_name']}")
    _text(sheet, 3, 1, f"Peer group: {benchmark.peer_filter.describe()} "
                       f"({benchmark.n_peers} companies)")
    _text(sheet, 4, 1, config.disclaimer_for(company))


def _peer_data_sheet(sheet, benchmark) -> dict:
    """Write anonymised peer values; return each KPI's cell range."""
    _text(sheet, 1, 1, "SIMULATED peer values. Each column is sorted separately, "
                       "so a row does NOT represent one company.").font = BOLD
    _header_row(sheet, 2, [k.name for k in config.KPIS])
    ranges = {}
    for col, kpi in enumerate(config.KPIS, start=1):
        values = sorted(benchmark.peers[kpi.key].dropna().tolist())
        for offset, value in enumerate(values):
            sheet.cell(FIRST_PEER_ROW + offset, col, value)
        letter = get_column_letter(col)
        last = FIRST_PEER_ROW + len(values) - 1
        ranges[kpi.key] = f"'Peer data'!${letter}${FIRST_PEER_ROW}:${letter}${last}"
        sheet.column_dimensions[letter].width = 22
    sheet.freeze_panes = "A3"
    return ranges


def _position_formula(kpi, row) -> str:
    value, q1, median, q3 = f"D{row}", f"F{row}", f"G{row}", f"H{row}"
    if kpi.direction == config.CONTEXT:
        return (f'=IF({value}>={q3},"{CTX_HIGH}",IF({value}>={median},"{CTX_ABOVE}",'
                f'IF({value}>{q1},"{CTX_BELOW}","{CTX_LOW}")))')
    if kpi.direction == config.LOWER:
        return (f'=IF({value}<={q1},"{TOP}",IF({value}<={median},"{UPPER}",'
                f'IF({value}<{q3},"{LOWER_MID}","{BOTTOM}")))')
    return (f'=IF({value}>={q3},"{TOP}",IF({value}>={median},"{UPPER}",'
            f'IF({value}>{q1},"{LOWER_MID}","{BOTTOM}")))')


def _scorecard_sheet(sheet, benchmark, ranges):
    _title(sheet, "Scorecard", benchmark)
    _text(sheet, 5, 1, "Yellow cells are inputs: change one to see what would happen.")
    _header_row(sheet, FIRST_KPI_ROW - 1, HEADERS)

    for row, r in enumerate(benchmark.results, start=FIRST_KPI_ROW):
        kpi, peers, value = r.kpi, ranges[r.kpi.key], f"D{row}"
        # "Better" peers are larger values unless lower is better.
        beaten, better = (">", "<") if kpi.direction == config.LOWER else ("<", ">")
        if kpi.direction == config.HIGHER:
            gap = f"=MAX(0,H{row}-{value})"
        elif kpi.direction == config.LOWER:
            gap = f"=MAX(0,{value}-F{row})"
        else:
            gap = "n/a"
        cells = [
            kpi.name,
            kpi.unit,
            DIRECTION_TEXT[kpi.direction],
            r.value,
            f"=COUNT({peers})",
            f"=QUARTILE({peers},1)",   # QUARTILE is the inclusive method
            f"=MEDIAN({peers})",
            f"=QUARTILE({peers},3)",
            f'=(COUNTIF({peers},"{beaten}"&{value})'
            f'+0.5*COUNTIF({peers},{value}))/COUNT({peers})*100',
            f'=COUNTIF({peers},"{better}"&{value})+1',
            gap,
            _position_formula(kpi, row),
        ]
        for col, content in enumerate(cells, start=1):
            cell = sheet.cell(row, col, content)
            if col in (4, 6, 7, 8, 11):
                cell.number_format = "#,##0.00"
            elif col == 9:
                cell.number_format = "0"
        sheet.cell(row, 4).fill = INPUT_FILL

    _widths(sheet, [34, 9, 20, 12, 11, 12, 13, 12, 11, 7, 18, 18])
    sheet.freeze_panes = f"B{FIRST_KPI_ROW}"


def _summary_sheet(sheet, benchmark):
    _title(sheet, "Benchmark summary", benchmark)
    last = FIRST_KPI_ROW + len(config.KPIS) - 1

    def column(letter):
        return f"Scorecard!${letter}${FIRST_KPI_ROW}:${letter}${last}"

    scored = f'{column("C")},"<>{DIRECTION_TEXT["context"]}"'
    totals = [
        ("Performance KPIs", f'=COUNTIF({scored})'),
        ("In the top quartile", f'=COUNTIF({column("L")},"{TOP}")'),
        ("In the bottom quartile", f'=COUNTIF({column("L")},"{BOTTOM}")'),
        ("Beating most peers", f'=COUNTIFS({scored},{column("I")},">50")'),
        ("Average performance percentile", f'=AVERAGEIF({scored},{column("I")})'),
    ]
    for row, (label, formula) in enumerate(totals, start=6):
        _text(sheet, row, 1, label)
        sheet.cell(row, 2, formula).number_format = "0"

    row = 6 + len(totals) + 1
    _header_row(sheet, row, ["KPI", "Company", "Peer median", "Percentile", "Position"])
    for offset in range(len(config.KPIS)):
        row += 1
        source = FIRST_KPI_ROW + offset
        for col, letter in enumerate("ADGIL", start=1):
            cell = sheet.cell(row, col, f"=Scorecard!{letter}{source}")
            if letter in "DG":
                cell.number_format = "#,##0.00"
            elif letter == "I":
                cell.number_format = "0"

    summary = build_summary(benchmark)
    row += 2
    _text(sheet, row, 1, "Written summary (as at export; does not update)").font = BOLD
    lines = [summary["headline"], "Strengths",
             *(summary["strengths"] or ["None in the top quartile."]), "Gaps",
             *(summary["gaps"] or ["None in the bottom quartile."])]
    for line in lines:
        row += 1
        cell = _text(sheet, row, 1, line)
        if line in ("Strengths", "Gaps"):
            cell.font = BOLD
        else:
            sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            sheet.row_dimensions[row].height = 32

    _widths(sheet, [34, 14, 14, 12, 18])


def build_excel(benchmark: Benchmark) -> bytes:
    book = Workbook()
    summary = book.active
    summary.title = "Summary"
    scorecard = book.create_sheet("Scorecard")
    ranges = _peer_data_sheet(book.create_sheet("Peer data"), benchmark)
    _scorecard_sheet(scorecard, benchmark, ranges)
    _summary_sheet(summary, benchmark)

    for sheet in (summary, scorecard):
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToHeight = 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True

    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()
