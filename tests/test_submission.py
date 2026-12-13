import csv
import io

import pytest

from benchmark import config
from benchmark.calculations import PeerFilter, PeerGroupTooSmall, run_benchmark
from benchmark.data import load_companies
from benchmark.submission import (
    TEMPLATE_COLUMNS, SubmissionError, csv_template, parse_csv, validate_submission,
)


@pytest.fixture
def raw():
    return next(csv.DictReader(io.StringIO(csv_template())))


def errors_for(record) -> str:
    with pytest.raises(SubmissionError) as error:
        validate_submission(record)
    return "\n".join(error.value.errors)


def test_template_is_valid_and_can_be_benchmarked():
    company = parse_csv(csv_template().encode("utf-8-sig"))  # Excel adds a BOM
    result = run_benchmark(load_companies(), company, PeerFilter())
    assert result.n_peers == len(load_companies())
    assert len(result.results) == len(config.KPIS)


def test_submission_obeys_confidentiality_rule():
    company = validate_submission(next(csv.DictReader(io.StringIO(csv_template()))))
    data = load_companies().head(4)
    with pytest.raises(PeerGroupTooSmall):
        run_benchmark(data, company, PeerFilter())


def test_all_missing_fields_are_reported_together():
    message = errors_for({})
    for label in ["Company name", "Size band", "Therapy area", "Region"]:
        assert f"{label} is missing" in message
    for kpi in config.KPIS:
        assert f"{kpi.name} is missing" in message


@pytest.mark.parametrize("field, value, expected", [
    ("ai_adoption_score", "high", "is not a number"),
    ("ai_adoption_score", "nan", "is not a number"),
    ("ai_adoption_score", "1e3", "is not a number"),
    ("digital_share_marketing_pct", "35%", "is not a number"),
    ("field_force_size", "1,5", "is not a number"),
    ("digital_share_marketing_pct", "135", "outside the allowed range"),
    ("months_approval_to_launch", "-2", "outside the allowed range"),
    ("field_force_size", "10.5", "whole number"),
    ("region", "Mars", "is not recognised"),
    ("company_name", "=HYPERLINK(1)", "Company name must start"),
    ("company_name", "x" * 81, "longer than"),
])
def test_invalid_values(raw, field, value, expected):
    raw[field] = value
    assert expected in errors_for(raw)


def test_friendly_formats_are_accepted(raw):
    raw.update(field_force_size="1,200", region="europe", company_name="A & B Labs (EU)")
    company = validate_submission(raw)
    assert company["field_force_size"] == 1200
    assert company["region"] == "Europe"


def _csv(*rows) -> bytes:
    buffer = io.StringIO()
    csv.writer(buffer).writerows(rows)
    return buffer.getvalue().encode()


@pytest.mark.parametrize("content, expected", [
    (b"", "empty"),
    (b"\xff\xfe\x00bad", "CSV UTF-8"),
    (b"a" * 200_000, "too large"),
    (b'company_name\n"unclosed', "not a valid CSV"),
    (_csv(["company_name"], ["X"]), "Missing columns"),
    (_csv([*TEMPLATE_COLUMNS, "colour"], ["x"]), "Unknown columns: colour"),
    (_csv([*TEMPLATE_COLUMNS, "region"], ["x"]), "appearing twice"),
    (_csv(TEMPLATE_COLUMNS), "exactly one company row"),
    (_csv(TEMPLATE_COLUMNS, ["a"], ["b"]), "exactly one company row"),
    (_csv(TEMPLATE_COLUMNS, ["a"] * 20), "more values than"),
])
def test_bad_files(content, expected):
    with pytest.raises(SubmissionError) as error:
        parse_csv(content)
    assert expected in str(error.value)
