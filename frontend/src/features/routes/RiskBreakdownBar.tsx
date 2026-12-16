import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { RISK_COLOR, RISK_LABEL, RISK_LEVELS, type RiskLevel } from '../../theme/risk'

interface Props {
  milesByLevel: Record<RiskLevel, number>
}

/** Stacked bar of miles per risk level, plus a compact legend of the non-zero levels. */
export function RiskBreakdownBar({ milesByLevel }: Props) {
  const total = RISK_LEVELS.reduce((sum, l) => sum + milesByLevel[l], 0) || 1
  const present = RISK_LEVELS.filter((l) => milesByLevel[l] > 0)

  return (
    <Stack spacing={0.75}>
      <Box
        role="img"
        aria-label={present
          .map((l) => `${RISK_LABEL[l]} ${Math.round(milesByLevel[l])} miles`)
          .join(', ')}
        sx={{
          display: 'flex',
          height: 8,
          borderRadius: 4,
          overflow: 'hidden',
          bgcolor: 'action.hover',
        }}
      >
        {present.map((l) => (
          <Tooltip key={l} title={`${RISK_LABEL[l]}: ${Math.round(milesByLevel[l])} mi`}>
            <Box sx={{ width: `${(milesByLevel[l] / total) * 100}%`, bgcolor: RISK_COLOR[l] }} />
          </Tooltip>
        ))}
      </Box>
      <Stack direction="row" sx={{ flexWrap: 'wrap', columnGap: 1.5, rowGap: 0.25 }}>
        {present.map((l) => (
          <Stack key={l} direction="row" spacing={0.5} sx={{ alignItems: 'center' }}>
            <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: RISK_COLOR[l] }} />
            <Typography variant="caption" color="text.secondary">
              {RISK_LABEL[l]} {Math.round(milesByLevel[l]).toLocaleString()} mi
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Stack>
  )
}
