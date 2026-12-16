import { zodResolver } from '@hookform/resolvers/zod'
import SwapVertIcon from '@mui/icons-material/SwapVert'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import InputAdornment from '@mui/material/InputAdornment'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import ToggleButton from '@mui/material/ToggleButton'
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { DateTimePicker } from '@mui/x-date-pickers/DateTimePicker'
import { addDays, addHours, startOfHour, subHours } from 'date-fns'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import type { TripPlanRequest } from '../../api/types'
import { localTimeZone } from '../../lib/format'
import { LocationAutocomplete } from './LocationAutocomplete'
import {
  INTERVALS,
  MAX_LOAD_LB,
  tripFormSchema,
  type TripFormInput,
  type TripFormValues,
} from './schema'

interface Props {
  onSubmit: (request: TripPlanRequest) => void
  submitting: boolean
}

function defaultValues(): TripFormInput {
  return {
    origin: null,
    destination: null,
    departure: addHours(startOfHour(new Date()), 1),
    loadLb: 40_000,
    intervalMi: 25,
  }
}

export function TripForm({ onSubmit, submitting }: Props) {
  const [initialValues] = useState(defaultValues)
  const { control, handleSubmit, getValues, setValue } = useForm<
    TripFormInput,
    unknown,
    TripFormValues
  >({ resolver: zodResolver(tripFormSchema), defaultValues: initialValues })

  const swap = () => {
    const { origin, destination } = getValues()
    setValue('origin', destination)
    setValue('destination', origin)
  }

  const submit = handleSubmit((v) =>
    onSubmit({
      origin: v.origin!,
      destination: v.destination!,
      departure_at: v.departure.toISOString(),
      load_lb: v.loadLb,
      interval_mi: v.intervalMi,
    }),
  )

  return (
    <Stack component="form" spacing={2} onSubmit={submit} noValidate>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
        <Stack spacing={1.5} sx={{ flex: 1, minWidth: 0 }}>
          <Controller
            name="origin"
            control={control}
            render={({ field, fieldState }) => (
              <LocationAutocomplete
                label="Origin"
                value={field.value}
                onChange={field.onChange}
                error={fieldState.error?.message}
              />
            )}
          />
          <Controller
            name="destination"
            control={control}
            render={({ field, fieldState }) => (
              <LocationAutocomplete
                label="Destination"
                value={field.value}
                onChange={field.onChange}
                error={fieldState.error?.message}
              />
            )}
          />
        </Stack>
        <Tooltip title="Swap origin and destination">
          <IconButton onClick={swap} aria-label="Swap origin and destination" size="small">
            <SwapVertIcon />
          </IconButton>
        </Tooltip>
      </Stack>

      <Controller
        name="departure"
        control={control}
        render={({ field, fieldState }) => (
          <DateTimePicker
            label={`Departure (${localTimeZone()})`}
            value={field.value ?? null}
            onChange={(d) => field.onChange(d ?? undefined)}
            minDateTime={subHours(new Date(), 1)}
            maxDateTime={addDays(new Date(), 7)}
            ampm={false}
            slotProps={{
              textField: {
                size: 'small',
                fullWidth: true,
                error: Boolean(fieldState.error),
                helperText: fieldState.error?.message,
              },
            }}
          />
        )}
      />

      <Controller
        name="loadLb"
        control={control}
        render={({ field, fieldState }) => (
          <TextField
            label="Load weight"
            type="number"
            value={Number.isNaN(field.value) ? '' : field.value}
            onChange={(e) =>
              field.onChange(e.target.value === '' ? Number.NaN : Number(e.target.value))
            }
            error={Boolean(fieldState.error)}
            helperText={
              fieldState.error?.message ?? `Cargo only, up to ${MAX_LOAD_LB.toLocaleString()} lb`
            }
            slotProps={{
              input: { endAdornment: <InputAdornment position="end">lb</InputAdornment> },
              htmlInput: { min: 0, max: MAX_LOAD_LB, step: 1000, inputMode: 'numeric' },
            }}
          />
        )}
      />

      <Stack spacing={0.75}>
        <Typography variant="caption" color="text.secondary" id="interval-label">
          Check weather every
        </Typography>
        <Controller
          name="intervalMi"
          control={control}
          render={({ field }) => (
            <ToggleButtonGroup
              exclusive
              fullWidth
              size="small"
              color="primary"
              value={field.value}
              onChange={(_, v: number | null) => v !== null && field.onChange(v)}
              aria-labelledby="interval-label"
            >
              {INTERVALS.map((mi) => (
                <ToggleButton key={mi} value={mi}>
                  {mi} mi
                </ToggleButton>
              ))}
            </ToggleButtonGroup>
          )}
        />
      </Stack>

      <Button
        type="submit"
        variant="contained"
        size="large"
        loading={submitting}
        loadingPosition="start"
      >
        {submitting ? 'Checking routes and weather…' : 'Find safest route'}
      </Button>
    </Stack>
  )
}
