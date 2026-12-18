import 'maplibre-gl/dist/maplibre-gl.css'
import './maplibreSetup'
import Box from '@mui/material/Box'
import { useMediaQuery, useTheme } from '@mui/material'
import { useCallback, useEffect, useRef, useState } from 'react'
import Map, {
  Marker,
  NavigationControl,
  Popup,
  type MapLayerMouseEvent,
  type MapRef,
} from 'react-map-gl/maplibre'
import type { Place, TripPlan } from '../../api/types'
import { useTripStore } from '../../store/tripStore'
import { routeColor } from '../../theme/risk'
import { CheckpointSummary } from '../routes/CheckpointDetails'
import { midpointByDistance, planBounds } from './geojson'
import { CHECKPOINT_LAYER, CheckpointsLayer } from './layers/CheckpointsLayer'
import { ROUTE_LINE_LAYER, RoutesLayer } from './layers/RoutesLayer'
import { TruckMarker } from './TruckMarker'

const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty'
const US_VIEW = { longitude: -96, latitude: 38.5, zoom: 3.6 }
const INTERACTIVE = [CHECKPOINT_LAYER, ROUTE_LINE_LAYER]

interface Props {
  plan: TripPlan | undefined
  endpoints: { origin: Place; destination: Place } | undefined
  /** Width (px) of the panel floating over the map's left edge, so routes are framed beside it. */
  insetLeft?: number
  /** Rendered beneath the route layers (e.g. the forecast heatmap). */
  underlay?: React.ReactNode
  /** Rendered as overlays inside the map (e.g. the forecast slider). */
  children?: React.ReactNode
}

export function MapView({ plan, endpoints, insetLeft = 0, underlay, children }: Props) {
  const mapRef = useRef<MapRef>(null)
  const [cursor, setCursor] = useState('')
  const theme = useTheme()
  const wide = useMediaQuery(theme.breakpoints.up('md'))
  // Phones pinch-zoom; the buttons would only cover route ends on the short phone map.
  const phone = useMediaQuery(theme.breakpoints.down('sm'))

  const selectedRoute = useTripStore((s) => s.selectedRoute)
  const selectedCheckpoint = useTripStore((s) => s.selectedCheckpoint)
  const selectRoute = useTripStore((s) => s.selectRoute)
  const selectCheckpoint = useTripStore((s) => s.selectCheckpoint)

  useEffect(() => {
    if (!plan || !mapRef.current) return
    mapRef.current.fitBounds(planBounds(plan), {
      // Leave room for the forecast card at the bottom and the floating panel on the left.
      padding: wide
        ? { top: 60, bottom: 180, left: 60 + insetLeft, right: 60 }
        : { top: 30, bottom: 150, left: 30, right: 30 },
      duration: 800,
    })
  }, [plan, wide, insetLeft])

  const onClick = useCallback(
    (e: MapLayerMouseEvent) => {
      const feature = e.features?.[0]
      if (!feature) {
        selectCheckpoint(null)
        return
      }
      const props = feature.properties as { route?: string; index?: number; label?: string }
      if (
        feature.layer.id === CHECKPOINT_LAYER &&
        props.route !== undefined &&
        props.index !== undefined
      ) {
        selectCheckpoint({ routeLabel: props.route, index: props.index })
      } else if (props.label) {
        selectRoute(props.label)
      }
    },
    [selectCheckpoint, selectRoute],
  )

  const popupCheckpoint =
    plan && selectedCheckpoint
      ? plan.routes.find((r) => r.label === selectedCheckpoint.routeLabel)?.checkpoints[
          selectedCheckpoint.index
        ]
      : undefined

  return (
    <Map
      ref={mapRef}
      initialViewState={US_VIEW}
      mapStyle={MAP_STYLE}
      style={{ width: '100%', height: '100%' }}
      interactiveLayerIds={plan ? INTERACTIVE : undefined}
      onClick={onClick}
      onMouseEnter={() => setCursor('pointer')}
      onMouseLeave={() => setCursor('')}
      cursor={cursor}
      attributionControl={{ compact: true }}
    >
      {!phone && <NavigationControl position="top-right" showCompass={false} />}
      {plan && (
        <>
          {underlay}
          <RoutesLayer plan={plan} selected={selectedRoute} />
          <CheckpointsLayer plan={plan} selected={selectedRoute} />
          {plan.routes.map((r) => {
            const mid = midpointByDistance(r.coordinates)
            if (!mid) return null
            return (
              <Marker
                key={r.label}
                longitude={mid[0]}
                latitude={mid[1]}
                onClick={() => selectRoute(r.label)}
              >
                <RouteBadge label={r.label} recommended={r.recommended} />
              </Marker>
            )
          })}
          <TruckMarker plan={plan} />
        </>
      )}
      {children}
      {endpoints && (
        <>
          <Marker longitude={endpoints.origin.lon} latitude={endpoints.origin.lat}>
            <EndpointDot title={endpoints.origin.label} fill="#111827" />
          </Marker>
          <Marker longitude={endpoints.destination.lon} latitude={endpoints.destination.lat}>
            <EndpointDot title={endpoints.destination.label} fill="#dc2626" />
          </Marker>
        </>
      )}
      {popupCheckpoint && selectedCheckpoint && (
        <Popup
          longitude={popupCheckpoint.lon}
          latitude={popupCheckpoint.lat}
          onClose={() => selectCheckpoint(null)}
          closeOnClick={false}
          maxWidth="320px"
          offset={12}
          // Above the truck marker (1) and the forecast slider (2).
          style={{ zIndex: 3 }}
        >
          <Box sx={{ minWidth: 260, pr: 1 }}>
            <CheckpointSummary
              routeLabel={selectedCheckpoint.routeLabel}
              checkpoint={popupCheckpoint}
            />
          </Box>
        </Popup>
      )}
    </Map>
  )
}

function RouteBadge({ label, recommended }: { label: string; recommended: boolean }) {
  return (
    <Box
      sx={{
        px: 0.75,
        py: 0.25,
        borderRadius: 1,
        bgcolor: routeColor(label),
        color: '#fff',
        fontSize: 12,
        fontWeight: 700,
        boxShadow: 2,
        border: '2px solid #fff',
        cursor: 'pointer',
        whiteSpace: 'nowrap',
      }}
    >
      {label}
      {recommended ? ' ★' : ''}
    </Box>
  )
}

function EndpointDot({ title, fill }: { title: string; fill: string }) {
  return (
    <Box
      title={title}
      sx={{
        width: 16,
        height: 16,
        borderRadius: '50%',
        bgcolor: fill,
        border: '3px solid #fff',
        boxShadow: 2,
      }}
    />
  )
}
