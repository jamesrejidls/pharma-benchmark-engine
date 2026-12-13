"""Smoke tests for the dataset, summary and exports."""

from io import BytesIO

import pytest
from openpyxl import load_workbook
from pptx import Presentation

from benchmark import config
from benchmark.calculations import PeerFilter, run_benchmark
from benchmark.data import load_companies
from benchmark.export_excel import build_excel
from benchmark.export_pptx import build_pptx
from benchmark.summary import build_summary


@pytest.fixture(scope="module")
def data():
    return load_companies()


@pytest.fixture(scope="module")
def result(data):
    return run_benchmark(data, data.iloc[0], PeerFilter())


def test_dataset_is_labelled_and_in_range(data):
    assert 80 <= len(data) <= 100
    assert (data["data_label"] == "SIMULATED").all()
    assert data["company_name"].str.startswith("Simulated").all()
    for kpi in config.KPIS:
        assert data[kpi.key].notna().all(), kpi.key
        assert data[kpi.key].between(kpi.minimum, kpi.maximum).all(), kpi.key


def test_dataset_has_the_intended_correlations(data):
    corr = data[config.KPI_KEYS].corr(method="spearman")
    assert corr.loc["digital_share_marketing_pct", "ai_adoption_score"] > 0.4
    assert corr.loc["field_force_size", "medical_affairs_headcount"] > 0.6
    assert corr.loc["ai_adoption_score", "months_approval_to_launch"] < -0.3


def test_summary_text(result):
    summary = build_summary(result)
    assert result.company["company_name"] in summary["headline"]
    assert len(summary["context"]) == sum(k.direction == config.CONTEXT for k in config.KPIS)


def test_powerpoint_export(result):
    deck = Presentation(BytesIO(build_pptx(result)))
    assert len(deck.slides) == 4
    for slide in deck.slides:  # every slide carries the SIMULATED label
        text = " ".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)
        assert "SIMULATED" in text


def test_excel_export(result):
    book = load_workbook(BytesIO(build_excel(result)))
    assert "SIMULATED" in book["Scorecard"]["A1"].value
    names = [c.value for c in book["Scorecard"]["A"]]
    for kpi in config.KPIS:
        assert kpi.name in names
