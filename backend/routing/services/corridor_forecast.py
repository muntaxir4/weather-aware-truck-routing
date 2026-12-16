"""Hourly risk for every point in the trip corridor, for the 48 hours after departure.

Uses the same `assess` rules as the checkpoints, so the heatmap and the route ratings
always agree.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..domain.corridor import corridor_grid
from ..domain.risk import assess
from ..domain.types import LatLon
from ..providers.base import WeatherProvider

FORECAST_HOURS = 48


@dataclass(frozen=True, slots=True)
class CorridorForecast:
    start_utc: datetime
    """Hour 0: departure, rounded down to the hour."""
    hours: int
    points: tuple[LatLon, ...]
    spacing_deg: float
    levels: tuple[tuple[int, ...], ...]
    """levels[point][hour] = risk level value (Low 0 … No Travel 4)."""


def corridor_forecast(
    lines: Sequence[Sequence[LatLon]],
    departure_utc: datetime,
    load_lb: float,
    weather: WeatherProvider,
) -> CorridorForecast:
    grid = corridor_grid(lines)
    start = departure_utc.replace(minute=0, second=0, microsecond=0)
    times = [start + timedelta(hours=h) for h in range(FORECAST_HOURS + 1)]

    levels = []
    for forecast in weather.hourly(grid.points):
        levels.append(tuple(int(assess(forecast.at(t), load_lb).level) for t in times))

    return CorridorForecast(
        start_utc=start,
        hours=FORECAST_HOURS,
        points=grid.points,
        spacing_deg=grid.spacing_deg,
        levels=tuple(levels),
    )
