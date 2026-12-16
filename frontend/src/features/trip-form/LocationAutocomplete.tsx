import Autocomplete from '@mui/material/Autocomplete'
import TextField from '@mui/material/TextField'
import { useState } from 'react'
import { usePlaceSearch } from '../../api/queries'
import type { Place } from '../../api/types'
import { useDebouncedValue } from '../../lib/useDebouncedValue'

interface Props {
  label: string
  value: Place | null
  onChange: (place: Place | null) => void
  error?: string
}

export function LocationAutocomplete({ label, value, onChange, error }: Props) {
  const [input, setInput] = useState('')
  const debounced = useDebouncedValue(input, 250)
  const search = usePlaceSearch(value && input === value.label ? '' : debounced)

  const options = search.data ?? []

  return (
    <Autocomplete
      value={value}
      onChange={(_, place) => onChange(place)}
      inputValue={input}
      onInputChange={(_, text) => setInput(text)}
      options={
        value && !options.some((o) => o.label === value.label) ? [value, ...options] : options
      }
      filterOptions={(x) => x}
      getOptionLabel={(o) => o.label}
      isOptionEqualToValue={(a, b) => a.label === b.label && a.lat === b.lat && a.lon === b.lon}
      loading={search.isFetching}
      noOptionsText={input.trim().length < 2 ? 'Type at least 2 characters' : 'No places found'}
      autoHighlight
      size="small"
      renderInput={(params) => (
        <TextField
          {...params}
          label={label}
          placeholder="City or address"
          error={Boolean(error || search.error)}
          helperText={error ?? (search.error ? search.error.message : undefined)}
        />
      )}
    />
  )
}
