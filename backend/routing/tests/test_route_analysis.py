import itertools
from datetime import UTC, datetime, timedelta

import pytest

from routing.domain.geo import cumulative_miles, haversine_mi, interpolate, simplify
from routing.domain.recommendation import RouteCandidate, format_duration, rank_routes
from routing.domain.sampling import (
    build_checkpoints,
    checkpoint_miles,
    covered_miles,
    fit_interval,
)
from routing.domain.scoring import summarize
from routing.domain.types import LatLon, RiskLevel, RoutePath

L, M, H, S, N = (
    RiskLevel.LOW,
    RiskLevel.MODERATE,
    RiskLevel.HIGH,
    RiskLevel.SEVERE,
    RiskLevel.NO_TRAVEL,
)
DEPART = datetime(2026, 12, 20, 14, 0, tzinfo=UTC)


# --- geo ---------------------------------------------------------------------------


def test_haversine_known_distance() -> None:
    chicago, denver = LatLon(41.8781, -87.6298), LatLon(39.7392, -104.9903)
    assert haversine_mi(chicago, denver) == pytest.approx(920, rel=0.01)


def test_interpolate_clamps_and_interpolates() -> None:
    xs, ys = [0, 10, 20], [0, 100, 400]
    assert interpolate(xs, ys, -5) == 0
    assert interpolate(xs, ys, 5) == 50
    assert interpolate(xs, ys, 15) == 250
    assert interpolate(xs, ys, 99) == 400


def test_simplify_keeps_endpoints_and_drops_collinear_points() -> None:
    line = [LatLon(0, i * 0.01) for i in range(100)]
    assert simplify(line, 0.001) == [line[0], line[-1]]


# --- sampling ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("total", "interval", "expected"),
    [
        (100, 25, [0, 25, 50, 75, 100]),
        (60, 25, [0, 25, 50, 60]),
        (50.5, 25, [0, 25, 50.5]),  # 50 is within 1 mi of the end, so it is dropped
        (8, 10, [0, 8]),
        (0, 10, [0]),
    ],
)
def test_checkpoint_miles(total: float, interval: float, expected: list[float]) -> None:
    assert checkpoint_miles(total, interval) == expected


@pytest.mark.parametrize(
    ("distances", "requested", "budget", "expected"),
    [
        ([100, 100, 100], 10, 380, 10),  # 3 x 11 checkpoints fit
        ([1250, 1250, 1250], 10, 378, 10),  # 3 x 126 checkpoints: exactly the budget
        ([1250, 1250, 1250], 10, 377, 25),  # one over the budget
        ([2800, 2900, 3000], 10, 380, 25),  # ~870 at 10 mi, ~350 at 25 mi
        ([2800, 2900, 3000], 25, 380, 25),
        ([2800, 2900, 3000], 50, 380, 50),  # never finer than asked
        ([9000, 9000, 9000], 10, 380, 50),  # nothing fits: coarsest choice
    ],
)
def test_fit_interval_keeps_searches_within_the_weather_budget(
    distances: list[float], requested: float, budget: int, expected: float
) -> None:
    assert fit_interval(distances, requested, budget) == expected


def test_covered_miles_sum_to_route_length() -> None:
    miles = checkpoint_miles(137, 25)
    covered = covered_miles(miles)
    assert covered[0] == 12.5
    assert covered[-1] == pytest.approx((137 - 125) / 2)
    assert sum(covered) == pytest.approx(137)


def _straight_route(distance_mi: float, time_profile: tuple[tuple[float, float], ...]) -> RoutePath:
    # Due east along the equator: 1 degree of longitude ≈ 69.09 mi.
    points = tuple(
        LatLon(0, lon) for lon in [i * 0.1 for i in range(round(distance_mi / 6.909) + 1)]
    )
    return RoutePath(
        points=points,
        distance_mi=cumulative_miles(points)[-1],
        duration_s=time_profile[-1][1],
        time_profile=time_profile,
    )


def test_eta_follows_the_route_speed_profile() -> None:
    # First 50 mi at 50 mph (1 h), then 50 mi at 25 mph (2 h).
    route = _straight_route(100, ((0, 0), (50, 3600), (100, 3 * 3600)))
    checkpoints = build_checkpoints(route, DEPART, interval_mi=25)
    etas = [c.eta_utc - DEPART for c in checkpoints]
    assert etas[:4] == [timedelta(0), timedelta(minutes=30), timedelta(hours=1), timedelta(hours=2)]
    assert all(a < b for a, b in itertools.pairwise(etas))


def test_checkpoints_sit_on_the_route() -> None:
    route = _straight_route(100, ((0, 0), (100, 7200)))
    checkpoints = build_checkpoints(route, DEPART, interval_mi=10)
    assert checkpoints[0].position == route.points[0]
    assert checkpoints[-1].position == route.points[-1]
    for c in checkpoints:
        assert c.position.lat == pytest.approx(0)
        assert haversine_mi(route.points[0], c.position) == pytest.approx(c.mile, abs=0.05)


def test_naive_departure_is_rejected() -> None:
    route = _straight_route(20, ((0, 0), (20, 1200)))
    with pytest.raises(ValueError):
        build_checkpoints(route, datetime(2026, 12, 20, 14, 0), interval_mi=10)


# --- scoring -----------------------------------------------------------------------


def test_summary_counts_miles_and_weights_average_by_distance() -> None:
    summary = summarize([L, H, S], [10, 30, 60])
    assert summary.miles_by_level[L] == 10
    assert summary.high_mi == 30
    assert summary.severe_mi == 60
    assert summary.no_travel_mi == 0
    assert summary.avg_risk == pytest.approx((0 * 10 + 2 * 30 + 3 * 60) / 100)
    assert summary.max_level is S


# --- recommendation ----------------------------------------------------------------


def route(label: str, levels: list[RiskLevel], hours: float) -> RouteCandidate:
    return RouteCandidate(
        label=label, duration_s=hours * 3600, summary=summarize(levels, [10] * len(levels))
    )


def order(*candidates: RouteCandidate) -> list[str]:
    return [r.label for r in rank_routes(candidates).ranked]


def test_fewest_severe_miles_beats_faster_route() -> None:
    assert order(route("A", [S, L], 5), route("B", [H, H, H, L], 9)) == ["B", "A"]


def test_no_travel_ranks_worse_than_severe() -> None:
    assert order(route("A", [N, L, L], 5), route("B", [S, S, S], 6)) == ["B", "A"]


def test_high_miles_break_severe_tie() -> None:
    assert order(route("A", [S, H, H], 5), route("B", [S, H, L], 6)) == ["B", "A"]


def test_average_risk_breaks_high_tie() -> None:
    assert order(route("A", [M, M, L], 5), route("B", [M, L, L], 6)) == ["B", "A"]


def test_travel_time_breaks_full_risk_tie() -> None:
    assert order(route("A", [M, L], 6), route("B", [M, L], 5)) == ["B", "A"]


def test_reasons_explain_the_deciding_criterion() -> None:
    result = rank_routes([route("A", [S, L], 5), route("B", [L, L], 7), route("C", [L, L], 6)])
    by_label = {r.label: r for r in result.ranked}
    assert result.recommended_label == "C"
    assert by_label["C"].reasons == (
        "Same risk as Route B, 1 h faster.",
        "10 fewer Severe miles than Route A.",
    )
    assert by_label["A"].reasons == ("10 more Severe miles than Route C.",)
    assert by_label["B"].reasons == ("Same risk as Route C but 1 h slower.",)
    assert result.all_routes_blocked is False


def test_reasons_group_routes_beaten_by_the_same_margin() -> None:
    result = rank_routes([route("A", [S, L], 5), route("B", [L, L], 7), route("C", [S, L], 6)])
    assert result.ranked[0].label == "B"
    assert result.ranked[0].reasons == ("10 fewer Severe miles than Routes A and C.",)


def test_flags_when_every_route_has_no_travel_miles() -> None:
    result = rank_routes([route("A", [N, L], 5), route("B", [N, N], 5)])
    assert result.all_routes_blocked is True


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(59 * 60, "59 min"), (3600, "1 h"), (3600 + 5 * 60, "1 h 5 min"), (20, "0 min")],
)
def test_format_duration(seconds: float, expected: str) -> None:
    assert format_duration(seconds) == expected
