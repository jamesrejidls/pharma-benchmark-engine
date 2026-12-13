"""Run the real Streamlit script headlessly."""

import csv
import io
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from benchmark import config
from benchmark.submission import csv_template

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at


def test_default_page_shows_a_labelled_scorecard(app):
    assert "SIMULATED" in app.warning[0].value
    assert len(app.dataframe[0].value) == len(config.KPIS)


def test_small_peer_group_shows_only_a_message(app):
    filters = {m.label: m for m in app.sidebar.multiselect}
    filters["Region"].select("Latin America")
    filters["Therapy area"].select("Oncology")
    app.run()

    assert "fewer than 5" in app.error[0].value
    assert len(app.dataframe) == 0
    assert len(app.info) == 0


def test_form_submission(app):
    app.sidebar.segmented_control[0].set_value("Submit my own").run()
    example = next(csv.DictReader(io.StringIO(csv_template())))

    button = next(b for b in app.button if b.label == "Benchmark my company")
    button.click().run()
    assert "Please fix the following" in app.error[0].value

    for box in app.text_input:
        key = next((k.key for k in config.KPIS if box.label.startswith(k.name)), "company_name")
        box.input(example[key])
    for box in app.selectbox:
        column = box.label.lower().replace(" ", "_")
        if column in example:
            box.select(example[column])
    next(b for b in app.button if b.label == "Benchmark my company").click().run()

    assert not app.exception
    assert len(app.error) == 0
    assert app.subheader[0].value == "Example Pharma"
    assert len(app.dataframe[0].value) == len(config.KPIS)
