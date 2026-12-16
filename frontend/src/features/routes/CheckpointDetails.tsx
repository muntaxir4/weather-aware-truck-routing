import CloseIcon from '@mui/icons-material/Close'
import Box from '@mui/material/Box'
import IconButton from '@mui/material/IconButton'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import type { Checkpoint, TripPlan } from '../../api/types'
import { formatDateTime } from '../../lib/format'
import { RISK_LABEL, routeColor } from '../../theme/risk'
import { useTripStore } from '../../store/tripStore'
import { RiskChip } from './RiskChip'

/** Details of the checkpoint picked on the map. */
export function CheckpointDetails({ plan }: { plan: TripPlan }) {
  const selected = useTripStore((s) => s.selectedCheckpoint)
  const clear = useTripStore((s) => s.selectCheckpoint)
  const checkpoint = selected
    ? plan.routes.find((r) => r.label === selected.routeLabel)?.checkpoints[selected.index]
    : undefined
  if (!selected || !checkpoint) return null

  return (
    <Paper
      variant="outlined"
      sx={{ p: 2, borderLeft: 4, borderLeftColor: routeColor(selected.routeLabel) }}
    >
      <CheckpointSummary
        routeLabel={selected.routeLabel}
        checkpoint={checkpoint}
        onClose={() => clear(null)}
      />
    </Paper>
  )
}

interface SummaryProps {
  routeLabel: string
  checkpoint: Checkpoint
  onClose?: () => void
}

export function CheckpointSummary({ routeLabel, checkpoint: c, onClose }: SummaryProps) {
  const rows: [string, string, Checkpoint['level']][] = [
    [
      'Wind',
      `${c.weather.wind_mph.toFixed(0)} mph (gusts ${c.weather.gust_mph.toFixed(0)})`,
      c.wind_level,
    ],
    ['Rain', `${c.weather.rain_in_hr.toFixed(2)} in/hr`, c.rain_level],
    ['Snow', `${c.weather.snow_in_hr.toFixed(1)} in/hr`, c.snow_level],
  ]
  return (
    <Stack spacing={1.25}>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'flex-start' }}>
        <Box sx={{ flex: 1 }}>
          <Typography variant="subtitle2">
            Route {routeLabel} · mile {Math.round(c.mile).toLocaleString()}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            ETA {formatDateTime(c.eta)}
          </Typography>
        </Box>
        <RiskChip level={c.level} />
        {onClose && (
          <IconButton
            size="small"
            onClick={onClose}
            aria-label="Close checkpoint details"
            sx={{ mt: -0.5, mr: -0.5 }}
          >
            <CloseIcon fontSize="small" />
          </IconButton>
        )}
      </Stack>
      <Box
        component="dl"
        sx={{
          m: 0,
          display: 'grid',
          gridTemplateColumns: 'auto 1fr auto',
          columnGap: 1.5,
          rowGap: 0.5,
          alignItems: 'center',
        }}
      >
        {rows.map(([name, value, level]) => (
          <Box key={name} sx={{ display: 'contents' }}>
            <Typography component="dt" variant="body2" color="text.secondary">
              {name}
            </Typography>
            <Typography component="dd" variant="body2" sx={{ m: 0 }}>
              {value}
            </Typography>
            <Typography
              component="dd"
              variant="caption"
              color="text.secondary"
              sx={{ m: 0, textAlign: 'right' }}
            >
              {RISK_LABEL[level]}
            </Typography>
          </Box>
        ))}
      </Box>
      {c.drivers.length > 0 ? (
        <Box component="ul" sx={{ m: 0, pl: 2.25 }}>
          {c.drivers.map((d) => (
            <Typography key={d} component="li" variant="body2">
              {d}
            </Typography>
          ))}
        </Box>
      ) : (
        <Typography variant="body2" color="text.secondary">
          No weather concerns at this time.
        </Typography>
      )}
      {!c.forecast_available && (
        <Typography variant="caption" color="warning.main">
          Beyond the forecast range: using the last forecast hour.
        </Typography>
      )}
    </Stack>
  )
}
