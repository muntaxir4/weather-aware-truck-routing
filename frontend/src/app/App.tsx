import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Divider from '@mui/material/Divider'
import LinearProgress from '@mui/material/LinearProgress'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useState } from 'react'
import { useCorridorForecast, usePlanTrip } from '../api/queries'
import type { TripPlanRequest } from '../api/types'
import { ForecastSlider } from '../features/forecast/ForecastSlider'
import { HeatmapLayer } from '../features/forecast/HeatmapLayer'
import { ROUTE_BOTTOM_LAYER } from '../features/map/layers/RoutesLayer'
import { MapView } from '../features/map/MapView'
import { TripResults } from '../features/routes/TripResults'
import { TripForm } from '../features/trip-form/TripForm'
import { useTripStore } from '../store/tripStore'

const PANEL_WIDTH = 420

export function App() {
  const plan = usePlanTrip()
  const reset = useTripStore((s) => s.reset)
  const [request, setRequest] = useState<TripPlanRequest>()
  const [heatmapOn, setHeatmapOn] = useState(true)
  const shownPlan = plan.isPending ? undefined : plan.data
  const corridor = useCorridorForecast(shownPlan, request)

  const submit = (body: TripPlanRequest) => {
    setRequest(body)
    plan.mutate(body, { onSuccess: (data) => reset(data.recommended_label) })
  }

  return (
    <Box
      sx={{
        height: '100dvh',
        display: 'flex',
        flexDirection: { xs: 'column-reverse', md: 'row' },
        bgcolor: 'background.default',
      }}
    >
      <Box
        component="aside"
        sx={{
          width: { xs: '100%', md: PANEL_WIDTH },
          flexShrink: 0,
          height: { xs: '55dvh', md: '100%' },
          overflowY: 'auto',
          borderRight: { md: 1 },
          borderTop: { xs: 1, md: 0 },
          borderColor: 'divider',
          bgcolor: 'background.paper',
          position: 'relative',
        }}
      >
        {plan.isPending && (
          <LinearProgress sx={{ position: 'sticky', top: 0, zIndex: 1, mb: -0.5 }} />
        )}
        <Stack spacing={2.5} sx={{ p: { xs: 2, sm: 3 } }}>
          <Box>
            <Typography variant="h1">Weather-Aware Truck Routing</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              Compares three truck routes using the forecast at the time you reach each checkpoint,
              your load, and travel time.
            </Typography>
          </Box>

          <TripForm onSubmit={submit} submitting={plan.isPending} />

          {plan.isError && <Alert severity="error">{plan.error.message}</Alert>}

          {(plan.isPending || plan.data) && <Divider />}
          {plan.isPending && <ResultsSkeleton />}
          {plan.data && !plan.isPending && <TripResults plan={plan.data} />}
        </Stack>
      </Box>

      <Box component="main" sx={{ flex: 1, minHeight: 0, position: 'relative' }}>
        <MapView
          plan={shownPlan}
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
              visible={heatmapOn}
              onToggle={setHeatmapOn}
            />
          )}
        </MapView>
      </Box>
    </Box>
  )
}

function ResultsSkeleton() {
  return (
    <Stack spacing={1.5} aria-label="Loading routes">
      <Typography variant="body2" color="text.secondary" role="status">
        Finding three truck routes, then checking the forecast at each checkpoint for the time
        you'll reach it. Long trips take a few seconds.
      </Typography>
      {[0, 1, 2].map((i) => (
        <Skeleton key={i} variant="rounded" height={150} />
      ))}
    </Stack>
  )
}
