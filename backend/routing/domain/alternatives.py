"""Helpers for guaranteeing three distinct routes.

Routing APIs sometimes return fewer alternatives than asked (short trips, sparse road
networks). We then force a different corridor by routing through a via point placed to the
left or right of the fastest route's midpoint, and drop any route that mostly overlaps one
we already have, or that takes far longer than the fastest (a detour no driver would pick).
"""

from __future__ import annotations

import math

from .geo import cumulative_miles, haversine_mi, point_at_mile
from .types import LatLon, RoutePath

MILES_PER_DEG_LAT = 69.0
OVERLAP_CELL_DEG = 0.02  # ~1.4 mi
DUPLICATE_OVERLAP = 0.85
MAX_DURATION_RATIO = 1.5
MIN_EXTRA_S = 15 * 60
"""An alternative is dropped only when it is both over 1.5× the fastest route's time and more
than 15 minutes slower, so a 19-minute option on a 12-minute trip still counts."""


def is_reasonable(route: RoutePath, fastest_s: float) -> bool:
    extra_s = route.duration_s - fastest_s
    return route.duration_s <= MAX_DURATION_RATIO * fastest_s or extra_s <= MIN_EXTRA_S


def via_points(origin: LatLon, destination: LatLon, base: RoutePath) -> list[LatLon]:
    """Two candidates, one each side of `base`'s midpoint, perpendicular to the trip direction."""
    cumulative = cumulative_miles(base.points)
    mid = point_at_mile(base.points, cumulative, cumulative[-1] / 2)

    straight_mi = haversine_mi(origin, destination)
    offset_mi = min(max(0.15 * straight_mi, 8.0), 120.0)

    mean_lat = math.radians((origin.lat + destination.lat) / 2)
    east = (destination.lon - origin.lon) * MILES_PER_DEG_LAT * math.cos(mean_lat)
    north = (destination.lat - origin.lat) * MILES_PER_DEG_LAT
    length = math.hypot(east, north) or 1.0
    perp_east, perp_north = -north / length, east / length

    def shifted(sign: int) -> LatLon:
        d_north = sign * perp_north * offset_mi
        d_east = sign * perp_east * offset_mi
        return LatLon(
            mid.lat + d_north / MILES_PER_DEG_LAT,
            mid.lon + d_east / (MILES_PER_DEG_LAT * math.cos(math.radians(mid.lat))),
        )

    return [shifted(+1), shifted(-1)]


def route_cells(route: RoutePath) -> frozenset[tuple[int, int]]:
    """Grid cells the route passes through, sampled every mile."""
    cumulative = cumulative_miles(route.points)
    total = cumulative[-1]
    steps = max(1, int(total))
    cells = set()
    for i in range(steps + 1):
        p = point_at_mile(route.points, cumulative, total * i / steps)
        cells.add((round(p.lat / OVERLAP_CELL_DEG), round(p.lon / OVERLAP_CELL_DEG)))
    return frozenset(cells)


def overlap(candidate: frozenset[tuple[int, int]], existing: frozenset[tuple[int, int]]) -> float:
    """Share of the candidate's cells that the existing route also passes through."""
    if not candidate:
        return 1.0
    return len(candidate & existing) / len(candidate)


def is_duplicate(
    candidate: frozenset[tuple[int, int]], existing: list[frozenset[tuple[int, int]]]
) -> bool:
    return any(overlap(candidate, other) >= DUPLICATE_OVERLAP for other in existing)
