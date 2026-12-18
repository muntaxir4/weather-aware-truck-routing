"""Grid of forecast points covering the corridor around the planned routes.

Spacing adapts to trip length so a short trip and a cross-country trip both come out
at roughly `TARGET_POINTS` points, and never more than `MAX_POINTS`: every point is one
location in the weather request, and the free weather tier counts locations per minute.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .geo import cumulative_miles, point_at_mile
from .types import LatLon

MILES_PER_DEG_LAT = 69.0
TARGET_POINTS = 180
MAX_POINTS = 200
MIN_SPACING_MI = 6.0
MIN_BUFFER_MI = 25.0
MAX_BUFFER_MI = 60.0


@dataclass(frozen=True, slots=True)
class CorridorGrid:
    points: tuple[LatLon, ...]
    spacing_deg: float
    """North–south spacing between grid rows, in degrees. The map sizes heatmap blobs from it."""
    buffer_mi: float


def corridor_grid(lines: Sequence[Sequence[LatLon]]) -> CorridorGrid:
    """Grid points within `buffer_mi` of any of the given route lines."""
    lines = [line for line in lines if len(line) >= 2]
    if not lines:
        raise ValueError("At least one line with two points is required")

    cumulatives = [cumulative_miles(line) for line in lines]
    longest_mi = max(c[-1] for c in cumulatives)
    buffer_mi = min(max(0.06 * longest_mi, MIN_BUFFER_MI), MAX_BUFFER_MI)
    # First guess assumes one strip along the longest route; routes that spread apart
    # cover more ground, so widen the spacing until the grid fits the cap.
    area_mi2 = max(longest_mi, 1.0) * 2 * buffer_mi
    spacing_mi = max(math.sqrt(area_mi2 / TARGET_POINTS), MIN_SPACING_MI)

    mean_lat = sum(p.lat for line in lines for p in line) / sum(len(line) for line in lines)
    cos_lat = max(math.cos(math.radians(mean_lat)), 0.2)

    while True:
        dlat = spacing_mi / MILES_PER_DEG_LAT
        dlon = spacing_mi / (MILES_PER_DEG_LAT * cos_lat)
        cells = _cells_near(lines, cumulatives, spacing_mi, buffer_mi, dlat, dlon)
        if len(cells) <= MAX_POINTS:
            break
        # Small steps: the count drops in jumps once spacing nears the buffer width.
        spacing_mi *= 1.08

    points = tuple(LatLon(round(r * dlat, 4), round(c * dlon, 4)) for r, c in sorted(cells))
    return CorridorGrid(points=points, spacing_deg=dlat, buffer_mi=buffer_mi)


def _cells_near(
    lines: Sequence[Sequence[LatLon]],
    cumulatives: Sequence[Sequence[float]],
    spacing_mi: float,
    buffer_mi: float,
    dlat: float,
    dlon: float,
) -> set[tuple[int, int]]:
    """Walk each line in steps of half a grid cell and mark every cell within the buffer."""
    reach = math.ceil(buffer_mi / spacing_mi)
    cells: set[tuple[int, int]] = set()
    step_mi = spacing_mi / 2
    for line, cumulative in zip(lines, cumulatives, strict=True):
        total = cumulative[-1]
        steps = max(1, math.ceil(total / step_mi))
        for i in range(steps + 1):
            p = point_at_mile(line, cumulative, total * i / steps)
            row, col = round(p.lat / dlat), round(p.lon / dlon)
            for dr in range(-reach, reach + 1):
                for dc in range(-reach, reach + 1):
                    if (dr * dr + dc * dc) * spacing_mi * spacing_mi <= buffer_mi * buffer_mi:
                        cells.add((row + dr, col + dc))
    return cells
