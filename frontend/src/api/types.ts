import type { RiskLevel } from '../theme/risk'

/** Mirrors backend/routing/api/serializers.py. */

export interface Place {
  label: string
  lat: number
  lon: number
}

export type IntervalMi = 10 | 25 | 50

export interface TripPlanRequest {
  origin: Place
  destination: Place
  departure_at: string
  load_lb: number
  interval_mi: IntervalMi
}

export interface Weather {
  wind_mph: number
  gust_mph: number
  rain_in_hr: number
  snow_in_hr: number
}

export interface Checkpoint {
  index: number
  mile: number
  lat: number
  lon: number
  eta: string
  covered_mi: number
  weather: Weather
  level: RiskLevel
  wind_level: RiskLevel
  rain_level: RiskLevel
  snow_level: RiskLevel
  drivers: string[]
  forecast_available: boolean
}

export interface RouteSummary {
  miles_by_level: Record<RiskLevel, number>
  avg_risk: number
  max_level: RiskLevel
}

export interface Route {
  label: string
  rank: number
  recommended: boolean
  reasons: string[]
  distance_mi: number
  duration_s: number
  arrival_at: string
  /** [lon, lat] pairs. */
  coordinates: [number, number][]
  summary: RouteSummary
  checkpoints: Checkpoint[]
}

export interface TripPlan {
  recommended_label: string
  warnings: string[]
  routes: Route[]
}

export interface ApiErrorBody {
  error: { code: string; message: string; details?: unknown }
}

export interface CorridorForecastRequest {
  departure_at: string
  load_lb: number
  lines: [number, number][][]
}

export interface CorridorForecast {
  /** Hour 0 = the departure time. */
  start_at: string
  /** Frames run 0..hours. */
  hours: number
  spacing_deg: number
  /** [lon, lat] per grid point. */
  points: [number, number][]
  /** levels[point][hour], 0 (Low) … 4 (No Travel). */
  levels: number[][]
}
