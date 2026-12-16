import { describe, expect, it } from 'vitest'
import { formatDuration, formatMiles } from './format'

describe('formatDuration', () => {
  it.each([
    [59 * 60, '59 min'],
    [3600, '1 h'],
    [3600 + 5 * 60, '1 h 5 min'],
    [14 * 3600 + 29 * 60 + 40, '14 h 30 min'],
  ])('%d s → %s', (seconds, expected) => {
    expect(formatDuration(seconds)).toBe(expected)
  })
})

describe('formatMiles', () => {
  it('rounds and groups thousands', () => {
    expect(formatMiles(1002.6)).toBe('1,003 mi')
  })
})
