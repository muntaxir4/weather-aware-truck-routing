import { format } from 'date-fns'

export function formatDuration(seconds: number): string {
  const minutes = Math.round(seconds / 60)
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h && m) return `${h} h ${m} min`
  if (h) return `${h} h`
  return `${m} min`
}

export function formatMiles(miles: number): string {
  return `${Math.round(miles).toLocaleString()} mi`
}

/** e.g. "Tue 14:05", in the browser's time zone. */
export function formatEta(iso: string | Date): string {
  return format(typeof iso === 'string' ? new Date(iso) : iso, 'EEE HH:mm')
}

export function formatDateTime(iso: string | Date): string {
  return format(typeof iso === 'string' ? new Date(iso) : iso, 'EEE d MMM, HH:mm')
}

export const localTimeZone = (): string =>
  new Intl.DateTimeFormat(undefined, { timeZoneName: 'short' })
    .formatToParts(new Date())
    .find((p) => p.type === 'timeZoneName')?.value ?? ''
