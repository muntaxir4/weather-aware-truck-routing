import Chip from '@mui/material/Chip'
import { RISK_COLOR, RISK_LABEL, type RiskLevel } from '../../theme/risk'

export function RiskChip({
  level,
  size = 'small',
}: {
  level: RiskLevel
  size?: 'small' | 'medium'
}) {
  return (
    <Chip
      size={size}
      label={RISK_LABEL[level]}
      sx={{
        bgcolor: RISK_COLOR[level],
        color: level === 'MODERATE' ? 'rgba(0,0,0,0.87)' : '#fff',
        fontWeight: 600,
        height: 22,
      }}
    />
  )
}
