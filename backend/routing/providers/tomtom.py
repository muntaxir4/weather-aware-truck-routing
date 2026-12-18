"""TomTom adapter: truck routing (Routing API) and place search (Search API).

Only this module knows TomTom's request and response formats. It returns domain types.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

import httpx

from ..domain.geo import METERS_PER_MILE
from ..domain.types import LatLon, RoutePath
from .base import Place, ProviderError, TruckSpec
from .http import http_client

log = logging.getLogger(__name__)

BASE_URL = "https://api.tomtom.com"
LB_PER_KG = 2.20462
COUNTRIES = "US,CA"
ROUTING_TIMEOUT = httpx.Timeout(45.0, connect=5.0)
"""A cross-country truck route with three alternatives and guidance takes TomTom 15–20 s."""


class TomTomClient:
    def __init__(self, api_key: str, http: httpx.Client | None = None):
        if not api_key:
            raise ProviderError(
                "Routing is not configured (TOMTOM_API_KEY is missing).",
                code="not_configured",
                http_status=503,
            )
        self._key = api_key
        self._http = http or http_client()

    # --- search ------------------------------------------------------------------------

    def search(self, query: str, limit: int = 5) -> list[Place]:
        body = self._get(
            f"/search/2/search/{quote(query, safe='')}.json",
            {
                "typeahead": "true",
                "limit": limit,
                "countrySet": COUNTRIES,
                "idxSet": "Geo,PAD,Addr,Str",
            },
            what="Place search",
        )
        return [_place(r) for r in body.get("results", []) if "position" in r]

    # --- routing -----------------------------------------------------------------------

    def routes(
        self,
        waypoints: Sequence[LatLon],
        depart_at: datetime,
        truck: TruckSpec,
        alternatives: int,
    ) -> list[RoutePath]:
        locations = ":".join(f"{p.lat:.6f},{p.lon:.6f}" for p in waypoints)
        params: dict[str, str | int] = {
            "travelMode": "truck",
            "vehicleCommercial": "true",
            "vehicleWeight": round(truck.gross_weight_lb / LB_PER_KG),
            "maxAlternatives": alternatives,
            "instructionsType": "coded",
            "routeRepresentation": "polyline",
            "departAt": _depart_at_param(depart_at),
        }
        body = self._get(
            f"/routing/1/calculateRoute/{locations}/json",
            params,
            what="Routing",
            timeout=ROUTING_TIMEOUT,
        )
        routes = [parse_route(r) for r in body.get("routes", [])]
        if not routes:
            raise ProviderError(
                "No truck route found between these places.", code="no_route", http_status=422
            )
        return routes

    # --- plumbing ----------------------------------------------------------------------

    def _get(
        self, path: str, params: dict, *, what: str, timeout: httpx.Timeout | None = None
    ) -> dict:
        try:
            response = self._http.get(
                BASE_URL + path,
                params={**params, "key": self._key},
                timeout=timeout or self._http.timeout,
            )
        except httpx.TimeoutException as exc:
            raise ProviderError(f"{what} service took too long. Try again shortly.") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"{what} service is unreachable. Try again shortly.") from exc

        if response.status_code == 200:
            return response.json()

        detail = _error_detail(response)
        log.warning("TomTom %s %s: %s", what, response.status_code, detail)
        if response.status_code == 400:
            if "NO_ROUTE_FOUND" in detail or "MAP_MATCHING" in detail:
                raise ProviderError(
                    "No truck route found between these places.", code="no_route", http_status=422
                )
            raise ProviderError(
                f"{what} request was rejected: {detail}", code="bad_request", http_status=422
            )
        if response.status_code in (403, 401):
            raise ProviderError(f"{what} service rejected the API key.", http_status=502)
        if response.status_code == 429:
            raise ProviderError(f"{what} service is busy. Try again in a minute.", http_status=503)
        raise ProviderError(f"{what} service failed. Try again shortly.")


def _depart_at_param(depart_at: datetime) -> str:
    # TomTom rejects departure times in the past; anything up to "now" means leave now.
    if depart_at <= datetime.now(UTC) + timedelta(minutes=1):
        return "now"
    return depart_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _error_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text[:200]
    err = body.get("detailedError") or body.get("error") or {}
    if isinstance(err, dict):
        return str(err.get("message") or err.get("code") or body)[:300]
    return str(err)[:300]


def _place(result: dict) -> Place:
    address = result.get("address", {})
    if result.get("type") == "Geography" and address.get("municipality"):
        parts = [address.get("municipality"), address.get("countrySubdivision")]
        label = ", ".join(p for p in parts if p)
    else:
        label = address.get("freeformAddress") or result.get("poi", {}).get("name", "Unknown place")
    pos = result["position"]
    return Place(label=label, position=LatLon(float(pos["lat"]), float(pos["lon"])))


def parse_route(route: dict) -> RoutePath:
    summary = route["summary"]
    distance_mi = summary["lengthInMeters"] / METERS_PER_MILE
    duration_s = float(summary["travelTimeInSeconds"])

    points: list[LatLon] = []
    for leg in route.get("legs", []):
        leg_points = [LatLon(p["latitude"], p["longitude"]) for p in leg.get("points", [])]
        # Consecutive legs share their joining point.
        if points and leg_points and leg_points[0] == points[-1]:
            leg_points = leg_points[1:]
        points.extend(leg_points)
    if len(points) < 2:
        raise ProviderError("The routing service returned a route without geometry.")

    return RoutePath(
        points=tuple(points),
        distance_mi=distance_mi,
        duration_s=duration_s,
        time_profile=_time_profile(
            route.get("guidance", {}).get("instructions", []), distance_mi, duration_s
        ),
    )


def _time_profile(
    instructions: list[dict], distance_mi: float, duration_s: float
) -> tuple[tuple[float, float], ...]:
    """(mile, elapsed seconds) pairs from guidance instructions, which carry cumulative
    offset and travel time. Falls back to constant speed if guidance is missing."""
    profile = [(0.0, 0.0)]
    for ins in instructions:
        if "routeOffsetInMeters" not in ins or "travelTimeInSeconds" not in ins:
            continue
        mile = ins["routeOffsetInMeters"] / METERS_PER_MILE
        seconds = float(ins["travelTimeInSeconds"])
        last_mile, last_s = profile[-1]
        if mile > last_mile and seconds >= last_s:
            profile.append((mile, seconds))
    if profile[-1][0] < distance_mi:
        profile.append((distance_mi, max(duration_s, profile[-1][1])))
    return tuple(profile)
