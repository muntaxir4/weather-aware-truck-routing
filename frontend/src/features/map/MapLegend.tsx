import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { RISK_COLOR, RISK_LABEL, RISK_LEVELS } from '../../theme/risk'

/**
 * One-line risk legend, shown inside the forecast card so no corner of the map is covered
 * (a corner box can hide a route's origin or destination).
 */
export function MapLegend() {
  return (
    <Stack
      direction="row"
      sx={{
        // Hidden on phones, where map height is scarce; the route cards' level chips carry
        // the same colors and labels.
        display: { xs: 'none', sm: 'flex' },
        alignItems: 'center',
        flexWrap: 'wrap',
        columnGap: 1.5,
        rowGap: 0.25,
      }}
    >
      {RISK_LEVELS.map((l) => (
        <Stack key={l} direction="row" spacing={0.5} sx={{ alignItems: 'center' }}>
          <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: RISK_COLOR[l] }} />
          <Typography variant="caption">{RISK_LABEL[l]}</Typography>
        </Stack>
      ))}
      {/* Dots and shading answer different questions; without this they look contradictory
          once the slider passes the time the truck drove through. */}
      <Typography
        variant="caption"
        color="text.secondary"
        sx={{ ml: 'auto', display: { xs: 'none', sm: 'block' } }}
      >
        Dots: when your truck passes · Shading: at the slider's time
      </Typography>
    </Stack>
  )
}
