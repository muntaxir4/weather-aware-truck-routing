"""Open-Meteo hourly forecast adapter (free, no key, non-commercial use).

Requests are cut down three ways, because Open-Meteo counts every location toward its daily limit:
* points are snapped to a 0.05° grid (~3.5 mi), so nearby checkpoints share one forecast;
* each grid cell's forecast is cached for 30 min, so later searches reuse it;
* uncached cells are fetched in batches of up to 100 locations, several batches at once.

Every request uses the same window (from 2 h ago to 10 days ahead, starting on the hour),
so a cached cell serves any departure time the API accepts.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import httpx
from django.core.cache import cache

from ..domain.types import LatLon
from ..domain.weather import HourlyForecast
from .base import ProviderError
from .http import http_client

log = logging.getLogger(__name__)

URL = "https://api.open-meteo.com/v1/forecast"
CELL_DEG = 0.05
BATCH_SIZE = 100
CACHE_TTL_S = 30 * 60
PAST_HOURS = 2
WINDOW_HOURS = 10 * 24
VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall")


def snap(p: LatLon) -> LatLon:
    return LatLon(
        round(round(p.lat / CELL_DEG) * CELL_DEG, 4), round(round(p.lon / CELL_DEG) * CELL_DEG, 4)
    )


class OpenMeteoClient:
    def __init__(self, http: httpx.Client | None = None, max_workers: int = 4):
        self._http = http or http_client()
        self._max_workers = max_workers

    def hourly(self, points: Sequence[LatLon]) -> list[HourlyForecast]:
        if not points:
            return []
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) - timedelta(
            hours=PAST_HOURS
        )
        cells = [snap(p) for p in points]
        unique = list(dict.fromkeys(cells))
        keys = {cell: f"om:{start:%Y%m%d%H}:{cell.lat:.2f},{cell.lon:.2f}" for cell in unique}

        found: dict[LatLon, HourlyForecast] = {}
        cached = cache.get_many(list(keys.values()))
        for cell, key in keys.items():
            if key in cached:
                found[cell] = cached[key]

        missing = [cell for cell in unique if cell not in found]
        if missing:
            batches = [missing[i : i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]
            with ThreadPoolExecutor(max_workers=self._max_workers) as pool:
                results = list(pool.map(lambda b: self._fetch(b, start), batches))
            fetched = {
                cell: f
                for batch, res in zip(batches, results, strict=True)
                for cell, f in zip(batch, res, strict=True)
            }
            cache.set_many({keys[c]: f for c, f in fetched.items()}, timeout=CACHE_TTL_S)
            found.update(fetched)

        log.info("weather: %d points, %d cells, %d fetched", len(points), len(unique), len(missing))
        return [found[cell] for cell in cells]

    def _fetch(self, cells: list[LatLon], start: datetime) -> list[HourlyForecast]:
        end = start + timedelta(hours=WINDOW_HOURS)
        params = {
            "latitude": ",".join(f"{c.lat:.4f}" for c in cells),
            "longitude": ",".join(f"{c.lon:.4f}" for c in cells),
            "hourly": ",".join(VARIABLES),
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "GMT",
            "timeformat": "unixtime",
            "start_hour": start.strftime("%Y-%m-%dT%H:%M"),
            "end_hour": end.strftime("%Y-%m-%dT%H:%M"),
        }
        try:
            response = self._http.get(URL, params=params)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            log.warning("Open-Meteo %s: %s", exc.response.status_code, exc.response.text[:300])
            if exc.response.status_code == 429:
                raise ProviderError(
                    _rate_limit_message(exc.response.text),
                    code="weather_rate_limited",
                    http_status=503,
                ) from exc
            raise ProviderError("The weather service rejected the request.") from exc
        except httpx.HTTPError as exc:
            raise ProviderError("The weather service is unreachable. Try again shortly.") from exc

        body = response.json()
        items = body if isinstance(body, list) else [body]
        if len(items) != len(cells):
            raise ProviderError("The weather service returned an unexpected response.")
        return [parse_forecast(item) for item in items]


def _rate_limit_message(body: str) -> str:
    """Open-Meteo's free tier caps locations per minute, hour and day; say which one hit."""
    reason = body.lower()
    if "daily" in reason:
        wait = "Try again tomorrow"
    elif "hourly" in reason:
        wait = "Try again later this hour"
    else:
        wait = "Wait a minute and try again"
    return f"The free weather service's usage limit was reached. {wait}."


def parse_forecast(item: dict) -> HourlyForecast:
    hourly = item["hourly"]
    rain = _filled(hourly["rain"])
    showers = _filled(hourly["showers"])
    return HourlyForecast(
        times=tuple(int(t) for t in hourly["time"]),
        wind_mph=_filled(hourly["wind_speed_10m"]),
        gust_mph=_filled(hourly["wind_gusts_10m"]),
        # Open-Meteo splits liquid precipitation into large-scale rain and convective showers.
        rain_in_hr=tuple(r + s for r, s in zip(rain, showers, strict=True)),
        snow_in_hr=_filled(hourly["snowfall"]),
    )


def _filled(values: list[float | None]) -> tuple[float, ...]:
    """Replace gaps (null) with the last known value, or 0 before any value."""
    out: list[float] = []
    last = 0.0
    for v in values:
        if v is not None:
            last = float(v)
        out.append(last)
    return tuple(out)
