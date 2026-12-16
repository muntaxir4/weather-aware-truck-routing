"""Hourly forecast series and sampling it at an arbitrary time."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime

from .types import WeatherSample


@dataclass(frozen=True, slots=True)
class HourlyForecast:
    """Hourly values for one location. `times` are unix seconds (UTC), ascending."""

    times: tuple[int, ...]
    wind_mph: tuple[float, ...]
    gust_mph: tuple[float, ...]
    rain_in_hr: tuple[float, ...]
    snow_in_hr: tuple[float, ...]

    def covers(self, when: datetime) -> bool:
        return bool(self.times) and self.times[0] <= when.timestamp() <= self.times[-1]

    def at(self, when: datetime) -> WeatherSample:
        """Weather at `when`, linearly interpolated between the two surrounding hours.

        Times outside the series are clamped to the nearest hour; callers check `covers`
        first when that matters.
        """
        if not self.times:
            raise ValueError("Empty forecast")
        t = when.timestamp()
        i = bisect_right(self.times, t)
        if i == 0:
            return self._sample(0, 0, 0.0)
        if i == len(self.times):
            last = len(self.times) - 1
            return self._sample(last, last, 0.0)
        t0, t1 = self.times[i - 1], self.times[i]
        return self._sample(i - 1, i, (t - t0) / (t1 - t0))

    def hour_index(self, when: datetime) -> int:
        """Index of the hour slot at or just before `when` (clamped)."""
        i = bisect_right(self.times, when.timestamp()) - 1
        return max(0, min(i, len(self.times) - 1))

    def sample_at_index(self, i: int) -> WeatherSample:
        return self._sample(i, i, 0.0)

    def _sample(self, i: int, j: int, f: float) -> WeatherSample:
        def lerp(values: tuple[float, ...]) -> float:
            return values[i] + (values[j] - values[i]) * f

        return WeatherSample(
            wind_mph=lerp(self.wind_mph),
            gust_mph=lerp(self.gust_mph),
            rain_in_hr=lerp(self.rain_in_hr),
            snow_in_hr=lerp(self.snow_in_hr),
        )
