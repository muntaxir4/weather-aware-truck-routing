"""Roll checkpoint risk up into per-route numbers the recommendation compares."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .types import RiskLevel


@dataclass(frozen=True, slots=True)
class RouteRiskSummary:
    miles_by_level: dict[RiskLevel, float]
    avg_risk: float
    """Distance-weighted mean of level values: Low 0 … No Travel 4."""
    max_level: RiskLevel

    @property
    def no_travel_mi(self) -> float:
        return self.miles_by_level[RiskLevel.NO_TRAVEL]

    @property
    def severe_mi(self) -> float:
        return self.miles_by_level[RiskLevel.SEVERE]

    @property
    def high_mi(self) -> float:
        return self.miles_by_level[RiskLevel.HIGH]


def summarize(levels: Sequence[RiskLevel], covered_mi: Sequence[float]) -> RouteRiskSummary:
    """`levels[i]` is checkpoint i's risk; `covered_mi[i]` is the road it represents."""
    if len(levels) != len(covered_mi):
        raise ValueError("levels and covered_mi must have the same length")
    miles = {level: 0.0 for level in RiskLevel}
    for level, mi in zip(levels, covered_mi, strict=True):
        miles[level] += mi
    total = sum(covered_mi)
    weighted = sum(int(level) * mi for level, mi in zip(levels, covered_mi, strict=True))
    return RouteRiskSummary(
        miles_by_level=miles,
        avg_risk=weighted / total if total else 0.0,
        max_level=max(levels, default=RiskLevel.LOW),
    )
