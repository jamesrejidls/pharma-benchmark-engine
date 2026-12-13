"""Shared fixtures. Tests build their own tiny datasets with known answers."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from benchmark import config  # noqa: E402


def make_companies(n: int, **overrides) -> pd.DataFrame:
    """n identical-attribute companies whose every KPI equals 1..n."""
    rows = []
    for i in range(1, n + 1):
        row = {
            "company_id": f"T-{i}",
            "company_name": f"Test company {i}",
            "size_band": "Mid",
            "therapy_area": "Oncology",
            "region": "Europe",
            "data_label": config.DATA_LABEL,
        }
        row.update({key: float(i) for key in config.KPI_KEYS})
        row.update(overrides)
        rows.append(row)
    return pd.DataFrame(rows)


@pytest.fixture
def companies() -> pd.DataFrame:
    return make_companies(9)
