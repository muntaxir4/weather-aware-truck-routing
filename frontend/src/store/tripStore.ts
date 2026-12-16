import { create } from 'zustand'

export interface SelectedCheckpoint {
  routeLabel: string
  index: number
}

interface TripUiState {
  selectedRoute: string | null
  selectedCheckpoint: SelectedCheckpoint | null
  /** Hours after departure shown by the heatmap, 0–48. */
  forecastHour: number
  selectRoute: (label: string | null) => void
  selectCheckpoint: (checkpoint: SelectedCheckpoint | null) => void
  setForecastHour: (hour: number) => void
  reset: (recommendedRoute: string) => void
}

export const useTripStore = create<TripUiState>()((set) => ({
  selectedRoute: null,
  selectedCheckpoint: null,
  forecastHour: 0,
  selectRoute: (label) => set({ selectedRoute: label, selectedCheckpoint: null }),
  selectCheckpoint: (checkpoint) =>
    set(
      checkpoint
        ? { selectedCheckpoint: checkpoint, selectedRoute: checkpoint.routeLabel }
        : { selectedCheckpoint: null },
    ),
  setForecastHour: (hour) => set({ forecastHour: hour }),
  reset: (recommendedRoute) =>
    set({ selectedRoute: recommendedRoute, selectedCheckpoint: null, forecastHour: 0 }),
}))
