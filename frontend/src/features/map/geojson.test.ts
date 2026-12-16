import { describe, expect, it } from 'vitest'
import { midpointByDistance } from './geojson'

describe('midpointByDistance', () => {
  it('uses distance, not vertex count', () => {
    // Many vertices bunched at the start; the true midpoint is at lon 5.
    const coords: [number, number][] = [
      [0, 0],
      [0.1, 0],
      [0.2, 0],
      [0.3, 0],
      [10, 0],
    ]
    const mid = midpointByDistance(coords)!
    expect(mid[0]).toBeCloseTo(5)
    expect(mid[1]).toBeCloseTo(0)
  })

  it('handles empty and single-point lines', () => {
    expect(midpointByDistance([])).toBeUndefined()
    expect(midpointByDistance([[1, 2]])).toEqual([1, 2])
  })
})
