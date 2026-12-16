import Alert from '@mui/material/Alert'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useMediaQuery, useTheme } from '@mui/material'
import { useEffect, useRef } from 'react'
import type { TripPlan } from '../../api/types'
import { useTripStore } from '../../store/tripStore'
import { CheckpointDetails } from './CheckpointDetails'
import { RouteCard } from './RouteCard'

export function TripResults({ plan }: { plan: TripPlan }) {
  const selectedRoute = useTripStore((s) => s.selectedRoute)
  const selectRoute = useTripStore((s) => s.selectRoute)
  const theme = useTheme()
  // On wide screens checkpoint details open as a map popup instead.
  const narrow = useMediaQuery(theme.breakpoints.down('md'))
  const byRank = [...plan.routes].sort((a, b) => a.rank - b.rank)
  const top = useRef<HTMLDivElement>(null)

  // On phones the results sit below the form, so bring them into view when they arrive.
  useEffect(() => {
    if (narrow) top.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [plan, narrow])

  return (
    <Stack spacing={1.5} ref={top} sx={{ scrollMarginTop: 8 }}>
      <Typography variant="overline" color="text.secondary" sx={{ lineHeight: 1.5 }}>
        Routes, ranked safest first
      </Typography>
      {plan.warnings.map((w) => (
        <Alert key={w} severity={w.includes('No Travel') ? 'error' : 'warning'}>
          {w}
        </Alert>
      ))}
      {narrow && <CheckpointDetails plan={plan} />}
      {byRank.map((route) => (
        <RouteCard
          key={route.label}
          route={route}
          selected={route.label === selectedRoute}
          onSelect={() => selectRoute(route.label)}
        />
      ))}
    </Stack>
  )
}
