import Box from '@mui/material/Box'
import { useMediaQuery, useTheme } from '@mui/material'
import { useState } from 'react'
import { useCorridorForecast, usePlanTrip } from '../api/queries'
import type { TripPlan, TripPlanRequest } from '../api/types'
import { ForecastSlider } from '../features/forecast/ForecastSlider'
import { HeatmapLayer } from '../features/forecast/HeatmapLayer'
import { ROUTE_BOTTOM_LAYER } from '../features/map/layers/RoutesLayer'
import { MapView } from '../features/map/MapView'
import { formatDuration, formatMiles } from '../lib/format'
import { useTripStore } from '../store/tripStore'
import { FloatingPanel, PANEL_GAP_PX, PANEL_WIDTH } from './FloatingPanel'
import { PhoneSheet, SHEET_PEEK_PX } from './PhoneSheet'
import { PlannerContent } from './PlannerContent'

export function App() {
  const plan = usePlanTrip()
  const reset = useTripStore((s) => s.reset)
  const selectedRoute = useTripStore((s) => s.selectedRoute)
  const [request, setRequest] = useState<TripPlanRequest>()
  const [heatmapOn, setHeatmapOn] = useState(true)
  const [panelOpen, setPanelOpen] = useState(true)
  const shownPlan = plan.isPending ? undefined : plan.data
  const corridor = useCorridorForecast(shownPlan, request)

  const theme = useTheme()
  // From md up the planner floats over the map; below that it lives in a bottom sheet.
  const floating = useMediaQuery(theme.breakpoints.up('md'))
  const mapInsetLeft = floating && panelOpen ? PANEL_WIDTH + 2 * PANEL_GAP_PX : 0

  const submit = (body: TripPlanRequest) => {
    setRequest(body)
    // On phones, drop the sheet so the routes are seen arriving on the map; the peek strip
    // shows progress. Reopen it if planning fails so the error is visible.
    if (!floating) setPanelOpen(false)
    plan.mutate(body, {
      onSuccess: (data) => reset(data.recommended_label),
      onError: () => setPanelOpen(true),
    })
  }

  const content = (headerAction?: React.ReactNode) => (
    <PlannerContent
      data={plan.data}
      pending={plan.isPending}
      error={plan.error}
      onSubmit={submit}
      headerAction={headerAction}
    />
  )

  return (
    <Box
      sx={{
        height: '100dvh',
        position: 'relative',
        bgcolor: 'background.default',
        // On phones the map ends above the sheet's peek strip.
        pb: floating ? 0 : `${SHEET_PEEK_PX}px`,
      }}
    >
      <Box component="main" sx={{ height: '100%', position: 'relative' }}>
        <MapView
          plan={shownPlan}
          insetLeft={mapInsetLeft}
          endpoints={request && { origin: request.origin, destination: request.destination }}
          underlay={
            corridor.data && (
              <HeatmapLayer
                forecast={corridor.data}
                visible={heatmapOn}
                beforeId={ROUTE_BOTTOM_LAYER}
              />
            )
          }
        >
          {shownPlan && (
            <ForecastSlider
              forecast={corridor.data}
              loading={corridor.isFetching}
              error={corridor.error}
              onRetry={() => void corridor.refetch()}
              visible={heatmapOn}
              onToggle={setHeatmapOn}
              route={shownPlan.routes.find((r) => r.label === selectedRoute)}
              insetLeft={mapInsetLeft}
            />
          )}
        </MapView>
      </Box>

      {floating ? (
        <FloatingPanel
          open={panelOpen}
          onOpenChange={setPanelOpen}
          pending={plan.isPending}
          showLabel={
            plan.data ? `Trip · Route ${plan.data.recommended_label} recommended` : 'Plan a trip'
          }
        >
          {content}
        </FloatingPanel>
      ) : (
        <PhoneSheet
          open={panelOpen}
          onOpenChange={setPanelOpen}
          pending={plan.isPending}
          {...peekText(plan.data, plan.isPending, plan.error)}
        >
          {content()}
        </PhoneSheet>
      )}
    </Box>
  )
}

function peekText(
  data: TripPlan | undefined,
  pending: boolean,
  error: Error | null,
): { title: string; subtitle: string } {
  if (pending)
    return { title: 'Checking routes and weather…', subtitle: 'This takes a few seconds.' }
  if (error) return { title: "Couldn't plan the trip", subtitle: error.message }
  const best = data?.routes.find((r) => r.label === data.recommended_label)
  if (best)
    return {
      title: `Route ${best.label} recommended · ${formatDuration(best.duration_s)} · ${formatMiles(best.distance_mi)}`,
      subtitle: 'Swipe up for all routes and why they rank',
    }
  return { title: 'Plan a trip', subtitle: 'Swipe up to enter origin, destination and load' }
}
