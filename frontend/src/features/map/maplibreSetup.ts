import { setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

// MapLibre finds its worker relative to its own module URL. Bundling moves that module
// (and the production build would not emit the worker at all), so serve the worker as
// an asset and register its URL explicitly.
setWorkerUrl(workerUrl)
