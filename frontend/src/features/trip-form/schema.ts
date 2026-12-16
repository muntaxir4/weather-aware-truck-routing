import { addDays, subHours } from 'date-fns'
import { z } from 'zod'

const place = z.object({ label: z.string(), lat: z.number(), lon: z.number() })

export const MAX_LOAD_LB = 80_000
export const INTERVALS = [10, 25, 50] as const

export const tripFormSchema = z
  .object({
    origin: place.nullable().refine((v) => v !== null, 'Choose an origin'),
    destination: place.nullable().refine((v) => v !== null, 'Choose a destination'),
    departure: z
      .date({ error: 'Pick a departure time' })
      .refine((d) => d >= subHours(new Date(), 1), "Departure can't be in the past")
      .refine((d) => d <= addDays(new Date(), 7), 'Departure must be within 7 days'),
    loadLb: z
      .number({ error: 'Enter the load weight' })
      .min(0, 'Load must be 0 or more')
      .max(MAX_LOAD_LB, `Load can't exceed ${MAX_LOAD_LB.toLocaleString()} lb`),
    intervalMi: z.union([z.literal(10), z.literal(25), z.literal(50)]),
  })
  .refine((v) => !v.origin || !v.destination || v.origin.label !== v.destination.label, {
    path: ['destination'],
    message: 'Destination must differ from origin',
  })

export type TripFormInput = z.input<typeof tripFormSchema>
export type TripFormValues = z.output<typeof tripFormSchema>
