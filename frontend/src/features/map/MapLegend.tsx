import Box from '@mui/material/Box'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { RISK_COLOR, RISK_LABEL, RISK_LEVELS } from '../../theme/risk'

export function MapLegend() {
  return (
    <Paper
      elevation={2}
      sx={{
        position: 'absolute',
        left: 12,
        top: 12,
        px: 1.5,
        py: 1,
        display: { xs: 'none', sm: 'block' },
      }}
    >
      <Typography variant="caption" sx={{ fontWeight: 600 }}>
        Checkpoint risk
      </Typography>
      <Stack spacing={0.25} sx={{ mt: 0.5 }}>
        {RISK_LEVELS.map((l) => (
          <Stack key={l} direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
            <Box
              sx={{
                width: 10,
                height: 10,
                borderRadius: '50%',
                bgcolor: RISK_COLOR[l],
                border: '1px solid #fff',
              }}
            />
            <Typography variant="caption">{RISK_LABEL[l]}</Typography>
          </Stack>
        ))}
      </Stack>
    </Paper>
  )
}
