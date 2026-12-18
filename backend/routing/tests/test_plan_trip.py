from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from routing.api import views
from routing.domain.alternatives import (
    is_duplicate,
    is_reasonable,
    overlap,
    route_cells,
    via_points,
)
from routing.domain.geo import haversine_mi
from routing.domain.types import LatLon, RiskLevel, WeatherSample
from routing.services.plan_trip import (
    MAX_WEATHER_POINTS,
    TRACTOR_TRAILER_TARE_LB,
    TripRequest,
    plan_trip,
)

from .fakes import FakeRouting, FakeWeather, straight_path

ORIGIN, DEST = LatLon(41.88, -87.63), LatLon(39.74, -104.99)  # Chicago → Denver


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def request(**overrides) -> TripRequest:
    base = {
        "origin": ORIGIN,
        "destination": DEST,
        "departure_utc": datetime.now(UTC).replace(microsecond=0) + timedelta(hours=2),
        "load_lb": 30_000,
        "interval_mi": 50,
    }
    return TripRequest(**{**base, **overrides})


# --- alternatives ------------------------------------------------------------------


def test_via_points_sit_either_side_of_the_midpoint() -> None:
    base = straight_path([ORIGIN, DEST])
    left, right = via_points(ORIGIN, DEST, base)
    offset = min(0.15 * haversine_mi(ORIGIN, DEST), 120)  # 15% of the trip, capped at 120 mi
    mid = LatLon((ORIGIN.lat + DEST.lat) / 2, (ORIGIN.lon + DEST.lon) / 2)
    for via in (left, right):
        assert haversine_mi(mid, via) == pytest.approx(offset, rel=0.1)
    assert haversine_mi(left, right) == pytest.approx(2 * offset, rel=0.1)


def test_overlap_detects_duplicate_routes() -> None:
    a = route_cells(straight_path([ORIGIN, DEST]))
    b = route_cells(straight_path([ORIGIN, LatLon(43.5, -96.0), DEST]))
    assert overlap(a, a) == 1.0
    assert overlap(b, a) < 0.5
    assert is_duplicate(a, [b, a]) and not is_duplicate(b, [a])


@pytest.mark.parametrize(
    ("fastest_min", "minutes", "expected"),
    [
        (100, 150, True),  # exactly 1.5×
        (100, 150.01, False),  # over 1.5× and 50 min slower
        (100, 300, False),
        (12, 27, True),  # 2.25× but exactly 15 min slower: short trips keep options
        (12, 27.01, False),  # over both limits
        (20, 30, True),
    ],
)
def test_alternatives_must_be_within_one_and_a_half_times_or_15_minutes(
    fastest_min: float, minutes: float, expected: bool
) -> None:
    route = straight_path([ORIGIN, DEST])
    slower = type(route)(route.points, route.distance_mi, minutes * 60, route.time_profile)
    assert is_reasonable(slower, fastest_s=fastest_min * 60) is expected


# --- plan_trip ---------------------------------------------------------------------


def test_plan_returns_three_labelled_ranked_routes() -> None:
    routing = FakeRouting(direct=3)
    plan = plan_trip(request(), routing, FakeWeather())

    assert [r.label for r in plan.routes] == ["A", "B", "C"]
    durations = [r.path.duration_s for r in plan.routes]
    assert durations == sorted(durations)  # A is the fastest
    assert sorted(r.rank for r in plan.routes) == [1, 2, 3]
    assert sum(r.recommended for r in plan.routes) == 1
    assert plan.recommended_label == "A"  # equal (calm) risk, so fastest wins
    assert routing.last_truck is not None
    assert routing.last_truck.gross_weight_lb == TRACTOR_TRAILER_TARE_LB + 30_000


def test_via_points_fill_in_when_provider_returns_one_route() -> None:
    routing = FakeRouting(direct=1)
    plan = plan_trip(request(), routing, FakeWeather())
    assert len(plan.routes) == 3
    assert routing.calls[0] == (2, 2)
    assert routing.calls[1:] == [(3, 0), (3, 0)]
    assert not any("distinct route" in w for w in plan.warnings)


class SlowAlternativeRouting(FakeRouting):
    """Like FakeRouting, but its last alternative and every via route are 2× slower."""

    def routes(self, waypoints, depart_at, truck, alternatives):
        routes = super().routes(waypoints, depart_at, truck, alternatives)
        slow = routes[-1] if len(waypoints) == 2 else routes[0]
        doubled = type(slow)(slow.points, slow.distance_mi, slow.duration_s * 2, slow.time_profile)
        return [*routes[:-1], doubled] if len(waypoints) == 2 else [doubled]


def test_absurd_detours_are_dropped_with_a_warning() -> None:
    plan = plan_trip(request(), SlowAlternativeRouting(direct=3), FakeWeather())
    assert len(plan.routes) == 2
    fastest = min(r.path.duration_s for r in plan.routes)
    assert all(r.path.duration_s <= 1.5 * fastest for r in plan.routes)
    assert any("Only 2 distinct route(s)" in w for w in plan.warnings)


def test_checkpoints_follow_the_interval_and_cover_the_route() -> None:
    plan = plan_trip(request(interval_mi=25), FakeRouting(), FakeWeather())
    for route in plan.routes:
        miles = [c.checkpoint.mile for c in route.checkpoints]
        assert miles[0] == 0 and miles[1] == 25
        assert miles[-1] == pytest.approx(route.path.distance_mi)
        covered = sum(c.checkpoint.covered_mi for c in route.checkpoints)
        assert covered == pytest.approx(route.path.distance_mi)
        etas = [c.checkpoint.eta_utc for c in route.checkpoints]
        assert etas == sorted(etas)


def test_long_trip_coarsens_the_interval_to_fit_the_weather_budget() -> None:
    weather = FakeWeather()
    la, nyc = LatLon(34.05, -118.24), LatLon(40.71, -74.01)
    plan = plan_trip(request(origin=la, destination=nyc, interval_mi=10), FakeRouting(), weather)

    for route in plan.routes:
        miles = [c.checkpoint.mile for c in route.checkpoints]
        assert miles[1] == 25
    assert sum(len(r.checkpoints) for r in plan.routes) <= MAX_WEATHER_POINTS
    assert any("every 25 mi instead of 10 mi" in w for w in plan.warnings)


def test_short_trip_keeps_the_requested_interval() -> None:
    plan = plan_trip(request(interval_mi=10), FakeRouting(), FakeWeather())
    assert plan.routes[0].checkpoints[1].checkpoint.mile == 10
    assert not any("instead of" in w for w in plan.warnings)


def test_storm_on_the_fast_route_moves_the_recommendation() -> None:
    # Route A goes through lat ≈ 40.8 (straight line); B detours north via lat ≈ 41.8.
    def stormy_south(p: LatLon) -> WeatherSample:
        on_route_a = (
            abs(
                p.lat
                - (
                    ORIGIN.lat
                    + (DEST.lat - ORIGIN.lat) * ((p.lon - ORIGIN.lon) / (DEST.lon - ORIGIN.lon))
                )
            )
            < 0.05
        )
        middle = -100 < p.lon < -92
        return WeatherSample(50, 60, 0, 0) if on_route_a and middle else WeatherSample(5, 10, 0, 0)

    plan = plan_trip(request(load_lb=35_000), FakeRouting(direct=3), FakeWeather(stormy_south))
    a = next(r for r in plan.routes if r.label == "A")
    assert a.summary.no_travel_mi > 0  # 50 mph + 35,000 lb (> 30,000) → No Travel
    assert plan.recommended_label != "A"
    assert any("No Travel miles" in reason for reason in a.reasons)


def test_all_blocked_routes_produce_a_warning() -> None:
    storm = FakeWeather(lambda p: WeatherSample(60, 70, 0, 0))
    plan = plan_trip(request(), FakeRouting(), storm)
    assert all(r.summary.max_level is RiskLevel.NO_TRAVEL for r in plan.routes)
    assert any("Consider delaying departure" in w for w in plan.warnings)


def test_routes_are_cached_between_identical_requests() -> None:
    routing = FakeRouting()
    plan_trip(request(), routing, FakeWeather())
    plan_trip(request(), routing, FakeWeather())
    assert len(routing.calls) == 1


# --- API ---------------------------------------------------------------------------


@pytest.fixture
def fake_providers(monkeypatch):
    monkeypatch.setattr(views, "tomtom", lambda: FakeRouting())
    monkeypatch.setattr(views, "OpenMeteoClient", lambda: FakeWeather())


def body(**overrides) -> dict:
    base = {
        "origin": {"lat": ORIGIN.lat, "lon": ORIGIN.lon, "label": "Chicago, IL"},
        "destination": {"lat": DEST.lat, "lon": DEST.lon, "label": "Denver, CO"},
        "departure_at": (datetime.now(UTC) + timedelta(hours=3)).isoformat(),
        "load_lb": 42_000,
        "interval_mi": 25,
    }
    return {**base, **overrides}


def test_plan_endpoint_returns_routes_checkpoints_and_summary(fake_providers) -> None:
    response = APIClient().post("/api/trips/plan/", body(), format="json")
    assert response.status_code == 200, response.content
    data = response.json()
    assert data["recommended_label"] == "A"
    route = data["routes"][0]
    assert set(route) >= {"label", "rank", "reasons", "coordinates", "summary", "checkpoints"}
    assert set(route["summary"]["miles_by_level"]) == {
        "LOW",
        "MODERATE",
        "HIGH",
        "SEVERE",
        "NO_TRAVEL",
    }
    cp = route["checkpoints"][1]
    assert cp["mile"] == 25 and cp["level"] == "LOW" and cp["forecast_available"] is True
    assert route["coordinates"][0] == [ORIGIN.lon, ORIGIN.lat]


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"load_lb": 90_000}, "load_lb"),
        ({"interval_mi": 15}, "interval_mi"),
        ({"departure_at": (datetime.now(UTC) - timedelta(hours=3)).isoformat()}, "departure_at"),
        ({"departure_at": (datetime.now(UTC) + timedelta(days=8)).isoformat()}, "departure_at"),
        ({"destination": {"lat": ORIGIN.lat, "lon": ORIGIN.lon}}, "destination"),
    ],
)
def test_plan_endpoint_validates_input(fake_providers, overrides, field) -> None:
    response = APIClient().post("/api/trips/plan/", body(**overrides), format="json")
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_request"
    assert field in error["details"]
