import type { ExpressionSpecification } from 'maplibre-gl'
import { useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { TripPlan } from '../../../api/types'
import { routesGeoJson } from '../geojson'

export const ROUTE_LINE_LAYER = 'route-lines'
/** First route layer; anything that must sit under the routes is inserted before it. */
export const ROUTE_BOTTOM_LAYER = 'route-casing'

export function RoutesLayer({ plan, selected }: { plan: TripPlan; selected: string | null }) {
  const data = useMemo(() => routesGeoJson(plan), [plan])
  const isSelected: ExpressionSpecification = ['==', ['get', 'label'], selected ?? '']

  return (
    <Source id="routes" type="geojson" data={data}>
      <Layer
        id={ROUTE_BOTTOM_LAYER}
        type="line"
        layout={{
          'line-join': 'round',
          'line-cap': 'round',
          'line-sort-key': ['case', isSelected, 1, 0],
        }}
        paint={{
          'line-color': '#ffffff',
          'line-width': ['case', isSelected, 10, 6],
          'line-opacity': 0.9,
        }}
      />
      <Layer
        id={ROUTE_LINE_LAYER}
        type="line"
        layout={{
          'line-join': 'round',
          'line-cap': 'round',
          'line-sort-key': ['case', isSelected, 1, 0],
        }}
        paint={{
          'line-color': ['get', 'color'],
          'line-width': ['case', isSelected, 6, 3.5],
          'line-opacity': ['case', isSelected, 1, 0.6],
        }}
      />
    </Source>
  )
}
