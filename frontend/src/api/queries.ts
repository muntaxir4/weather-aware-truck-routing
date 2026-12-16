import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import type {
  CorridorForecast,
  CorridorForecastRequest,
  Place,
  TripPlan,
  TripPlanRequest,
} from './types'

export function usePlaceSearch(query: string) {
  const q = query.trim()
  return useQuery({
    queryKey: ['geocode', q.toLowerCase()],
    queryFn: ({ signal }) =>
      apiFetch<Place[]>(`/api/geocode/?q=${encodeURIComponent(q)}`, { signal }),
    enabled: q.length >= 2,
    staleTime: 24 * 60 * 60_000,
    placeholderData: keepPreviousData,
  })
}

export function usePlanTrip() {
  return useMutation({
    mutationFn: (body: TripPlanRequest) =>
      apiFetch<TripPlan>('/api/trips/plan/', { method: 'POST', body: JSON.stringify(body) }),
  })
}

const MAX_LINE_POINTS = 300

/** Keep every k-th vertex (plus the last) so the request stays small. */
export function downsample(coords: [number, number][], max = MAX_LINE_POINTS): [number, number][] {
  if (coords.length <= max) return coords
  const step = Math.ceil(coords.length / (max - 1))
  const out = coords.filter((_, i) => i % step === 0)
  const last = coords[coords.length - 1]!
  if (out[out.length - 1] !== last) out.push(last)
  return out
}

export function useCorridorForecast(
  plan: TripPlan | undefined,
  request: TripPlanRequest | undefined,
) {
  const body: CorridorForecastRequest | undefined =
    plan && request
      ? {
          departure_at: request.departure_at,
          load_lb: request.load_lb,
          lines: plan.routes.map((r) => downsample(r.coordinates)),
        }
      : undefined
  return useQuery({
    queryKey: [
      'corridor',
      request?.departure_at,
      request?.load_lb,
      request?.origin,
      request?.destination,
    ],
    queryFn: ({ signal }) =>
      apiFetch<CorridorForecast>('/api/trips/corridor-forecast/', {
        method: 'POST',
        body: JSON.stringify(body),
        signal,
      }),
    enabled: Boolean(body),
    staleTime: 15 * 60_000,
  })
}
