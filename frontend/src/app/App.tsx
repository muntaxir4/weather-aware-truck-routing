import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import { MapView } from '../features/map/MapView'

const PANEL_WIDTH = 420

export function App() {
  return (
    <Box
      sx={{
        height: '100dvh',
        display: 'flex',
        flexDirection: { xs: 'column', md: 'row' },
        bgcolor: 'background.default',
      }}
    >
      <Box
        component="aside"
        sx={{
          width: { xs: '100%', md: PANEL_WIDTH },
          flexShrink: 0,
          maxHeight: { xs: '55dvh', md: 'none' },
          overflowY: 'auto',
          borderRight: { md: 1 },
          borderBottom: { xs: 1, md: 0 },
          borderColor: 'divider',
          bgcolor: 'background.paper',
          p: 3,
        }}
      >
        <Typography variant="h1">Weather-Aware Truck Routing</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
          Compare three routes by forecast weather risk, load and travel time.
        </Typography>
      </Box>
      <Box component="main" sx={{ flex: 1, minHeight: 0, position: 'relative' }}>
        <MapView />
      </Box>
    </Box>
  )
}
