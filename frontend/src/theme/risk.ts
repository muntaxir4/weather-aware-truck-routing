/** Risk levels as the API returns them, ordered from safest to worst. */
export const RISK_LEVELS = ['LOW', 'MODERATE', 'HIGH', 'SEVERE', 'NO_TRAVEL'] as const
export type RiskLevel = (typeof RISK_LEVELS)[number]

export const RISK_LABEL: Record<RiskLevel, string> = {
  LOW: 'Low',
  MODERATE: 'Moderate',
  HIGH: 'High',
  SEVERE: 'Severe',
  NO_TRAVEL: 'No Travel',
}

/** One color per level, used everywhere: map, chips, bars and the heatmap ramp. */
export const RISK_COLOR: Record<RiskLevel, string> = {
  LOW: '#2e9d5b',
  MODERATE: '#e2b007',
  HIGH: '#ec7a1c',
  SEVERE: '#d33a2c',
  NO_TRAVEL: '#7b1fa2',
}
