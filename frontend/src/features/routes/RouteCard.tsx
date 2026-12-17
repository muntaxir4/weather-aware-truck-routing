import StarRoundedIcon from '@mui/icons-material/StarRounded'
import WarningAmberRoundedIcon from '@mui/icons-material/WarningAmberRounded'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import type { Route } from '../../api/types'
import { formatDuration, formatEta, formatMiles } from '../../lib/format'
import { RISK_COLOR, routeColor } from '../../theme/risk'
import { worstHazard } from './hazard'
import { RiskBreakdownBar } from './RiskBreakdownBar'
import { RiskChip } from './RiskChip'

interface Props {
  route: Route
  selected: boolean
  onSelect: () => void
}

export function RouteCard({ route, selected, onSelect }: Props) {
  const color = routeColor(route.label)
  const hazard = worstHazard(route)
  return (
    <Card
      variant="outlined"
      sx={{
        borderColor: selected ? color : 'divider',
        borderWidth: selected ? 2 : 1,
        transition: 'border-color 150ms',
      }}
    >
      <CardActionArea onClick={onSelect} aria-pressed={selected} sx={{ p: selected ? 1.875 : 2 }}>
        <Stack spacing={1.5}>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            <Box
              sx={{
                width: 28,
                height: 28,
                borderRadius: 1,
                bgcolor: color,
                color: '#fff',
                display: 'grid',
                placeItems: 'center',
                fontWeight: 700,
                flexShrink: 0,
              }}
            >
              {route.label}
            </Box>
            <Box sx={{ flex: 1, minWidth: 0 }}>
              <Typography variant="subtitle2" noWrap>
                {formatDuration(route.duration_s)} · {formatMiles(route.distance_mi)}
              </Typography>
              <Typography variant="caption" color="text.secondary" noWrap component="p">
                Arrives {formatEta(route.arrival_at)}
              </Typography>
            </Box>
            {route.recommended ? (
              <Chip
                icon={<StarRoundedIcon />}
                label="Recommended"
                color="success"
                size="small"
                sx={{ fontWeight: 600 }}
              />
            ) : (
              <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                Rank #{route.rank}
              </Typography>
            )}
          </Stack>

          <RiskBreakdownBar milesByLevel={route.summary.miles_by_level} />

          <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            <Typography variant="caption" color="text.secondary">
              Worst
            </Typography>
            <RiskChip level={route.summary.max_level} />
            <Typography variant="caption" color="text.secondary" sx={{ pl: 0.5 }}>
              Avg risk <strong>{route.summary.avg_risk.toFixed(2)}</strong> / 4
            </Typography>
          </Stack>

          {hazard && (
            <Stack direction="row" spacing={0.75} sx={{ alignItems: 'flex-start' }}>
              <WarningAmberRoundedIcon
                fontSize="small"
                sx={{ color: RISK_COLOR[hazard.checkpoint.level], mt: 0.125 }}
              />
              <Typography variant="body2">
                {hazard.driver} at mile {Math.round(hazard.checkpoint.mile)},{' '}
                {formatEta(hazard.checkpoint.eta)}
              </Typography>
            </Stack>
          )}

          <Box component="ul" sx={{ m: 0, pl: 2.25, color: 'text.secondary' }}>
            {route.reasons.map((reason) => (
              <Typography key={reason} component="li" variant="body2">
                {reason}
              </Typography>
            ))}
          </Box>
        </Stack>
      </CardActionArea>
    </Card>
  )
}
