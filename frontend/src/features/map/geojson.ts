import type { Feature, FeatureCollection, LineString, Point } from 'geojson'
import type { TripPlan } from '../../api/types'
import { RISK_COLOR, routeColor } from '../../theme/risk'

export function routesGeoJson(plan: TripPlan): FeatureCollection<LineString> {
  return {
    type: 'FeatureCollection',
    features: plan.routes.map((r): Feature<LineString> => ({
      type: 'Feature',
      properties: { label: r.label, color: routeColor(r.label) },
      geometry: { type: 'LineString', coordinates: r.coordinates },
    })),
  }
}

export function checkpointsGeoJson(plan: TripPlan): FeatureCollection<Point> {
  return {
    type: 'FeatureCollection',
    features: plan.routes.flatMap((r) =>
      r.checkpoints.map((c): Feature<Point> => ({
        type: 'Feature',
        properties: { route: r.label, index: c.index, level: c.level, color: RISK_COLOR[c.level] },
        geometry: { type: 'Point', coordinates: [c.lon, c.lat] },
      })),
    ),
  }
}

export function planBounds(plan: TripPlan): [[number, number], [number, number]] {
  let minLon = Infinity
  let minLat = Infinity
  let maxLon = -Infinity
  let maxLat = -Infinity
  for (const r of plan.routes) {
    for (const [lon, lat] of r.coordinates) {
      if (lon < minLon) minLon = lon
      if (lon > maxLon) maxLon = lon
      if (lat < minLat) minLat = lat
      if (lat > maxLat) maxLat = lat
    }
  }
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ]
}

/** The point halfway along a line by distance (not by vertex count). */
export function midpointByDistance(coords: [number, number][]): [number, number] | undefined {
  return pointAlong(coords, 0.5)
}

/** The point `fraction` (0–1) of the way along a line, measured by distance. */
export function pointAlong(
  coords: [number, number][],
  fraction: number,
): [number, number] | undefined {
  if (coords.length === 0) return undefined
  const seg: number[] = []
  let total = 0
  for (let i = 1; i < coords.length; i++) {
    const [x0, y0] = coords[i - 1]!
    const [x1, y1] = coords[i]!
    const d = Math.hypot((x1 - x0) * Math.cos((((y0 + y1) / 2) * Math.PI) / 180), y1 - y0)
    seg.push(d)
    total += d
  }
  let remaining = total * Math.min(Math.max(fraction, 0), 1)
  for (let i = 0; i < seg.length; i++) {
    const d = seg[i]!
    if (remaining <= d) {
      const t = d === 0 ? 0 : remaining / d
      const [x0, y0] = coords[i]!
      const [x1, y1] = coords[i + 1]!
      return [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t]
    }
    remaining -= d
  }
  return coords[coords.length - 1]
}
