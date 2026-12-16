import 'maplibre-gl/dist/maplibre-gl.css'
import Map, { NavigationControl } from 'react-map-gl/maplibre'

const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty'
const US_VIEW = { longitude: -96, latitude: 38.5, zoom: 3.6 }

export function MapView() {
  return (
    <Map initialViewState={US_VIEW} mapStyle={MAP_STYLE} style={{ width: '100%', height: '100%' }}>
      <NavigationControl position="top-right" showCompass={false} />
    </Map>
  )
}
