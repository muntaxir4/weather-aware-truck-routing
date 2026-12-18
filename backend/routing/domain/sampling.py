"""Place checkpoints along a route and estimate when the truck reaches each one."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

from .geo import cumulative_miles, interpolate, point_at_mile
from .types import Checkpoint, RoutePath

INTERVAL_CHOICES_MI = (10, 25, 50)


def checkpoint_miles(total_mi: float, interval_mi: float) -> list[float]:
    """Mile 0, every `interval_mi` after it, and the destination.

    A multiple that falls within 1 mile of the destination is dropped, so the last two
    checkpoints are not nearly on top of each other.
    """
    if interval_mi <= 0:
        raise ValueError("interval_mi must be > 0")
    if total_mi <= 0:
        return [0.0]
    miles = [0.0]
    mile = interval_mi
    while mile < total_mi - 1.0:
        miles.append(mile)
        mile += interval_mi
    miles.append(total_mi)
    return miles


def fit_interval(distances_mi: Sequence[float], requested_mi: float, max_checkpoints: int) -> float:
    """The requested interval, or the next coarser choice if the routes together would need
    more than `max_checkpoints` checkpoints. The coarsest choice is used if nothing fits."""
    options = sorted(c for c in INTERVAL_CHOICES_MI if c >= requested_mi) or [requested_mi]
    for interval in options:
        total = sum(len(checkpoint_miles(d, interval)) for d in distances_mi)
        if total <= max_checkpoints:
            return interval
    return options[-1]


def covered_miles(miles: list[float]) -> list[float]:
    """Road each checkpoint represents: half the gap to each neighbour. Sums to the total."""
    if len(miles) == 1:
        return [0.0]
    covered = []
    for i, mile in enumerate(miles):
        before = (mile - miles[i - 1]) / 2 if i > 0 else 0.0
        after = (miles[i + 1] - mile) / 2 if i < len(miles) - 1 else 0.0
        covered.append(before + after)
    return covered


def elapsed_seconds_at(route: RoutePath, mile: float) -> float:
    """Driving time from the origin to `mile`, following the route's own speed profile."""
    distances = [d for d, _ in route.time_profile]
    seconds = [s for _, s in route.time_profile]
    return interpolate(distances, seconds, mile)


def build_checkpoints(
    route: RoutePath, departure_utc: datetime, interval_mi: float
) -> list[Checkpoint]:
    if departure_utc.tzinfo is None:
        raise ValueError("departure_utc must be timezone-aware")
    cumulative = cumulative_miles(route.points)
    # The provider's distance can differ slightly from the summed geometry; scale so
    # checkpoint miles match the distance the driver is shown.
    geometry_mi = cumulative[-1] or 1.0
    scale = geometry_mi / route.distance_mi if route.distance_mi else 1.0

    miles = checkpoint_miles(route.distance_mi, interval_mi)
    covered = covered_miles(miles)
    return [
        Checkpoint(
            index=i,
            mile=mile,
            position=point_at_mile(route.points, cumulative, mile * scale),
            eta_utc=departure_utc + timedelta(seconds=elapsed_seconds_at(route, mile)),
            covered_mi=covered[i],
        )
        for i, mile in enumerate(miles)
    ]
