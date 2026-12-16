"""In-memory providers for service and API tests."""

from __future__ import annotations

import itertools
import time
from collections.abc import Callable, Sequence
from datetime import datetime

from routing.domain.geo import cumulative_miles
from routing.domain.types import LatLon, RoutePath, WeatherSample
from routing.domain.weather import HourlyForecast
from routing.providers.base import TruckSpec

MPH = 55.0


def straight_path(waypoints: Sequence[LatLon], mph: float = MPH, steps: int = 40) -> RoutePath:
    points: list[LatLon] = []
    for a, b in itertools.pairwise(waypoints):
        for i in range(steps):
            t = i / steps
            points.append(LatLon(a.lat + (b.lat - a.lat) * t, a.lon + (b.lon - a.lon) * t))
    points.append(waypoints[-1])
    miles = cumulative_miles(points)[-1]
    seconds = miles / mph * 3600
    return RoutePath(
        points=tuple(points),
        distance_mi=miles,
        duration_s=seconds,
        time_profile=((0.0, 0.0), (miles, seconds)),
    )


class FakeRouting:
    """Returns `direct` routes for a plain A→B request and a straight route through any via."""

    def __init__(self, direct: int = 3):
        self.direct = direct
        self.calls: list[tuple[int, int]] = []
        self.last_truck: TruckSpec | None = None

    def routes(
        self, waypoints: Sequence[LatLon], depart_at: datetime, truck: TruckSpec, alternatives: int
    ) -> list[RoutePath]:
        self.calls.append((len(waypoints), alternatives))
        self.last_truck = truck
        if len(waypoints) > 2:
            return [straight_path(waypoints, mph=50)]
        o, d = waypoints
        mid = LatLon((o.lat + d.lat) / 2, (o.lon + d.lon) / 2)
        offsets = [0.0, 1.0, -1.0][: self.direct]
        return [
            straight_path([o, LatLon(mid.lat + off, mid.lon), d], mph=MPH - i * 5)
            for i, off in enumerate(offsets)
        ]


class FakeWeather:
    """Constant hourly weather, optionally varying by location via `rule`."""

    def __init__(self, rule: Callable[[LatLon], WeatherSample] | None = None):
        self.rule = rule or (lambda p: WeatherSample(5, 10, 0, 0))
        self.points_requested = 0

    def hourly(self, points: Sequence[LatLon]) -> list[HourlyForecast]:
        self.points_requested += len(points)
        start = int(time.time()) // 3600 * 3600 - 2 * 3600
        times = tuple(start + h * 3600 for h in range(24 * 10))
        out = []
        for p in points:
            s = self.rule(p)
            n = len(times)
            out.append(
                HourlyForecast(
                    times=times,
                    wind_mph=(s.wind_mph,) * n,
                    gust_mph=(s.gust_mph,) * n,
                    rain_in_hr=(s.rain_in_hr,) * n,
                    snow_in_hr=(s.snow_in_hr,) * n,
                )
            )
        return out
