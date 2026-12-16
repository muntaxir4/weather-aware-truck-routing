import { useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { CorridorForecast } from '../../api/types'
import { useTripStore } from '../../store/tripStore'
import {
  corridorColor,
  corridorOpacity,
  corridorRadius,
  corridorSortKey,
  heatmapGeoJson,
  meanLatitude,
} from './heatmap'

interface Props {
  forecast: CorridorForecast
  visible: boolean
  beforeId?: string
}

/** Corridor risk field. The GeoJSON (all 49 hours) is uploaded once; moving the slider
 * only swaps which hour's property the paint expressions read. */
export function HeatmapLayer({ forecast, visible, beforeId }: Props) {
  const hour = useTripStore((s) => s.forecastHour)
  const data = useMemo(() => heatmapGeoJson(forecast), [forecast])
  const radius = useMemo(
    () => corridorRadius(forecast.spacing_deg, meanLatitude(forecast)),
    [forecast],
  )

  return (
    <Source id="corridor-heatmap" type="geojson" data={data}>
      <Layer
        id="corridor-heatmap"
        type="circle"
        beforeId={beforeId}
        layout={{
          visibility: visible ? 'visible' : 'none',
          'circle-sort-key': corridorSortKey(hour),
        }}
        paint={{
          'circle-color': corridorColor(hour),
          'circle-opacity': corridorOpacity(hour),
          'circle-radius': radius,
          'circle-blur': 0.85,
          'circle-pitch-alignment': 'map',
        }}
      />
    </Source>
  )
}
