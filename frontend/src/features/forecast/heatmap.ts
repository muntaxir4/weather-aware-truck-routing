import type { ExpressionSpecification } from 'maplibre-gl'
import type { FeatureCollection, Point } from 'geojson'
import type { CorridorForecast } from '../../api/types'
import { RISK_COLOR } from '../../theme/risk'

/** One feature per grid point, with that point's level for every hour as r0…r48.
 * Built once per forecast; the slider only changes which property the layer reads. */
export function heatmapGeoJson(forecast: CorridorForecast): FeatureCollection<Point> {
  return {
    type: 'FeatureCollection',
    features: forecast.points.map((coordinates, i) => {
      const properties: Record<string, number> = {}
      forecast.levels[i]?.forEach((level, hour) => {
        properties[`r${hour}`] = level
      })
      return { type: 'Feature', properties, geometry: { type: 'Point', coordinates } }
    }),
  }
}

const levelAt = (hour: number): ExpressionSpecification => ['coalesce', ['get', `r${hour}`], 0]

/**
 * Why not MapLibre's kernel-density `heatmap` layer: it adds up neighbouring weights, so a
 * wide patch of Moderate points renders as High and a small No Travel core renders as High.
 * Here every grid point is a soft disc in its exact risk color. Overlapping discs blend into
 * a continuous field, and the color at any spot never claims more risk than the rules give.
 */
export function corridorColor(hour: number): ExpressionSpecification {
  return [
    'match',
    levelAt(hour),
    1,
    RISK_COLOR.MODERATE,
    2,
    RISK_COLOR.HIGH,
    3,
    RISK_COLOR.SEVERE,
    4,
    RISK_COLOR.NO_TRAVEL,
    'rgba(0,0,0,0)',
  ]
}

export function corridorOpacity(hour: number): ExpressionSpecification {
  return ['case', ['>', levelAt(hour), 0], 0.55, 0]
}

/** Worse levels draw on top of milder ones where discs overlap. */
export function corridorSortKey(hour: number): ExpressionSpecification {
  return levelAt(hour)
}

/** Disc radius as a multiple of the grid spacing: a little over 1 closes the gaps. */
const RADIUS_PER_SPACING = 1.25

/**
 * Radius that tracks the grid spacing at every zoom, so neighbouring discs always overlap.
 * Pixels per degree double with each zoom level, and Web Mercator stretches distances by
 * 1/cos(latitude).
 */
export function corridorRadius(spacingDeg: number, meanLat: number): ExpressionSpecification {
  const mercator = 1 / Math.cos((meanLat * Math.PI) / 180)
  const atZoom0 = ((spacingDeg * 512) / 360) * mercator * RADIUS_PER_SPACING
  return ['interpolate', ['exponential', 2], ['zoom'], 0, atZoom0, 16, atZoom0 * 2 ** 16]
}

export function meanLatitude(forecast: CorridorForecast): number {
  if (forecast.points.length === 0) return 0
  return forecast.points.reduce((sum, [, lat]) => sum + lat, 0) / forecast.points.length
}

/** Count of grid points at Moderate or worse in a given hour. */
export function elevatedCount(forecast: CorridorForecast, hour: number): number {
  let n = 0
  for (const row of forecast.levels) if ((row[hour] ?? 0) > 0) n++
  return n
}
