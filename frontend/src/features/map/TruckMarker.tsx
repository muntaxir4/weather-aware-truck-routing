import LocalShippingRoundedIcon from '@mui/icons-material/LocalShippingRounded'
import Box from '@mui/material/Box'
import { Marker } from 'react-map-gl/maplibre'
import type { TripPlan } from '../../api/types'
import { useTripStore } from '../../store/tripStore'
import { routeColor } from '../../theme/risk'
import { truckAt } from './truck'

/**
 * Where the truck on the selected route is at the slider's hour. This is the one place where
 * the checkpoint dots (truck's ETA) and the heatmap (slider time) show the same moment.
 * Subscribes to the hour itself so slider moves re-render only this marker, not the map.
 */
export function TruckMarker({ plan }: { plan: TripPlan }) {
  const hour = useTripStore((s) => s.forecastHour)
  const selected = useTripStore((s) => s.selectedRoute)
  const route = plan.routes.find((r) => r.label === selected)
  const truck = route && truckAt(route, hour)
  if (!route || !truck) return null

  const color = routeColor(route.label)
  return (
    <Marker longitude={truck.position[0]} latitude={truck.position[1]} style={{ zIndex: 1 }}>
      <Box
        role="img"
        aria-label={
          truck.arrived
            ? `Route ${route.label} truck has arrived`
            : `Route ${route.label} truck at mile ${Math.round(truck.mile)}`
        }
        sx={{
          width: 30,
          height: 30,
          borderRadius: '50%',
          display: 'grid',
          placeItems: 'center',
          bgcolor: 'background.paper',
          color,
          border: 3,
          borderColor: color,
          boxShadow: 3,
          pointerEvents: 'none',
        }}
      >
        <LocalShippingRoundedIcon sx={{ fontSize: 16 }} />
      </Box>
    </Marker>
  )
}
