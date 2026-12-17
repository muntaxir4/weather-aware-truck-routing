import { describe, expect, it } from 'vitest'
import type { Checkpoint, Route } from '../../api/types'
import type { RiskLevel } from '../../theme/risk'
import { worstHazard } from './hazard'

function checkpoint(mile: number, level: RiskLevel, drivers: string[] = []): Checkpoint {
  return {
    index: mile,
    mile,
    lat: 0,
    lon: 0,
    eta: '2026-12-18T10:00:00Z',
    covered_mi: 25,
    weather: { wind_mph: 0, gust_mph: 0, rain_in_hr: 0, snow_in_hr: 0 },
    level,
    wind_level: 'LOW',
    rain_level: 'LOW',
    snow_level: 'LOW',
    drivers,
    forecast_available: true,
  }
}

const route = (checkpoints: Checkpoint[]) => ({ checkpoints }) as Route

describe('worstHazard', () => {
  it('is null when every checkpoint is Low', () => {
    expect(worstHazard(route([checkpoint(0, 'LOW'), checkpoint(25, 'LOW')]))).toBeNull()
  })

  it('picks the worst level, and the earliest checkpoint on a tie', () => {
    const hazard = worstHazard(
      route([
        checkpoint(0, 'MODERATE', ['Wind 27 mph (Moderate)']),
        checkpoint(25, 'HIGH', ['Snow 1.1 in/hr (High)', 'Wind 30 mph (Moderate)']),
        checkpoint(50, 'HIGH', ['Rain 0.30 in/hr (High)']),
      ]),
    )
    expect(hazard?.checkpoint.mile).toBe(25)
    expect(hazard?.driver).toBe('Snow 1.1 in/hr (High)')
  })
})
