"""Interfaces the services depend on. Concrete adapters (TomTom, Open-Meteo) implement them,
so a different routing or weather vendor is a one-file swap."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from ..domain.types import LatLon, RoutePath
from ..domain.weather import HourlyForecast


class ProviderError(Exception):
    """An external service failed or returned nothing usable."""

    def __init__(self, message: str, *, code: str = "upstream_error", http_status: int = 502):
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status


@dataclass(frozen=True, slots=True)
class Place:
    label: str
    position: LatLon


@dataclass(frozen=True, slots=True)
class TruckSpec:
    gross_weight_lb: float


class GeocodingProvider(Protocol):
    def search(self, query: str, limit: int = 5) -> list[Place]: ...


class RoutingProvider(Protocol):
    def routes(
        self,
        waypoints: Sequence[LatLon],
        depart_at: datetime,
        truck: TruckSpec,
        alternatives: int,
    ) -> list[RoutePath]:
        """Fastest route first. `waypoints` is origin, optional via points, destination."""
        ...


class WeatherProvider(Protocol):
    def hourly(self, points: Sequence[LatLon]) -> list[HourlyForecast]:
        """One forecast per point, in the same order, covering at least the next 9 days."""
        ...
