"""Risk rules from the brief, checked at every band edge."""

import pytest

from routing.domain.risk import (
    RAIN_IN_HR_THRESHOLDS,
    SNOW_IN_HR_THRESHOLDS,
    WIND_MPH_THRESHOLDS,
    assess,
    level_for,
)
from routing.domain.types import RiskLevel, WeatherSample

L, M, H, S, N = (
    RiskLevel.LOW,
    RiskLevel.MODERATE,
    RiskLevel.HIGH,
    RiskLevel.SEVERE,
    RiskLevel.NO_TRAVEL,
)


def sample(wind=0.0, rain=0.0, snow=0.0, gust=0.0) -> WeatherSample:
    return WeatherSample(wind_mph=wind, gust_mph=gust, rain_in_hr=rain, snow_in_hr=snow)


@pytest.mark.parametrize(
    ("wind_mph", "expected"),
    [
        (0, L), (24.9, L),
        (25, M), (34.9, M),
        (35, H), (44.9, H),
        (45, S), (54.9, S),
        (55, N), (80, N),
    ],
)  # fmt: skip
def test_wind_bands(wind_mph: float, expected: RiskLevel) -> None:
    assert level_for(wind_mph, WIND_MPH_THRESHOLDS) is expected


@pytest.mark.parametrize(
    ("rain_in_hr", "expected"),
    [
        (0, L), (0.099, L),
        (0.10, M), (0.249, M),
        (0.25, H), (0.499, H),
        (0.50, S), (1.00, S),
        (1.001, N), (2.0, N),
    ],
)  # fmt: skip
def test_rain_bands(rain_in_hr: float, expected: RiskLevel) -> None:
    assert level_for(rain_in_hr, RAIN_IN_HR_THRESHOLDS) is expected


@pytest.mark.parametrize(
    ("snow_in_hr", "expected"),
    [
        (0, L), (0.49, L),
        (0.5, M), (0.99, M),
        (1.0, H), (1.99, H),
        (2.0, S), (3.0, S),
        (3.01, N), (5.0, N),
    ],
)  # fmt: skip
def test_snow_bands(snow_in_hr: float, expected: RiskLevel) -> None:
    assert level_for(snow_in_hr, SNOW_IN_HR_THRESHOLDS) is expected


@pytest.mark.parametrize(
    ("wind_mph", "load_lb", "expected"),
    [
        # ≥55 mph: No Travel for any load
        (55, 0, N), (55, 80_000, N),
        # 45–54 mph: No Travel only above 30,000 lb
        (45, 30_000, S), (45, 30_001, N), (54.9, 30_001, N), (50, 10_000, S),
        # 35–44 mph: Severe only above 40,000 lb
        (35, 40_000, H), (35, 40_001, S), (44.9, 40_001, S), (40, 35_000, H),
        # below 35 mph, load never matters
        (34.9, 80_000, M), (10, 80_000, L),
    ],
)  # fmt: skip
def test_load_rules(wind_mph: float, load_lb: float, expected: RiskLevel) -> None:
    assert assess(sample(wind=wind_mph), load_lb).level is expected


def test_worst_condition_wins() -> None:
    result = assess(sample(wind=26, rain=0.3, snow=2.5), load_lb=0)
    assert (result.wind_level, result.rain_level, result.snow_level) == (M, H, S)
    assert result.level is S


def test_load_rule_cannot_lower_level() -> None:
    # Snow already says No Travel; the 35–44 mph load rule (Severe) must not lower it.
    assert assess(sample(wind=40, snow=3.5), load_lb=45_000).level is N


def test_gusts_are_not_classified() -> None:
    assert assess(sample(wind=10, gust=70), load_lb=80_000).level is L


def test_drivers_explain_the_level_worst_first() -> None:
    result = assess(sample(wind=40, rain=0.12), load_lb=42_000)
    assert result.level is S
    assert result.drivers == (
        "Wind 40 mph with 42,000 lb load (over 40,000 lb) → Severe",
        "Wind 40 mph (High)",
        "Rain 0.12 in/hr (Moderate)",
    )


def test_calm_weather_has_no_drivers() -> None:
    result = assess(sample(wind=5), load_lb=20_000)
    assert result.level is L
    assert result.drivers == ()


def test_negative_load_is_rejected() -> None:
    with pytest.raises(ValueError):
        assess(sample(), load_lb=-1)
