import type { Route } from '../../api/types'
import { pointAlong } from './geojson'

const MS_PER_HOUR = 3_600_000

export interface TruckState {
  /** [lon, lat] */
  position: [number, number]
  mile: number
  arrived: boolean
}

function departureMs(route: Route): number | undefined {
  const first = route.checkpoints[0]
  return first ? Date.parse(first.eta) : undefined
}

/** Driving time from departure to arrival, in hours. */
export function tripHours(route: Route): number {
  const start = departureMs(route)
  return start === undefined ? 0 : (Date.parse(route.arrival_at) - start) / MS_PER_HOUR
}

/**
 * Where the truck is `hours` after departure. Between checkpoints the mile is interpolated by
 * time, so it follows the same speed profile as the checkpoint ETAs.
 */
export function truckAt(route: Route, hours: number): TruckState | undefined {
  const start = departureMs(route)
  const cps = route.checkpoints
  if (start === undefined || route.coordinates.length === 0) return undefined
  const t = start + hours * MS_PER_HOUR

  let mile = route.distance_mi
  let arrived = true
  for (let i = 1; i < cps.length; i++) {
    const a = cps[i - 1]!
    const b = cps[i]!
    const ta = Date.parse(a.eta)
    const tb = Date.parse(b.eta)
    if (t < tb) {
      const f = tb > ta ? Math.max(0, (t - ta) / (tb - ta)) : 0
      mile = a.mile + (b.mile - a.mile) * f
      arrived = false
      break
    }
  }
  const fraction = route.distance_mi > 0 ? mile / route.distance_mi : 0
  const position = pointAlong(route.coordinates, fraction)
  return position && { position, mile, arrived }
}
