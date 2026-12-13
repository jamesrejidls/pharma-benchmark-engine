"""Flat, long-format export for Power BI: one row per company per KPI."""

import pandas as pd

from . import config

COLUMNS = [
    "company_id", "company_name", "size_band", "therapy_area", "region",
    "kpi_key", "kpi_name", "kpi_unit", "kpi_direction", "value", "data_label",
]


def to_long_format(data: pd.DataFrame) -> pd.DataFrame:
    long = data.melt(
        id_vars=config.ATTRIBUTE_COLUMNS + ["data_label"],
        value_vars=config.KPI_KEYS,
        var_name="kpi_key",
        value_name="value",
    )
    long["kpi_name"] = long["kpi_key"].map(lambda k: config.KPI_BY_KEY[k].name)
    long["kpi_unit"] = long["kpi_key"].map(lambda k: config.KPI_BY_KEY[k].unit)
    long["kpi_direction"] = long["kpi_key"].map(lambda k: config.KPI_BY_KEY[k].direction)
    return long[COLUMNS].sort_values(["company_id", "kpi_key"], ignore_index=True)
