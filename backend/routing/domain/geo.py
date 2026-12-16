"""Small geometry helpers on WGS84 lat/lon. Accurate enough for road-scale distances."""

from __future__ import annotations

import itertools
import math
from bisect import bisect_left
from collections.abc import Sequence

from .types import LatLon

EARTH_RADIUS_MI = 3958.7613
METERS_PER_MILE = 1609.344


def haversine_mi(a: LatLon, b: LatLon) -> float:
    lat1, lat2 = math.radians(a.lat), math.radians(b.lat)
    dlat = lat2 - lat1
    dlon = math.radians(b.lon - a.lon)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(min(1.0, math.sqrt(h)))


def cumulative_miles(points: Sequence[LatLon]) -> list[float]:
    """Distance from the first point to each point along the line."""
    totals = [0.0]
    for prev, cur in itertools.pairwise(points):
        totals.append(totals[-1] + haversine_mi(prev, cur))
    return totals


def point_at_mile(points: Sequence[LatLon], cumulative: Sequence[float], mile: float) -> LatLon:
    """Position `mile` miles along the line, interpolated between vertices."""
    if not points:
        raise ValueError("points is empty")
    if mile <= 0:
        return points[0]
    if mile >= cumulative[-1]:
        return points[-1]
    i = bisect_left(cumulative, mile)
    start, end = cumulative[i - 1], cumulative[i]
    a, b = points[i - 1], points[i]
    t = 0.0 if end == start else (mile - start) / (end - start)
    return LatLon(a.lat + (b.lat - a.lat) * t, a.lon + (b.lon - a.lon) * t)


def interpolate(xs: Sequence[float], ys: Sequence[float], x: float) -> float:
    """Piecewise-linear y(x) for increasing xs, clamped at both ends."""
    if not xs:
        raise ValueError("xs is empty")
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_left(xs, x)
    x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
    return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def simplify(points: Sequence[LatLon], tolerance_deg: float) -> list[LatLon]:
    """Ramer–Douglas–Peucker simplification, used to keep route payloads small for the map.

    Works in degrees, which is fine for display. Distances are always measured on
    the full-resolution line, never the simplified one.
    """
    if len(points) <= 2:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    tol_sq = tolerance_deg * tolerance_deg
    while stack:
        first, last = stack.pop()
        a, b = points[first], points[last]
        max_dist, index = -1.0, -1
        for i in range(first + 1, last):
            d = _segment_distance_sq(points[i], a, b)
            if d > max_dist:
                max_dist, index = d, i
        if index != -1 and max_dist > tol_sq:
            keep[index] = True
            stack.extend(((first, index), (index, last)))
    return [p for p, k in zip(points, keep, strict=True) if k]


def _segment_distance_sq(p: LatLon, a: LatLon, b: LatLon) -> float:
    dx, dy = b.lon - a.lon, b.lat - a.lat
    if dx == 0 and dy == 0:
        return (p.lon - a.lon) ** 2 + (p.lat - a.lat) ** 2
    t = max(0.0, min(1.0, ((p.lon - a.lon) * dx + (p.lat - a.lat) * dy) / (dx * dx + dy * dy)))
    px, py = a.lon + t * dx, a.lat + t * dy
    return (p.lon - px) ** 2 + (p.lat - py) ** 2
