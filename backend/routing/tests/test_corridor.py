import itertools
from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from routing.api import views
from routing.domain.corridor import MAX_POINTS, TARGET_POINTS, corridor_grid
from routing.domain.geo import haversine_mi
from routing.domain.types import LatLon, WeatherSample
from routing.services.corridor_forecast import FORECAST_HOURS, corridor_forecast

from .fakes import FakeWeather

CHICAGO, DENVER = LatLon(41.88, -87.63), LatLon(39.74, -104.99)
LINE = [CHICAGO, LatLon(41.26, -95.93), DENVER]


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def distance_to_line_mi(p: LatLon, line: list[LatLon], samples: int = 400) -> float:
    pts = [
        LatLon(a.lat + (b.lat - a.lat) * t / samples, a.lon + (b.lon - a.lon) * t / samples)
        for a, b in itertools.pairwise(line)
        for t in range(samples + 1)
    ]
    return min(haversine_mi(p, q) for q in pts)


def test_grid_size_stays_near_target_for_long_and_short_trips() -> None:
    long_grid = corridor_grid([LINE])
    short_grid = corridor_grid([[CHICAGO, LatLon(41.6, -87.3)]])
    assert 0.5 * TARGET_POINTS <= len(long_grid.points) <= MAX_POINTS
    assert len(short_grid.points) <= MAX_POINTS


def test_grid_stays_under_the_cap_when_routes_spread_apart() -> None:
    # Los Angeles → New York by three routes that drift ~300 mi apart mid-country.
    la, nyc = LatLon(34.05, -118.24), LatLon(40.71, -74.01)
    lines = [[la, LatLon(37.4 + off, -96.1), nyc] for off in (-4.5, 0.0, 4.5)]
    grid = corridor_grid(lines)
    assert 0.5 * TARGET_POINTS <= len(grid.points) <= MAX_POINTS
    # Still covers every route end to end.
    spacing_mi = grid.spacing_deg * 69
    for line in lines:
        for anchor in line:
            assert min(haversine_mi(anchor, p) for p in grid.points) <= spacing_mi


def test_grid_points_stay_inside_the_buffer_and_cover_the_route() -> None:
    grid = corridor_grid([LINE])
    spacing_mi = grid.spacing_deg * 69
    for p in grid.points:
        assert distance_to_line_mi(p, LINE) <= grid.buffer_mi + spacing_mi
    # Every point along the route has a grid point nearby.
    for anchor in LINE:
        assert min(haversine_mi(anchor, p) for p in grid.points) <= spacing_mi


def test_grid_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        corridor_grid([[CHICAGO]])


def test_corridor_forecast_uses_the_risk_rules_per_hour() -> None:
    # 50 mph wind everywhere: Severe on its own, No Travel above 30,000 lb.
    windy = FakeWeather(lambda p: WeatherSample(50, 60, 0, 0))
    depart = datetime.now(UTC) + timedelta(hours=3, minutes=20)

    light = corridor_forecast([LINE], depart, 10_000, windy)
    heavy = corridor_forecast([LINE], depart, 35_000, windy)

    assert light.start_utc == depart.replace(second=0, microsecond=0)  # hour 0 = departure
    assert all(len(row) == FORECAST_HOURS + 1 for row in light.levels)
    assert {v for row in light.levels for v in row} == {3}
    assert {v for row in heavy.levels for v in row} == {4}


def test_corridor_endpoint(monkeypatch) -> None:
    monkeypatch.setattr(views, "OpenMeteoClient", lambda: FakeWeather())
    body = {
        "departure_at": (datetime.now(UTC) + timedelta(hours=2)).isoformat(),
        "load_lb": 20_000,
        "lines": [[[p.lon, p.lat] for p in LINE]],
    }
    response = APIClient().post("/api/trips/corridor-forecast/", body, format="json")
    assert response.status_code == 200, response.content
    data = response.json()
    assert data["hours"] == 48
    assert len(data["points"]) == len(data["levels"]) > 0
    assert len(data["levels"][0]) == 49


def test_corridor_endpoint_rejects_bad_coordinates(monkeypatch) -> None:
    monkeypatch.setattr(views, "OpenMeteoClient", lambda: FakeWeather())
    body = {
        "departure_at": (datetime.now(UTC) + timedelta(hours=2)).isoformat(),
        "load_lb": 20_000,
        "lines": [[[-87.6, 41.8], [500, 41.0]]],
    }
    response = APIClient().post("/api/trips/corridor-forecast/", body, format="json")
    assert response.status_code == 400
