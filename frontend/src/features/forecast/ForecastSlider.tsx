import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import FormControlLabel from '@mui/material/FormControlLabel'
import Paper from '@mui/material/Paper'
import Slider from '@mui/material/Slider'
import Stack from '@mui/material/Stack'
import Switch from '@mui/material/Switch'
import Typography from '@mui/material/Typography'
import { addHours } from 'date-fns'
import type { CorridorForecast, Route } from '../../api/types'
import { formatEta } from '../../lib/format'
import { useTripStore } from '../../store/tripStore'
import { MapLegend } from '../map/MapLegend'
import { tripHours, truckAt } from '../map/truck'
import { routeColor } from '../../theme/risk'
import { elevatedCount } from './heatmap'

interface Props {
  forecast: CorridorForecast | undefined
  loading: boolean
  error: Error | null
  onRetry: () => void
  visible: boolean
  onToggle: (visible: boolean) => void
  /** The selected route: its time on the road is marked on the track. */
  route?: Route
  /** Width (px) covered by the floating panel; the slider centres in the space beside it. */
  insetLeft?: number
}

const MARKS = [0, 12, 24, 36, 48].map((h) => ({ value: h, label: `+${h}h` }))

export function ForecastSlider({
  forecast,
  loading,
  error,
  onRetry,
  visible,
  onToggle,
  route,
  insetLeft = 0,
}: Props) {
  const hour = useTripStore((s) => s.forecastHour)
  const setHour = useTripStore((s) => s.setForecastHour)

  // Without the corridor (still loading, or failed) the slider still moves the truck.
  const startAt = forecast?.start_at ?? route?.checkpoints[0]?.eta
  const time = startAt ? addHours(new Date(startAt), hour) : undefined
  const elevated = forecast ? elevatedCount(forecast, hour) : 0
  const maxHour = forecast?.hours ?? 48
  // Share of the track the selected route's truck is on the road (all of it past +48 h).
  const onRoadPct = route ? Math.min(tripHours(route) / maxHour, 1) * 100 : 0
  const truck = route && truckAt(route, hour)

  const status = [
    route &&
      truck &&
      (truck.arrived
        ? `Route ${route.label} arrived ${formatEta(route.arrival_at)}`
        : `Route ${route.label} truck at mile ${Math.round(truck.mile)}`),
    forecast &&
      (elevated === 0
        ? 'no elevated risk in the corridor'
        : `${elevated} of ${forecast.points.length} grid points at Moderate or worse`),
  ]
    .filter(Boolean)
    .join(' · ')

  return (
    <Paper
      elevation={3}
      sx={{
        position: 'absolute',
        // Map markers use z-index 1; the slider must stay above the truck marker.
        zIndex: 2,
        left: { xs: 8, sm: 12, md: insetLeft + 12 },
        right: { xs: 8, sm: 56 },
        bottom: { xs: 28, sm: 32 },
        maxWidth: 720,
        transition: (t) => t.transitions.create('left'),
        mx: { sm: 'auto' },
        px: { xs: 2, sm: 2.5 },
        pt: 1.25,
        pb: 1,
      }}
    >
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', minHeight: 32 }}>
        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography variant="subtitle2" noWrap>
            <Box component="span" sx={{ display: { xs: 'none', sm: 'inline' } }}>
              Weather risk along the corridor
            </Box>
            <Box component="span" sx={{ display: { xs: 'inline', sm: 'none' } }}>
              Corridor risk
            </Box>
            {time && (
              <Box component="span" sx={{ color: 'text.secondary', fontWeight: 400 }}>
                {' '}
                · {formatEta(time)} (+{hour}h)
              </Box>
            )}
          </Typography>
          <Typography variant="caption" color={error ? 'error' : 'text.secondary'} component="p">
            {error && !loading ? (
              <>
                Forecast unavailable: {error.message}{' '}
                <Button
                  size="small"
                  onClick={onRetry}
                  sx={{ minWidth: 0, p: 0, verticalAlign: 'baseline' }}
                >
                  Retry
                </Button>
              </>
            ) : loading ? (
              'Loading 48-hour forecast…'
            ) : (
              status.charAt(0).toUpperCase() + status.slice(1)
            )}
          </Typography>
        </Box>
        {loading && <CircularProgress size={18} />}
        <FormControlLabel
          control={
            <Switch size="small" checked={visible} onChange={(e) => onToggle(e.target.checked)} />
          }
          label={<Typography variant="caption">Heatmap</Typography>}
          sx={{ mr: 0, ml: 0.5 }}
        />
      </Stack>
      <Box sx={{ px: 1 }}>
        <Slider
          aria-label="Hours after departure"
          value={hour}
          min={0}
          max={maxHour}
          step={1}
          marks={MARKS}
          track={false}
          sx={(t) => ({
            '& .MuiSlider-rail': {
              opacity: 1,
              height: 4,
              background: route
                ? `linear-gradient(to right, ${routeColor(route.label)} ${onRoadPct}%, ${t.palette.grey[300]} ${onRoadPct}%)`
                : t.palette.grey[300],
            },
          })}
          disabled={!time}
          getAriaValueText={(h) =>
            startAt ? `${formatEta(addHours(new Date(startAt), h))}, +${h} hours` : `+${h} hours`
          }
          onChange={(_, v) => setHour(v as number)}
          size="small"
        />
      </Box>
      <MapLegend />
    </Paper>
  )
}
