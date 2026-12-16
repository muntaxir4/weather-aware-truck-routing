"""Weather risk classification for a single checkpoint.

Rules come from the assessment brief and are kept as data tables so they can be read
(and tested) against the brief directly.

Decisions where the brief is ambiguous:
* Bands include their lower bound (e.g. rain 0.25 in/hr is High, wind 35 mph is High).
  The No Travel lines follow the brief exactly: wind >= 55, rain > 1.00, snow > 3.0.
* Wind means sustained 10 m wind speed. Gusts are reported but not classified.
* A checkpoint's level is the worst of its wind, rain and snow levels.
* Load rules can only raise the level, never lower it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .types import RiskAssessment, RiskLevel, WeatherSample


@dataclass(frozen=True, slots=True)
class Threshold:
    level: RiskLevel
    value: float
    inclusive: bool = True
    """True: the level starts at `value` (>=). False: it starts above it (>)."""

    def reached_by(self, observed: float) -> bool:
        return observed >= self.value if self.inclusive else observed > self.value


# Each table lists where each level starts, mildest first. Below the first entry is Low.
WIND_MPH_THRESHOLDS = (
    Threshold(RiskLevel.MODERATE, 25),
    Threshold(RiskLevel.HIGH, 35),
    Threshold(RiskLevel.SEVERE, 45),
    Threshold(RiskLevel.NO_TRAVEL, 55),
)
RAIN_IN_HR_THRESHOLDS = (
    Threshold(RiskLevel.MODERATE, 0.10),
    Threshold(RiskLevel.HIGH, 0.25),
    Threshold(RiskLevel.SEVERE, 0.50),
    Threshold(RiskLevel.NO_TRAVEL, 1.00, inclusive=False),
)
SNOW_IN_HR_THRESHOLDS = (
    Threshold(RiskLevel.MODERATE, 0.5),
    Threshold(RiskLevel.HIGH, 1.0),
    Threshold(RiskLevel.SEVERE, 2.0),
    Threshold(RiskLevel.NO_TRAVEL, 3.0, inclusive=False),
)


@dataclass(frozen=True, slots=True)
class LoadRule:
    """Heavier trucks face a higher level in strong wind."""

    wind_min_mph: float
    wind_max_mph: float
    """Exclusive upper bound."""
    load_over_lb: float
    level: RiskLevel


# "≥55 mph → No Travel for any load" needs no rule here: the wind table already says it.
LOAD_RULES = (
    LoadRule(wind_min_mph=45, wind_max_mph=55, load_over_lb=30_000, level=RiskLevel.NO_TRAVEL),
    LoadRule(wind_min_mph=35, wind_max_mph=45, load_over_lb=40_000, level=RiskLevel.SEVERE),
)


def level_for(value: float, thresholds: tuple[Threshold, ...]) -> RiskLevel:
    """Return the worst level whose threshold `value` reaches."""
    if math.isnan(value):
        raise ValueError("Weather value is NaN")
    level = RiskLevel.LOW
    for threshold in thresholds:
        if threshold.reached_by(value):
            level = threshold.level
    return level


def load_rule_level(wind_mph: float, load_lb: float) -> LoadRule | None:
    for rule in LOAD_RULES:
        if rule.wind_min_mph <= wind_mph < rule.wind_max_mph and load_lb > rule.load_over_lb:
            return rule
    return None


def assess(weather: WeatherSample, load_lb: float) -> RiskAssessment:
    """Classify one checkpoint's weather for a truck carrying `load_lb` of cargo."""
    if load_lb < 0:
        raise ValueError("load_lb must be >= 0")

    wind_level = level_for(weather.wind_mph, WIND_MPH_THRESHOLDS)
    rain_level = level_for(weather.rain_in_hr, RAIN_IN_HR_THRESHOLDS)
    snow_level = level_for(weather.snow_in_hr, SNOW_IN_HR_THRESHOLDS)

    reasons: list[tuple[RiskLevel, str]] = []
    if wind_level > RiskLevel.LOW:
        reasons.append((wind_level, f"Wind {weather.wind_mph:.0f} mph ({wind_level.label})"))
    if rain_level > RiskLevel.LOW:
        reasons.append((rain_level, f"Rain {weather.rain_in_hr:.2f} in/hr ({rain_level.label})"))
    if snow_level > RiskLevel.LOW:
        reasons.append((snow_level, f"Snow {weather.snow_in_hr:.1f} in/hr ({snow_level.label})"))

    level = max(wind_level, rain_level, snow_level)

    rule = load_rule_level(weather.wind_mph, load_lb)
    if rule is not None and rule.level > wind_level:
        reasons.append(
            (
                rule.level,
                f"Wind {weather.wind_mph:.0f} mph with {load_lb:,.0f} lb load "
                f"(over {rule.load_over_lb:,.0f} lb) → {rule.level.label}",
            )
        )
        level = max(level, rule.level)

    # Worst reason first; stable sort keeps wind/rain/snow order within a level.
    reasons.sort(key=lambda item: item[0], reverse=True)
    return RiskAssessment(
        level=level,
        wind_level=wind_level,
        rain_level=rain_level,
        snow_level=snow_level,
        drivers=tuple(text for _, text in reasons),
    )
