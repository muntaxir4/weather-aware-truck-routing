import type { ExpressionSpecification } from 'maplibre-gl'
import { useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { TripPlan } from '../../../api/types'
import { checkpointsGeoJson } from '../geojson'

export const CHECKPOINT_LAYER = 'checkpoints'

/** Drawn by the GPU as one circle layer, so hundreds of checkpoints stay smooth. */
export function CheckpointsLayer({ plan, selected }: { plan: TripPlan; selected: string | null }) {
  const data = useMemo(() => checkpointsGeoJson(plan), [plan])
  const onSelected: ExpressionSpecification = ['==', ['get', 'route'], selected ?? '']

  return (
    <Source id="checkpoints" type="geojson" data={data}>
      <Layer
        id={CHECKPOINT_LAYER}
        type="circle"
        layout={{ 'circle-sort-key': ['case', onSelected, 1, 0] }}
        paint={{
          'circle-color': ['get', 'color'],
          'circle-radius': [
            'interpolate',
            ['linear'],
            ['zoom'],
            4,
            ['case', onSelected, 4.5, 2.5],
            10,
            ['case', onSelected, 8, 5],
          ],
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': ['case', onSelected, 1.5, 1],
          'circle-opacity': ['case', onSelected, 1, 0.75],
        }}
      />
    </Source>
  )
}
