import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { Place, TripPlan, TripPlanRequest } from './types'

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
