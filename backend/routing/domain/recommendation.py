"""Rank routes and explain the ranking.

Order of preference (from the brief, plus No Travel first):
  1. fewest No Travel miles (not in the brief's list, but worse than Severe)
  2. fewest Severe miles
  3. fewest High miles
  4. lowest average risk
  5. shortest travel time
Miles are compared to 0.1 mi and average risk to 0.01, so rounding noise cannot
outweigh a real difference further down the list.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .scoring import RouteRiskSummary


@dataclass(frozen=True, slots=True)
class RouteCandidate:
    label: str
    duration_s: float
    summary: RouteRiskSummary


@dataclass(frozen=True, slots=True)
class RankedRoute:
    label: str
    rank: int
    """1 = recommended."""
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Recommendation:
    ranked: tuple[RankedRoute, ...]
    all_routes_blocked: bool
    """True when even the best route crosses No Travel conditions."""

    @property
    def recommended_label(self) -> str:
        return self.ranked[0].label


_CRITERIA = ("No Travel miles", "Severe miles", "High miles", "average risk", "travel time")


def sort_key(c: RouteCandidate) -> tuple[float, float, float, float, float]:
    s = c.summary
    return (
        round(s.no_travel_mi, 1),
        round(s.severe_mi, 1),
        round(s.high_mi, 1),
        round(s.avg_risk, 2),
        c.duration_s,
    )


def rank_routes(candidates: Sequence[RouteCandidate]) -> Recommendation:
    if not candidates:
        raise ValueError("No routes to rank")
    ordered = sorted(candidates, key=sort_key)
    best = ordered[0]
    ranked = []
    for rank, route in enumerate(ordered, start=1):
        reasons = _why_best(best, ordered[1:]) if rank == 1 else (_why_behind(route, best),)
        ranked.append(RankedRoute(label=route.label, rank=rank, reasons=reasons))
    return Recommendation(
        ranked=tuple(ranked),
        all_routes_blocked=best.summary.no_travel_mi > 0,
    )


def _deciding(a: RouteCandidate, b: RouteCandidate) -> int | None:
    """Index of the first criterion where the two routes differ, or None if they tie."""
    for i, (x, y) in enumerate(zip(sort_key(a), sort_key(b), strict=True)):
        if x != y:
            return i
    return None


def _difference(i: int, worse: RouteCandidate, better: RouteCandidate) -> str:
    if i == 4:
        return format_duration(worse.duration_s - better.duration_s)
    if i == 3:
        return f"{worse.summary.avg_risk - better.summary.avg_risk:.2f}"
    gap = sort_key(worse)[i] - sort_key(better)[i]
    return f"{gap:,.0f}" if gap >= 1 else f"{gap:.1f}"


def _why_best(best: RouteCandidate, others: Sequence[RouteCandidate]) -> tuple[str, ...]:
    if not others:
        return ("Only route available.",)
    # Group routes beaten by the same margin on the same criterion into one sentence.
    groups: dict[tuple[int | None, str], list[str]] = {}
    for other in others:
        i = _deciding(other, best)
        diff = "" if i is None else _difference(i, other, best)
        groups.setdefault((i, diff), []).append(other.label)

    reasons = []
    for (i, diff), labels in groups.items():
        routes = _routes_phrase(labels)
        if i is None:
            reasons.append(f"Same risk and time as {routes}.")
        elif i == 4:
            reasons.append(f"Same risk as {routes}, {diff} faster.")
        else:
            word = "lower" if i == 3 else "fewer"
            reasons.append(f"{diff} {word} {_CRITERIA[i]} than {routes}.")
    return tuple(reasons)


def _routes_phrase(labels: list[str]) -> str:
    if len(labels) == 1:
        return f"Route {labels[0]}"
    return f"Routes {', '.join(labels[:-1])} and {labels[-1]}"


def _why_behind(route: RouteCandidate, best: RouteCandidate) -> str:
    i = _deciding(route, best)
    if i is None:
        return f"Ties with Route {best.label}."
    if i == 4:
        return f"Same risk as Route {best.label} but {_difference(i, route, best)} slower."
    word = "higher" if i == 3 else "more"
    return f"{_difference(i, route, best)} {word} {_CRITERIA[i]} than Route {best.label}."


def format_duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours} h {mins} min"
    if hours:
        return f"{hours} h"
    return f"{mins} min"
