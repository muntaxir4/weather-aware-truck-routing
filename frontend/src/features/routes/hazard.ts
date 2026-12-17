import type { Checkpoint, Route } from '../../api/types'
import { RISK_LEVELS } from '../../theme/risk'

export interface WorstHazard {
  checkpoint: Checkpoint
  /** The reason that set the checkpoint's level, e.g. "Snow 1.1 in/hr (High)". */
  driver: string
}

/** The first checkpoint at the route's worst level, or null when the whole route is Low. */
export function worstHazard(route: Route): WorstHazard | null {
  let worst: Checkpoint | undefined
  for (const c of route.checkpoints) {
    if (!worst || RISK_LEVELS.indexOf(c.level) > RISK_LEVELS.indexOf(worst.level)) worst = c
  }
  if (!worst || worst.level === 'LOW') return null
  // Drivers come worst-first from the backend.
  const driver = worst.drivers[0]
  return driver ? { checkpoint: worst, driver } : null
}
