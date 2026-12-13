"""Write a plain-English summary of a benchmark (rule-based, no AI service)."""

from . import config
from .calculations import BOTTOM, TOP, Benchmark, KpiResult


def strengths_and_gaps(benchmark: Benchmark) -> tuple[list, list]:
    """Return (strengths, gaps) as KpiResults, most notable first."""
    scored = [r for r in benchmark.results if r.kpi.direction != config.CONTEXT]
    strengths = sorted(
        (r for r in scored if r.position == TOP), key=lambda r: -r.percentile
    )
    gaps = sorted(
        (r for r in scored if r.position == BOTTOM), key=lambda r: r.percentile
    )
    return strengths, gaps


def describe_strength(r: KpiResult) -> str:
    return (
        f"{r.kpi.name}: {r.kpi.format(r.value)} against a peer median of "
        f"{r.kpi.format(r.median)}; better than {r.percentile:.0f}% of peers."
    )


def describe_gap(r: KpiResult) -> str:
    # A gap in a percentage KPI is in percentage points, not percent.
    if r.kpi.unit == "%":
        amount = f"{r.gap:,.{r.kpi.decimals}f} percentage points"
    else:
        amount = r.kpi.format(r.gap)
    verb = "reduce it by" if r.kpi.direction == config.LOWER else "raise it by"
    return (
        f"{r.kpi.name}: {r.kpi.format(r.value)} against a peer median of "
        f"{r.kpi.format(r.median)}; {verb} {amount} to reach the top quartile."
    )


def describe_context(r: KpiResult) -> str:
    side = "above" if r.value > r.median else "below" if r.value < r.median else "at"
    return (
        f"{r.kpi.name}: {r.kpi.format(r.value)}, {side} the peer median of "
        f"{r.kpi.format(r.median)}."
    )


def headline(benchmark: Benchmark) -> str:
    strengths, gaps = strengths_and_gaps(benchmark)
    scored = [r for r in benchmark.results if r.kpi.direction != config.CONTEXT]
    ahead = sum(r.percentile > 50 for r in scored)
    return (
        f"{benchmark.company['company_name']} beats most peers on {ahead} of "
        f"{len(scored)} performance KPIs, with {len(strengths)} in the top "
        f"quartile and {len(gaps)} in the bottom quartile "
        f"(compared with {benchmark.n_peers} peers)."
    )


def build_summary(benchmark: Benchmark) -> dict:
    """All summary text, shared by the app and the exports."""
    strengths, gaps = strengths_and_gaps(benchmark)
    context = [r for r in benchmark.results if r.kpi.direction == config.CONTEXT]
    return {
        "headline": headline(benchmark),
        "strengths": [describe_strength(r) for r in strengths],
        "gaps": [describe_gap(r) for r in gaps],
        "context": [describe_context(r) for r in context],
    }
