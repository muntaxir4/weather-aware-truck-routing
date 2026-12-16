"""Core value types shared by the domain modules. No Django, no I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum


class RiskLevel(IntEnum):
    """Ordered so that comparisons and max() mean "worse"."""

    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def label(self) -> str:
        return _LABELS[self]


_LABELS = {
    RiskLevel.LOW: "Low",
    RiskLevel.MODERATE: "Moderate",
    RiskLevel.HIGH: "High",
    RiskLevel.SEVERE: "Severe",
    RiskLevel.NO_TRAVEL: "No Travel",
}


@dataclass(frozen=True, slots=True)
class LatLon:
    lat: float
    lon: float


@dataclass(frozen=True, slots=True)
class WeatherSample:
    """Weather at one place and time, in the units the risk rules use."""

    wind_mph: float
    """Sustained wind at 10 m. This is what the wind thresholds apply to."""
    gust_mph: float
    """Shown to the driver for context; not used in classification."""
    rain_in_hr: float
    snow_in_hr: float


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    level: RiskLevel
    wind_level: RiskLevel
    rain_level: RiskLevel
    snow_level: RiskLevel
    drivers: tuple[str, ...]
    """Human-readable reasons for the level, worst first. Empty when everything is Low."""


@dataclass(frozen=True, slots=True)
class RoutePath:
    """A route as the routing provider returns it, normalised to domain units."""

    points: tuple[LatLon, ...]
    distance_mi: float
    duration_s: float
    time_profile: tuple[tuple[float, float], ...]
    """Monotonic (distance_mi, elapsed_s) pairs along the route, from (0, 0) to the end.
    Used to estimate when the truck reaches any point, following real speed changes."""


@dataclass(frozen=True, slots=True)
class Checkpoint:
    index: int
    mile: float
    position: LatLon
    eta_utc: datetime
    covered_mi: float
    """Miles of road this checkpoint represents when counting miles per risk level."""
