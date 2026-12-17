import ChevronLeftRoundedIcon from '@mui/icons-material/ChevronLeftRounded'
import MenuOpenRoundedIcon from '@mui/icons-material/MenuOpenRounded'
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Box from '@mui/material/Box'
import Divider from '@mui/material/Divider'
import IconButton from '@mui/material/IconButton'
import LinearProgress from '@mui/material/LinearProgress'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { alpha, useMediaQuery, useTheme } from '@mui/material'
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
/** Gap between the floating panel and the window edge (px; also used for map padding). */
const PANEL_GAP_PX = 12

export function App() {
  const plan = usePlanTrip()
  const reset = useTripStore((s) => s.reset)
  const [request, setRequest] = useState<TripPlanRequest>()
  const [heatmapOn, setHeatmapOn] = useState(true)
  const shownPlan = plan.isPending ? undefined : plan.data
  const theme = useTheme()
  // From md up the panel floats over a full-screen map; below that it stacks under the map.
  const floating = useMediaQuery(theme.breakpoints.up('md'))
  const [panelOpen, setPanelOpen] = useState(true)
  const mapInsetLeft = floating && panelOpen ? PANEL_WIDTH + 2 * PANEL_GAP_PX : 0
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
        position: 'relative',
        bgcolor: 'background.default',
      }}
    >
      <Box
        component="aside"
        id="trip-panel"
        aria-label="Trip planner"
        inert={floating && !panelOpen}
        sx={(t) => ({
          position: 'relative',
          height: '55dvh',
          flexShrink: 0,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          borderTop: 1,
          borderColor: 'divider',
          bgcolor: 'background.paper',
          [t.breakpoints.up('md')]: {
            position: 'absolute',
            zIndex: 2,
            top: PANEL_GAP_PX,
            left: PANEL_GAP_PX,
            bottom: PANEL_GAP_PX,
            height: 'auto',
            width: PANEL_WIDTH,
            border: 1,
            borderColor: alpha(t.palette.common.white, 0.6),
            borderRadius: 2,
            boxShadow: t.shadows[8],
            // Frosted glass over the map. Blur stays moderate: the map redraws every frame
            // while panning, and the blur is recomputed with it.
            bgcolor: alpha(t.palette.background.paper, 0.8),
            backdropFilter: 'blur(14px) saturate(160%)',
            WebkitBackdropFilter: 'blur(14px) saturate(160%)',
            '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))':
              { bgcolor: 'background.paper' },
            transform: panelOpen ? 'none' : `translateX(calc(-100% - ${2 * PANEL_GAP_PX}px))`,
            visibility: panelOpen ? 'visible' : 'hidden',
            transition: t.transitions.create(['transform', 'visibility'], {
              duration: t.transitions.duration.standard,
              easing: t.transitions.easing.easeInOut,
            }),
            '@media (prefers-reduced-motion: reduce)': { transition: 'none' },
          },
        })}
      >
        {plan.isPending && (
          <LinearProgress sx={{ position: 'absolute', top: 0, left: 0, right: 0, zIndex: 1 }} />
        )}
        <Box sx={{ flex: 1, minHeight: 0, overflowY: 'auto' }}>
          <Stack spacing={2.5} sx={{ p: { xs: 2, sm: 3 } }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'flex-start' }}>
              <Box sx={{ flex: 1 }}>
                <Typography variant="h1">Weather-Aware Truck Routing</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  Compares three truck routes using the forecast at the time you reach each
                  checkpoint, your load, and travel time.
                </Typography>
              </Box>
              {floating && (
                <Tooltip title="Hide panel">
                  <IconButton
                    aria-label="Hide trip panel"
                    aria-controls="trip-panel"
                    aria-expanded={panelOpen}
                    onClick={() => setPanelOpen(false)}
                    size="small"
                    sx={{ mt: -0.5, mr: -1 }}
                  >
                    <ChevronLeftRoundedIcon />
                  </IconButton>
                </Tooltip>
              )}
            </Stack>

            <TripForm onSubmit={submit} submitting={plan.isPending} />

            {plan.isError && <Alert severity="error">{plan.error.message}</Alert>}

            {(plan.isPending || plan.data) && <Divider />}
            {plan.isPending && <ResultsSkeleton />}
            {plan.data && !plan.isPending && <TripResults plan={plan.data} />}
          </Stack>
        </Box>
      </Box>

      {floating && !panelOpen && (
        <Button
          onClick={() => setPanelOpen(true)}
          aria-controls="trip-panel"
          aria-expanded={false}
          startIcon={<MenuOpenRoundedIcon sx={{ transform: 'scaleX(-1)' }} />}
          sx={(t) => ({
            position: 'absolute',
            zIndex: 2,
            top: PANEL_GAP_PX,
            left: PANEL_GAP_PX,
            px: 2,
            color: 'text.primary',
            bgcolor: alpha(t.palette.background.paper, 0.85),
            backdropFilter: 'blur(10px)',
            WebkitBackdropFilter: 'blur(10px)',
            boxShadow: t.shadows[4],
            '&:hover': { bgcolor: 'background.paper' },
          })}
        >
          {plan.data ? `Trip · Route ${plan.data.recommended_label} recommended` : 'Plan a trip'}
        </Button>
      )}

      <Box component="main" sx={{ flex: 1, minHeight: 0, position: 'relative' }}>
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
              visible={heatmapOn}
              onToggle={setHeatmapOn}
              insetLeft={mapInsetLeft}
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
