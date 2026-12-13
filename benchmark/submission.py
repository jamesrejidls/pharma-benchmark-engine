"""Validate a company's own KPI submission (from the form or a CSV file).

Every value arrives as text and is checked here, so the form and the upload
follow exactly the same rules. All problems are collected and reported
together. Submissions are never written to disk.
"""

import csv
import io
import math
import re

from . import config

SUBMITTED_ID = "SUBMITTED"
MAX_NAME_LENGTH = 80
MAX_FILE_BYTES = 100_000

ATTRIBUTE_CHOICES = {
    "size_band": config.SIZE_BANDS,
    "therapy_area": config.THERAPY_AREAS,
    "region": config.REGIONS,
}
TEMPLATE_COLUMNS = ["company_name", *ATTRIBUTE_CHOICES, *config.KPI_KEYS]
# Head counts cannot be fractional.
WHOLE_NUMBER_KPIS = {"field_force_size", "medical_affairs_headcount"}

# Starts with a letter or digit, then a limited set of characters. This stops a
# name being read as a formula by Excel or as markup by the app.
_NAME_PATTERN = re.compile(r"[^\W_][\w \-&.,'()]*")
# Plain numbers, optionally with correctly placed thousands separators.
_NUMBER_PATTERN = re.compile(r"-?(\d{1,3}(,\d{3})+|\d+)?(\.\d+)?")


class SubmissionError(Exception):
    """Carries a list of human-readable problems."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def _number(text: str) -> float | None:
    if not _NUMBER_PATTERN.fullmatch(text) or not any(c.isdigit() for c in text):
        return None
    value = float(text.replace(",", ""))
    return value if math.isfinite(value) else None


def validate_submission(raw: dict) -> dict:
    """Return a clean company record, or raise SubmissionError."""
    values = {k: str(raw.get(k) or "").strip() for k in TEMPLATE_COLUMNS}
    errors = []
    company = {"company_id": SUBMITTED_ID, "data_label": "SUBMITTED"}

    name = values["company_name"]
    if not name:
        errors.append("Company name is missing.")
    elif len(name) > MAX_NAME_LENGTH:
        errors.append(f"Company name is longer than {MAX_NAME_LENGTH} characters.")
    elif not _NAME_PATTERN.fullmatch(name):
        errors.append(
            "Company name must start with a letter or number and may only contain "
            "letters, numbers, spaces and - & . , ' ( )"
        )
    company["company_name"] = name

    for column, choices in ATTRIBUTE_CHOICES.items():
        label = column.replace("_", " ").capitalize()
        match = next((c for c in choices if c.lower() == values[column].lower()), None)
        if not values[column]:
            errors.append(f"{label} is missing.")
        elif match is None:
            errors.append(
                f"{label}: '{values[column][:40]}' is not recognised. "
                f"Use one of: {', '.join(choices)}."
            )
        company[column] = match

    for kpi in config.KPIS:
        text = values[kpi.key]
        if not text:
            errors.append(f"{kpi.name} is missing.")
            continue
        value = _number(text)
        if value is None:
            errors.append(
                f"{kpi.name}: '{text[:40]}' is not a number. "
                "Enter digits only, without units or % signs."
            )
        elif not kpi.minimum <= value <= kpi.maximum:
            errors.append(
                f"{kpi.name}: {text[:40]} is outside the allowed range "
                f"{kpi.minimum:,g} to {kpi.maximum:,g} ({kpi.unit})."
            )
        elif kpi.key in WHOLE_NUMBER_KPIS and value != int(value):
            errors.append(f"{kpi.name} must be a whole number.")
        else:
            company[kpi.key] = value

    if errors:
        raise SubmissionError(errors)
    return company


def parse_csv(content: bytes) -> dict:
    """Read an uploaded CSV (header row plus one company) and validate it."""
    if len(content) > MAX_FILE_BYTES:
        raise SubmissionError(["The file is too large. It should hold one company."])
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise SubmissionError(
            ["The file could not be read. Save it as 'CSV UTF-8' and try again."]
        ) from None

    try:
        rows = [r for r in csv.reader(io.StringIO(text), strict=True)
                if any(cell.strip() for cell in r)]
    except csv.Error as error:
        raise SubmissionError([f"The file is not a valid CSV: {error}."]) from None
    if not rows:
        raise SubmissionError(["The file is empty."])

    header = [h.strip().lower() for h in rows[0]]
    errors = []
    missing = [c for c in TEMPLATE_COLUMNS if c not in header]
    unknown = [h for h in header if h and h not in TEMPLATE_COLUMNS]
    duplicated = sorted({h for h in header if h and header.count(h) > 1})
    if missing:
        errors.append(f"Missing columns: {', '.join(missing)}.")
    if unknown:
        errors.append(f"Unknown columns: {', '.join(h[:40] for h in unknown)}.")
    if duplicated:
        errors.append(f"Columns appearing twice: {', '.join(duplicated)}.")
    if len(rows) != 2:
        errors.append(
            f"The file must have a header row and exactly one company row "
            f"(found {len(rows) - 1} company rows)."
        )
    elif len(rows[1]) > len(header):
        errors.append(
            "The company row has more values than there are columns. Do not use "
            "commas inside numbers unless the value is in quotes."
        )
    if errors:
        raise SubmissionError(errors)
    return validate_submission(dict(zip(header, rows[1])))


def csv_template() -> str:
    """Header row plus an example company that passes validation."""
    example = {
        "company_name": "Example Pharma", "size_band": "Mid",
        "therapy_area": "Oncology", "region": "Europe",
        "field_force_size": 600, "calls_per_rep_per_day": 6.5,
        "revenue_per_rep_usd_m": 4.2, "marketing_spend_pct_revenue": 17,
        "digital_share_marketing_pct": 35, "hcp_digital_engagement_rate_pct": 24,
        "months_approval_to_launch": 7, "launch_uptake_vs_forecast_pct": 98,
        "medical_affairs_headcount": 110, "ai_adoption_score": 48,
        "rd_spend_pct_revenue": 21, "rep_turnover_pct": 13,
    }
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=TEMPLATE_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerow(example)
    return buffer.getvalue()
