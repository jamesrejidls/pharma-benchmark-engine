"""The rule: nothing is shown for a peer group of fewer than 5 companies."""

import pandas as pd
import pytest

from benchmark import config
from benchmark.charts import axis_range, distribution_chart
from benchmark.calculations import (
    PeerFilter, PeerGroupTooSmall, benchmark_kpi, get_peer_group, run_benchmark,
)
from conftest import make_companies


def test_minimum_is_five():
    assert config.MIN_PEERS == 5


@pytest.mark.parametrize("n", [0, 1, 4])
def test_small_group_is_refused(n):
    data = make_companies(6)
    data.loc[: n - 1 if n else -1, "region"] = "Latin America"
    with pytest.raises(PeerGroupTooSmall):
        get_peer_group(data, PeerFilter(regions=("Latin America",)))


def test_exactly_five_is_allowed():
    assert len(get_peer_group(make_companies(5), PeerFilter())) == 5


def test_company_does_not_count_towards_the_five():
    data = make_companies(5)  # only 4 once the company itself is removed
    with pytest.raises(PeerGroupTooSmall):
        run_benchmark(data, data.iloc[0], PeerFilter())

    six = make_companies(6)
    assert run_benchmark(six, six.iloc[0], PeerFilter()).n_peers == 5


def test_missing_values_cannot_shrink_a_group_below_five():
    values = pd.Series([1, 2, 3, 4, None, None])
    with pytest.raises(PeerGroupTooSmall):
        benchmark_kpi(config.KPIS[0], 2, values)


def test_message_is_clear_and_does_not_leak_the_count():
    with pytest.raises(PeerGroupTooSmall) as error:
        get_peer_group(make_companies(3), PeerFilter())
    message = str(error.value)
    assert "fewer than 5" in message
    assert "3" not in message


def test_chart_hides_extremes_and_small_group_curve():
    data = make_companies(9)
    data.loc[7, "calls_per_rep_per_day"] = 19.0  # an outlier among the peers
    result = run_benchmark(data, data.iloc[-1], PeerFilter())
    calls = next(r for r in result.results if r.kpi.key == "calls_per_rep_per_day")

    low, high = axis_range(calls)
    assert high < 19  # the axis does not reach out to the peer maximum

    spec = distribution_chart(calls, result.peers[calls.kpi.key]).to_dict()
    assert [layer["mark"]["type"] for layer in spec["layer"]] == ["rect", "rule", "rule"]
