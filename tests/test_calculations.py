import pytest

from benchmark import calculations as calc
from benchmark import config


def test_quartiles_match_excel_quartile_inc():
    assert calc.quartiles([1, 2, 3, 4, 5]) == (2, 3, 4)
    assert calc.quartiles([1, 2, 3, 4]) == pytest.approx((1.75, 2.5, 3.25))


@pytest.mark.parametrize("value, direction, expected", [
    (6, config.HIGHER, 100),
    (0, config.HIGHER, 0),
    (3, config.HIGHER, 50),   # beats 2 of 5, ties 1
    (1, config.LOWER, 90),    # beats 4 of 5, ties 1
    (6, config.LOWER, 0),
    (2, config.CONTEXT, 30),
])
def test_percentile_rank(value, direction, expected):
    assert calc.percentile_rank(value, [1, 2, 3, 4, 5], direction) == pytest.approx(expected)


def test_rank_position():
    assert calc.rank_position(10, [1, 2, 3], config.HIGHER) == 1
    assert calc.rank_position(10, [1, 2, 3], config.LOWER) == 4
    assert calc.rank_position(2, [1, 2, 3], config.HIGHER) == 2


@pytest.mark.parametrize("value, direction, expected", [
    (3, config.HIGHER, 5),   # Q3 is 8
    (9, config.HIGHER, 0),
    (7, config.LOWER, 3),    # Q1 is 4
    (2, config.LOWER, 0),
    (5, config.CONTEXT, None),
])
def test_gap_to_top_quartile(value, direction, expected):
    assert calc.gap_to_top_quartile(value, q1=4, q3=8, direction=direction) == expected


@pytest.mark.parametrize("value, direction, expected", [
    (9, config.HIGHER, calc.TOP),
    (7, config.HIGHER, calc.UPPER),
    (5, config.HIGHER, calc.LOWER_MID),
    (3, config.HIGHER, calc.BOTTOM),
    (3, config.LOWER, calc.TOP),
    (5, config.LOWER, calc.UPPER),
    (7, config.LOWER, calc.LOWER_MID),
    (9, config.LOWER, calc.BOTTOM),
    (9, config.CONTEXT, calc.CTX_HIGH),
    (3, config.CONTEXT, calc.CTX_LOW),
])
def test_quartile_position(value, direction, expected):
    assert calc.quartile_position(value, 4, 6, 8, direction) == expected


def test_run_benchmark_excludes_the_company_itself(companies):
    company = companies.iloc[-1]  # every KPI = 9; peers are 1..8
    result = calc.run_benchmark(companies, company, calc.PeerFilter())

    assert result.n_peers == 8
    assert "T-9" not in set(result.peers["company_id"])
    calls = next(r for r in result.results if r.kpi.key == "calls_per_rep_per_day")
    assert (calls.q1, calls.median, calls.q3) == pytest.approx((2.75, 4.5, 6.25))
    assert calls.percentile == 100
    assert calls.gap == 0
    assert calls.rank == 1
    assert len(result.results) == len(config.KPIS)


def test_filters_combine(companies):
    companies.loc[:2, "region"] = "Asia-Pacific"
    peers = calc.get_peer_group(
        companies, calc.PeerFilter(size_bands=("Mid",), regions=("Europe",))
    )
    assert len(peers) == 6
    assert set(peers["region"]) == {"Europe"}


def test_filter_description():
    assert calc.PeerFilter().describe() == "All companies"
    assert calc.PeerFilter(regions=("Europe",)).describe() == "Region: Europe"
