"""Benchmark maths and the confidentiality rule.

Every result shown in the app or exported goes through `run_benchmark`, so the
minimum-peer rule is enforced here rather than in the user interface.

Conventions
  * The company being benchmarked is never part of its own peer group.
  * Quartiles use linear interpolation (same as Excel's QUARTILE.INC).
  * Percentile is "performance" percentile: the share of peers the company
    beats, counting ties as half. For "lower is better" KPIs a low value
    therefore gets a high percentile. For context KPIs it is simply the share
    of peers with a smaller value.
"""

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from . import config

TOP, UPPER, LOWER_MID, BOTTOM = (
    "Top quartile", "Above median", "Below median", "Bottom quartile",
)
# Context KPIs are described by size, not by quality.
CTX_HIGH, CTX_ABOVE, CTX_BELOW, CTX_LOW = (
    "Highest quarter", "Above median", "Below median", "Lowest quarter",
)


class PeerGroupTooSmall(Exception):
    """Raised when a peer group is too small to be shown."""

    def __init__(self) -> None:
        # Deliberately does not say how many companies matched.
        super().__init__(
            f"This peer group cannot be shown: fewer than {config.MIN_PEERS} "
            "other companies match the filters. Results are hidden to protect "
            "confidentiality. Widen the peer group by removing a filter."
        )


@dataclass(frozen=True)
class PeerFilter:
    """Peer-group selection. An empty tuple means "no restriction"."""

    size_bands: tuple = ()
    therapy_areas: tuple = ()
    regions: tuple = ()

    def describe(self) -> str:
        parts = [
            ("Size", self.size_bands),
            ("Therapy area", self.therapy_areas),
            ("Region", self.regions),
        ]
        chosen = [f"{label}: {', '.join(v)}" for label, v in parts if v]
        return "; ".join(chosen) if chosen else "All companies"


@dataclass(frozen=True)
class KpiResult:
    kpi: config.Kpi
    value: float
    n_peers: int
    q1: float
    median: float
    q3: float
    percentile: float
    rank: int          # 1 = best (context KPIs: 1 = largest), among peers + company
    gap: float | None  # improvement needed to reach the top quartile
    position: str


@dataclass(frozen=True)
class Benchmark:
    company: dict
    peer_filter: PeerFilter
    peers: pd.DataFrame
    results: list

    @property
    def n_peers(self) -> int:
        return len(self.peers)


def get_peer_group(
    data: pd.DataFrame, peer_filter: PeerFilter, exclude_id: str | None = None
) -> pd.DataFrame:
    """Return the matching companies, or raise PeerGroupTooSmall."""
    mask = pd.Series(True, index=data.index)
    for column, allowed in (
        ("size_band", peer_filter.size_bands),
        ("therapy_area", peer_filter.therapy_areas),
        ("region", peer_filter.regions),
    ):
        if allowed:
            mask &= data[column].isin(allowed)
    if exclude_id is not None:
        mask &= data["company_id"] != exclude_id

    peers = data[mask]
    if len(peers) < config.MIN_PEERS:
        raise PeerGroupTooSmall()
    return peers


def quartiles(values: Sequence[float]) -> tuple[float, float, float]:
    """Return (Q1, median, Q3)."""
    q1, median, q3 = np.percentile(np.asarray(values, dtype=float), [25, 50, 75])
    return float(q1), float(median), float(q3)


def percentile_rank(value: float, peers: Sequence[float], direction: str) -> float:
    """Share of peers (0-100) that the company beats; ties count as half."""
    array = np.asarray(peers, dtype=float)
    beaten = (array > value) if direction == config.LOWER else (array < value)
    ties = array == value
    return float((beaten.sum() + 0.5 * ties.sum()) / len(array) * 100)


def rank_position(value: float, peers: Sequence[float], direction: str) -> int:
    """1 + number of peers that are strictly better (context: strictly larger)."""
    array = np.asarray(peers, dtype=float)
    better = (array < value) if direction == config.LOWER else (array > value)
    return int(better.sum()) + 1


def gap_to_top_quartile(value: float, q1: float, q3: float, direction: str) -> float | None:
    """How far the company must improve to reach the top quartile.

    0 means it is already there. Context KPIs have no "top", so return None.
    """
    if direction == config.HIGHER:
        return max(0.0, q3 - value)
    if direction == config.LOWER:
        return max(0.0, value - q1)
    return None


def quartile_position(value: float, q1: float, median: float, q3: float, direction: str) -> str:
    """Name the quarter of the peer distribution the value falls in."""
    if direction == config.CONTEXT:
        if value >= q3:
            return CTX_HIGH
        if value >= median:
            return CTX_ABOVE
        return CTX_BELOW if value > q1 else CTX_LOW

    # Flip the sign for "lower is better" so one set of comparisons works.
    if direction == config.LOWER:
        value, q1, median, q3 = -value, -q3, -median, -q1
    if value >= q3:
        return TOP
    if value >= median:
        return UPPER
    return LOWER_MID if value > q1 else BOTTOM


def benchmark_kpi(kpi: config.Kpi, value: float, peer_values: pd.Series) -> KpiResult:
    """Benchmark one KPI. Raises PeerGroupTooSmall if too few peer values."""
    values = peer_values.dropna().to_numpy(dtype=float)
    if len(values) < config.MIN_PEERS:
        raise PeerGroupTooSmall()

    q1, median, q3 = quartiles(values)
    return KpiResult(
        kpi=kpi,
        value=float(value),
        n_peers=len(values),
        q1=q1,
        median=median,
        q3=q3,
        percentile=percentile_rank(value, values, kpi.direction),
        rank=rank_position(value, values, kpi.direction),
        gap=gap_to_top_quartile(value, q1, q3, kpi.direction),
        position=quartile_position(value, q1, median, q3, kpi.direction),
    )


def run_benchmark(
    data: pd.DataFrame, company: Mapping, peer_filter: PeerFilter
) -> Benchmark:
    """Compare one company (a row from the data, or a submission) with peers."""
    company = dict(company)
    peers = get_peer_group(data, peer_filter, exclude_id=company.get("company_id"))
    results = [
        benchmark_kpi(kpi, company[kpi.key], peers[kpi.key]) for kpi in config.KPIS
    ]
    return Benchmark(company, peer_filter, peers, results)
