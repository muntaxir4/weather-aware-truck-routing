import { describe, expect, it } from 'vitest'
import type { CorridorForecast } from '../../api/types'
import { elevatedCount, heatmapGeoJson } from './heatmap'

const forecast: CorridorForecast = {
  start_at: '2026-12-20T14:00:00Z',
  hours: 2,
  spacing_deg: 0.3,
  points: [
    [-90, 40],
    [-91, 40],
  ],
  levels: [
    [0, 1, 4],
    [0, 0, 2],
  ],
}

describe('heatmapGeoJson', () => {
  it('stores every hour as its own property', () => {
    const fc = heatmapGeoJson(forecast)
    expect(fc.features).toHaveLength(2)
    expect(fc.features[0]!.properties).toEqual({ r0: 0, r1: 1, r2: 4 })
    expect(fc.features[1]!.geometry.coordinates).toEqual([-91, 40])
  })
})

describe('elevatedCount', () => {
  it('counts points at Moderate or worse', () => {
    expect([0, 1, 2].map((h) => elevatedCount(forecast, h))).toEqual([0, 1, 2])
  })
})
