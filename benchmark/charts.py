"""Distribution charts.

Confidentiality: the chart shows quartiles and, for larger groups only, a
smoothed peer distribution. It never plots individual peer values, and its axis
range is derived from the quartiles so it cannot reveal the minimum or maximum.
"""

import altair as alt
import numpy as np
import pandas as pd

from .calculations import KpiResult

COMPANY_COLOUR = "#d9480f"
PEER_COLOUR = "#4c78a8"
# Below this many peers a smoothed curve could hint at individual values.
MIN_PEERS_FOR_CURVE = 10


def smoothed_density(values: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Gaussian kernel density estimate with a deliberately wide bandwidth."""
    spread = values.std(ddof=1) or max(abs(values.mean()) * 0.05, 1.0)
    bandwidth = 1.06 * spread * len(values) ** -0.2
    z = (grid[:, None] - values[None, :]) / bandwidth
    return np.exp(-0.5 * z**2).sum(axis=1) / (len(values) * bandwidth * np.sqrt(2 * np.pi))


def axis_range(result: KpiResult) -> tuple[float, float]:
    """X-axis limits from the quartiles, widened to include the company."""
    iqr = result.q3 - result.q1 or max(abs(result.median) * 0.1, 1.0)
    low = max(result.kpi.minimum, result.q1 - 1.5 * iqr)
    high = min(result.kpi.maximum, result.q3 + 1.5 * iqr)
    return float(min(low, result.value)), float(max(high, result.value))


def distribution_chart(result: KpiResult, peer_values: pd.Series) -> alt.LayerChart:
    """Peer quartiles (and distribution) with the company's position marked."""
    values = peer_values.dropna().to_numpy(dtype=float)
    low, high = axis_range(result)
    x_scale = alt.Scale(domain=[low, high], nice=False)
    x_title = f"{result.kpi.name} ({result.kpi.unit})"

    if len(values) >= MIN_PEERS_FOR_CURVE:
        grid = np.linspace(low, high, 120)
        curve = pd.DataFrame({"x": grid, "density": smoothed_density(values, grid)})
        background = (
            alt.Chart(curve)
            .mark_area(color=PEER_COLOUR, opacity=0.3)
            .encode(
                x=alt.X("x:Q", title=x_title, scale=x_scale),
                y=alt.Y("density:Q", axis=None),
                tooltip=alt.value(None),
            )
        )
    else:  # small group: shade the middle half only
        band = pd.DataFrame({"x": [result.q1], "x2": [result.q3]})
        background = (
            alt.Chart(band)
            .mark_rect(color=PEER_COLOUR, opacity=0.3)
            .encode(
                x=alt.X("x:Q", title=x_title, scale=x_scale),
                x2="x2:Q",
                tooltip=alt.value(None),
            )
        )

    lines = pd.DataFrame({
        "x": [result.q1, result.median, result.q3],
        "label": ["Q1", "Median", "Q3"],
    })
    quartile_rules = (
        alt.Chart(lines)
        .mark_rule(color=PEER_COLOUR, strokeDash=[4, 3])
        .encode(x="x:Q", tooltip=["label:N", alt.Tooltip("x:Q", format=",.2f")])
    )
    company = pd.DataFrame({"x": [result.value], "label": ["Your company"]})
    company_rule = (
        alt.Chart(company)
        .mark_rule(color=COMPANY_COLOUR, strokeWidth=3)
        .encode(x="x:Q", tooltip=["label:N", alt.Tooltip("x:Q", format=",.2f")])
    )
    return (background + quartile_rules + company_rule).properties(height=180)
