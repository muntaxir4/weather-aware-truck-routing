import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Divider from '@mui/material/Divider'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import type { TripPlan, TripPlanRequest } from '../api/types'
import { TripResults } from '../features/routes/TripResults'
import { TripForm } from '../features/trip-form/TripForm'

interface Props {
  data: TripPlan | undefined
  pending: boolean
  error: Error | null
  onSubmit: (body: TripPlanRequest) => void
  /** Rendered beside the title, e.g. the desktop panel's hide button. */
  headerAction?: React.ReactNode
}

/** Title, form and results: the same content in the desktop panel and the phone sheet. */
export function PlannerContent({ data, pending, error, onSubmit, headerAction }: Props) {
  return (
    <Stack spacing={2.5} sx={{ p: { xs: 2, sm: 3 } }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'flex-start' }}>
        <Box sx={{ flex: 1 }}>
          <Typography variant="h1">Weather-Aware Truck Routing</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Compares three truck routes using the forecast at the time you reach each checkpoint,
            your load, and travel time.
          </Typography>
        </Box>
        {headerAction}
      </Stack>

      <TripForm onSubmit={onSubmit} submitting={pending} />

      {error && <Alert severity="error">{error.message}</Alert>}

      {(pending || data) && <Divider />}
      {pending && <ResultsSkeleton />}
      {data && !pending && <TripResults plan={data} />}
    </Stack>
  )
}

function ResultsSkeleton() {
  return (
    <Stack spacing={1.5} aria-label="Loading routes">
      <Typography variant="body2" color="text.secondary" role="status">
        Finding three truck routes, then checking the forecast at each checkpoint for the time
        you'll reach it. Long trips take a few seconds.
      </Typography>
      {[0, 1, 2].map((i) => (
        <Skeleton key={i} variant="rounded" height={150} />
      ))}
    </Stack>
  )
}
