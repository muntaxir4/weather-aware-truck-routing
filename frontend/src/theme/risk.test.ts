import { describe, expect, it } from 'vitest'
import { RISK_COLOR, RISK_LABEL, RISK_LEVELS } from './risk'

describe('risk palette', () => {
  it('defines a label and color for every level', () => {
    for (const level of RISK_LEVELS) {
      expect(RISK_LABEL[level]).toBeTruthy()
      expect(RISK_COLOR[level]).toMatch(/^#[0-9a-f]{6}$/i)
    }
  })
})
