"""Plan a trip: routes → checkpoints → weather at each ETA → risk → recommendation."""

from __future__ import annotations

import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.core.cache import cache

from ..domain.alternatives import (
    MAX_DURATION_RATIO,
    is_duplicate,
    is_reasonable,
    route_cells,
    via_points,
)
from ..domain.geo import simplify
from ..domain.recommendation import RouteCandidate, rank_routes
from ..domain.risk import assess
from ..domain.sampling import build_checkpoints, fit_interval
from ..domain.scoring import RouteRiskSummary, summarize
from ..domain.types import Checkpoint, LatLon, RiskAssessment, RoutePath, WeatherSample
from ..providers.base import ProviderError, RoutingProvider, TruckSpec, WeatherProvider

log = logging.getLogger(__name__)

ROUTES_WANTED = 3
TRACTOR_TRAILER_TARE_LB = 35_000
"""Empty tractor + trailer weight added to the cargo load to get the gross weight for routing."""
ROUTE_CACHE_TTL_S = 60 * 60
MAP_SIMPLIFY_DEG = 0.0007  # ~70 m: invisible at the zooms used, shrinks payloads ~10x
LABELS = "ABCDEFG"
MAX_WEATHER_POINTS = 380
"""Checkpoints per search across all routes. Open-Meteo's free tier allows 600 locations a
minute, and the corridor heatmap that follows each plan uses up to 200 (see corridor.py)."""


@dataclass(frozen=True, slots=True)
class TripRequest:
    origin: LatLon
    destination: LatLon
    departure_utc: datetime
    load_lb: float
    interval_mi: float


@dataclass(frozen=True, slots=True)
class CheckpointResult:
    checkpoint: Checkpoint
    weather: WeatherSample
    risk: RiskAssessment
    forecast_available: bool


@dataclass(frozen=True, slots=True)
class RouteResult:
    label: str
    path: RoutePath
    map_points: tuple[LatLon, ...]
    arrival_utc: datetime
    checkpoints: tuple[CheckpointResult, ...]
    summary: RouteRiskSummary
    rank: int
    recommended: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TripPlan:
    routes: tuple[RouteResult, ...]
    """In label order: A is the fastest route."""
    recommended_label: str
    warnings: tuple[str, ...]


def plan_trip(req: TripRequest, routing: RoutingProvider, weather: WeatherProvider) -> TripPlan:
    truck = TruckSpec(gross_weight_lb=TRACTOR_TRAILER_TARE_LB + req.load_lb)
    paths = find_routes(routing, req.origin, req.destination, req.departure_utc, truck)
    labelled = list(zip(LABELS, sorted(paths, key=lambda p: p.duration_s), strict=False))

    warnings: list[str] = []
    interval_mi = fit_interval(
        [path.distance_mi for _, path in labelled], req.interval_mi, MAX_WEATHER_POINTS
    )
    if interval_mi != req.interval_mi:
        warnings.append(
            f"This trip is long, so checkpoints are every {interval_mi:g} mi instead of "
            f"{req.interval_mi:g} mi, to stay within the weather service's limits."
        )
    checkpoints = {
        label: build_checkpoints(path, req.departure_utc, interval_mi) for label, path in labelled
    }
    every_point = [c.position for cps in checkpoints.values() for c in cps]
    forecasts = iter(weather.hourly(every_point))

    results_by_label: dict[str, tuple[RoutePath, list[CheckpointResult]]] = {}
    missing_forecast = False
    for label, path in labelled:
        rows = []
        for cp in checkpoints[label]:
            forecast = next(forecasts)
            sample = forecast.at(cp.eta_utc)
            available = forecast.covers(cp.eta_utc)
            missing_forecast |= not available
            rows.append(CheckpointResult(cp, sample, assess(sample, req.load_lb), available))
        results_by_label[label] = (path, rows)

    if missing_forecast:
        warnings.append(
            "Some checkpoints are reached after the forecast ends; "
            "their weather uses the last forecast hour."
        )

    summaries = {
        label: summarize([r.risk.level for r in rows], [r.checkpoint.covered_mi for r in rows])
        for label, (_, rows) in results_by_label.items()
    }
    recommendation = rank_routes(
        [
            RouteCandidate(label=label, duration_s=path.duration_s, summary=summaries[label])
            for label, (path, _) in results_by_label.items()
        ]
    )
    if recommendation.all_routes_blocked:
        warnings.append("Every route crosses No Travel conditions. Consider delaying departure.")
    if len(labelled) < ROUTES_WANTED:
        warnings.append(
            f"Only {len(labelled)} distinct route(s) between these places are within "
            f"{MAX_DURATION_RATIO:g}× the fastest time (or 15 minutes of it)."
        )

    ranked = {r.label: r for r in recommendation.ranked}
    routes = tuple(
        RouteResult(
            label=label,
            path=path,
            map_points=tuple(simplify(path.points, MAP_SIMPLIFY_DEG)),
            arrival_utc=req.departure_utc + timedelta(seconds=path.duration_s),
            checkpoints=tuple(rows),
            summary=summaries[label],
            rank=ranked[label].rank,
            recommended=ranked[label].rank == 1,
            reasons=ranked[label].reasons,
        )
        for label, (path, rows) in results_by_label.items()
    )
    return TripPlan(
        routes=routes,
        recommended_label=recommendation.recommended_label,
        warnings=tuple(warnings),
    )


def find_routes(
    routing: RoutingProvider,
    origin: LatLon,
    destination: LatLon,
    depart_at: datetime,
    truck: TruckSpec,
) -> list[RoutePath]:
    """Up to three distinct routes, cached per origin/destination/departure hour/weight."""
    key = _route_cache_key(origin, destination, depart_at, truck)
    cached = cache.get(key)
    if cached is not None:
        return cached

    routes = routing.routes([origin, destination], depart_at, truck, alternatives=ROUTES_WANTED - 1)
    fastest_s = min(r.duration_s for r in routes)
    distinct: list[RoutePath] = []
    distinct_cells: list[frozenset] = []
    # TomTom's order (its primary route first): the duplicate check is one-directional.
    for route in routes:
        c = route_cells(route)
        if is_reasonable(route, fastest_s) and not is_duplicate(c, distinct_cells):
            distinct.append(route)
            distinct_cells.append(c)

    if len(distinct) < ROUTES_WANTED:
        vias = via_points(origin, destination, distinct[0])

        def via_route(via: LatLon) -> RoutePath | None:
            try:
                return routing.routes([origin, via, destination], depart_at, truck, alternatives=0)[
                    0
                ]
            except ProviderError as exc:
                log.info("via-point route failed: %s", exc.message)
                return None

        with ThreadPoolExecutor(max_workers=len(vias)) as pool:
            extra = [r for r in pool.map(via_route, vias) if r is not None]
        for route in sorted(extra, key=lambda r: r.duration_s):
            c = route_cells(route)
            if (
                len(distinct) < ROUTES_WANTED
                and is_reasonable(route, fastest_s)
                and not is_duplicate(c, distinct_cells)
            ):
                distinct.append(route)
                distinct_cells.append(c)

    result = distinct[:ROUTES_WANTED]
    cache.set(key, result, timeout=ROUTE_CACHE_TTL_S)
    return result


def _route_cache_key(o: LatLon, d: LatLon, depart_at: datetime, truck: TruckSpec) -> str:
    hour = depart_at.replace(minute=0, second=0, microsecond=0).isoformat()
    weight = round(truck.gross_weight_lb / 1000)
    raw = f"{o.lat:.4f},{o.lon:.4f}|{d.lat:.4f},{d.lon:.4f}|{hour}|{weight}"
    return "routes:" + hashlib.sha1(raw.encode()).hexdigest()
