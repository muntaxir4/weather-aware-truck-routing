import { describe, expect, it } from 'vitest'
import type { Checkpoint, Route } from '../../api/types'
import { pointAlong } from './geojson'
import { tripHours, truckAt } from './truck'

const T0 = Date.parse('2026-12-18T08:00:00Z')
const at = (hours: number) => new Date(T0 + hours * 3_600_000).toISOString()

function cp(mile: number, hours: number): Checkpoint {
  return { mile, eta: at(hours) } as Checkpoint
}

// 100 mi due east along the equator: the first 50 mi take 2 h (slow), the last 50 take 1 h.
const route = {
  distance_mi: 100,
  arrival_at: at(3),
  coordinates: [
    [0, 0],
    [1, 0],
  ],
  checkpoints: [cp(0, 0), cp(50, 2), cp(100, 3)],
} as Route

describe('truckAt', () => {
  it('follows the checkpoint ETAs, not one average speed', () => {
    expect(truckAt(route, 1)?.mile).toBeCloseTo(25)
    expect(truckAt(route, 2.5)?.mile).toBeCloseTo(75)
    expect(truckAt(route, 2.5)?.position[0]).toBeCloseTo(0.75)
  })

  it('starts at the origin and parks at the destination after arrival', () => {
    expect(truckAt(route, 0)).toEqual({ position: [0, 0], mile: 0, arrived: false })
    const parked = truckAt(route, 10)
    expect(parked?.arrived).toBe(true)
    expect(parked?.mile).toBe(100)
    expect(parked?.position).toEqual([1, 0])
  })

  it('reports the trip length in hours', () => {
    expect(tripHours(route)).toBeCloseTo(3)
  })
})

describe('pointAlong', () => {
  it('clamps the fraction to the line', () => {
    const line: [number, number][] = [
      [0, 0],
      [2, 0],
    ]
    expect(pointAlong(line, -1)).toEqual([0, 0])
    expect(pointAlong(line, 2)).toEqual([2, 0])
    expect(pointAlong(line, 0.25)?.[0]).toBeCloseTo(0.5)
  })
})
