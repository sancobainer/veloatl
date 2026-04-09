import { useEffect, useRef, useCallback } from 'react'
import mapboxgl from 'mapbox-gl'
import 'mapbox-gl/dist/mapbox-gl.css'
import { fetchBikeRoute } from '../lib/routing'
import { fetchBikePOIs, fetchBackroads, fetchBikeLanes, fetchAtlantaGISLanes } from '../lib/overpass'
import { poiColor, poiEmoji } from './POIPopup'
import { CATEGORIES } from '../lib/civicData'
import beltlineData from '../data/beltline_trails.json'
import greenwaysData from '../data/atlanta_greenways.json'

mapboxgl.accessToken = import.meta.env.VITE_MAPBOX_TOKEN || ''

const ATLANTA_CENTER = [-84.388, 33.749]
const ATLANTA_ZOOM = 12

// CartoDB Dark Matter — nightlife Atlanta
const BASE_STYLE = {
  version: 8,
  sources: {
    'carto-dark': {
      type: 'raster',
      tiles: [
        'https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png',
        'https://b.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png',
        'https://c.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png',
      ],
      tileSize: 256,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> © <a href="https://carto.com/">CARTO</a>',
      maxzoom: 19,
    },
  },
  layers: [{ id: 'carto-dark-layer', type: 'raster', source: 'carto-dark' }],
}

export default function Map({
  layers,
  activeRoute,
  customRoute,
  routeMode,
  pins,
  onPinsChange,
  onCustomRouteReady,
  civicIssues,
}) {
  const mapContainer = useRef(null)
  const map = useRef(null)
  const markersRef = useRef([])
  const poiMarkersRef = useRef([])
  const civicMarkersRef = useRef([])

  // Init map
  useEffect(() => {
    if (map.current) return

    map.current = new mapboxgl.Map({
      container: mapContainer.current,
      style: BASE_STYLE,
      center: ATLANTA_CENTER,
      zoom: ATLANTA_ZOOM,
    })

    map.current.addControl(new mapboxgl.NavigationControl(), 'top-right')
    map.current.addControl(
      new mapboxgl.GeolocateControl({ positionOptions: { enableHighAccuracy: true }, trackUserLocation: true }),
      'top-right'
    )

    map.current.on('load', () => {
      console.warn('[VELO] Map loaded — adding layers and fetching data')
      addStaticLayers()
      loadDynamicData()
    })

    return () => {
      map.current?.remove()
      map.current = null
    }
  }, [])

  function addStaticLayers() {
    const m = map.current

    // Backroads — visible teal/sage, dashed
    m.addSource('backroads', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
    m.addLayer({
      id: 'backroads-glow',
      type: 'line',
      source: 'backroads',
      paint: { 'line-color': '#4a9e7a', 'line-width': 6, 'line-opacity': 0.10, 'line-blur': 4 },
    })
    m.addLayer({
      id: 'backroads-line',
      type: 'line',
      source: 'backroads',
      paint: {
        'line-color': '#4a9e7a',
        'line-width': 1.4,
        'line-opacity': 0.75,
        'line-dasharray': [5, 4],
      },
    })

    // BeltLine — neon green glow (glow base + sharp top)
    m.addSource('beltline', { type: 'geojson', data: beltlineData })
    m.addLayer({
      id: 'beltline-glow',
      type: 'line',
      source: 'beltline',
      paint: { 'line-color': '#00ff88', 'line-width': 10, 'line-opacity': 0.12, 'line-blur': 6 },
    })
    m.addLayer({
      id: 'beltline-line',
      type: 'line',
      source: 'beltline',
      paint: { 'line-color': '#00ff88', 'line-width': 2.5, 'line-opacity': 1 },
    })

    // Greenways — electric cyan
    m.addSource('greenways', { type: 'geojson', data: greenwaysData })
    m.addLayer({
      id: 'greenways-glow',
      type: 'line',
      source: 'greenways',
      paint: { 'line-color': '#00d4ff', 'line-width': 8, 'line-opacity': 0.1, 'line-blur': 5 },
    })
    m.addLayer({
      id: 'greenways-line',
      type: 'line',
      source: 'greenways',
      paint: { 'line-color': '#00d4ff', 'line-width': 2, 'line-opacity': 0.9, 'line-dasharray': [6, 3] },
    })

    // Strava cycling heatmap — public tile overlay (no auth needed for global layer)
    m.addSource('strava', {
      type: 'raster',
      tiles: [
        'https://heatmap-external-a.strava.com/tiles/cycling/hot/{z}/{x}/{y}.png',
        'https://heatmap-external-b.strava.com/tiles/cycling/hot/{z}/{x}/{y}.png',
        'https://heatmap-external-c.strava.com/tiles/cycling/hot/{z}/{x}/{y}.png',
      ],
      tileSize: 256,
      attribution: '© Strava',
      minzoom: 0,
      maxzoom: 15,
    })
    m.addLayer({
      id: 'strava-heat',
      type: 'raster',
      source: 'strava',
      paint: { 'raster-opacity': 0.35 },
      layout: { visibility: 'none' }, // off by default, user toggles on
    })

    // Bike lanes — OSM + City GIS (merged into one source, split by laneType filter)
    m.addSource('bike-lanes', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })

    // Protected lanes (cycleway=track, highway=cycleway) — solid neon green glow
    m.addLayer({
      id: 'lanes-protected-glow',
      type: 'line', source: 'bike-lanes',
      filter: ['==', ['get', 'laneType'], 'protected'],
      paint: { 'line-color': '#00ff88', 'line-width': 8, 'line-opacity': 0.18, 'line-blur': 5 },
    })
    m.addLayer({
      id: 'lanes-protected-line',
      type: 'line', source: 'bike-lanes',
      filter: ['==', ['get', 'laneType'], 'protected'],
      paint: { 'line-color': '#00ff88', 'line-width': 2.5, 'line-opacity': 0.95 },
    })

    // Painted lanes (cycleway=lane) — dashed amber
    m.addLayer({
      id: 'lanes-painted-glow',
      type: 'line', source: 'bike-lanes',
      filter: ['==', ['get', 'laneType'], 'painted'],
      paint: { 'line-color': '#ffb700', 'line-width': 7, 'line-opacity': 0.14, 'line-blur': 4 },
    })
    m.addLayer({
      id: 'lanes-painted-line',
      type: 'line', source: 'bike-lanes',
      filter: ['==', ['get', 'laneType'], 'painted'],
      paint: { 'line-color': '#ffb700', 'line-width': 2, 'line-opacity': 0.9, 'line-dasharray': [8, 4] },
    })

    // Sharrows / shared lanes — dotted coral
    m.addLayer({
      id: 'lanes-sharrow-glow',
      type: 'line', source: 'bike-lanes',
      filter: ['==', ['get', 'laneType'], 'sharrow'],
      paint: { 'line-color': '#ff6b6b', 'line-width': 6, 'line-opacity': 0.12, 'line-blur': 4 },
    })
    m.addLayer({
      id: 'lanes-sharrow-line',
      type: 'line', source: 'bike-lanes',
      filter: ['==', ['get', 'laneType'], 'sharrow'],
      paint: { 'line-color': '#ff6b6b', 'line-width': 1.5, 'line-opacity': 0.8, 'line-dasharray': [3, 5] },
    })

    // Active route — amber pulse
    m.addSource('active-route', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
    m.addLayer({
      id: 'active-route-glow',
      type: 'line',
      source: 'active-route',
      paint: { 'line-color': '#ffb700', 'line-width': 16, 'line-opacity': 0.15, 'line-blur': 8 },
    })
    m.addLayer({
      id: 'active-route-line',
      type: 'line',
      source: 'active-route',
      paint: { 'line-color': '#ffb700', 'line-width': 3.5, 'line-opacity': 1 },
    })
  }

  async function loadDynamicData() {
    const m = map.current

    // Load POIs first
    try {
      const pois = await fetchBikePOIs()
      console.warn('[VELO] Map: rendering', pois.features.length, 'POI markers')
      renderPOIMarkers(pois)
    } catch (e) {
      console.warn('[VELO] Map: POI render failed:', e)
    }

    await new Promise(r => setTimeout(r, 2000))

    // Load backroads
    try {
      const backroads = await fetchBackroads()
      const src = m.getSource('backroads')
      console.warn('[VELO] Map: setting backroads source, source exists:', !!src, 'features:', backroads.features.length)
      src?.setData(backroads)
    } catch (e) {
      console.warn('[VELO] Map: backroads render failed:', e)
    }

    await new Promise(r => setTimeout(r, 2000))

    // Load bike lanes (OSM)
    let osmLanes = { type: 'FeatureCollection', features: [] }
    try {
      osmLanes = await fetchBikeLanes()
    } catch (e) {
      console.warn('[VELO] Map: OSM bike lanes fetch failed:', e)
    }

    await new Promise(r => setTimeout(r, 1000))

    // Load Atlanta city GIS lanes and merge
    let gisLanes = { type: 'FeatureCollection', features: [] }
    try {
      gisLanes = await fetchAtlantaGISLanes()
    } catch (e) {
      console.warn('[VELO] Map: GIS lanes fetch failed:', e)
    }

    const merged = {
      type: 'FeatureCollection',
      features: [...osmLanes.features, ...gisLanes.features],
    }
    const laneSrc = m.getSource('bike-lanes')
    console.warn('[VELO] Map: setting bike-lanes source, source exists:', !!laneSrc, 'total features:', merged.features.length)
    laneSrc?.setData(merged)
    console.warn('[VELO] Map: all data loaded ✓')
  }

  function renderPOIMarkers(geojson) {
    poiMarkersRef.current.forEach(m => m.remove())
    poiMarkersRef.current = []

    geojson.features.forEach(feature => {
      const { type, name, opening_hours, website, bicycle } = feature.properties
      const [lng, lat] = feature.geometry.coordinates

      const el = document.createElement('div')
      el.style.cssText = `
        font-size: 12px;
        cursor: pointer;
        background: #0f1a14;
        border: 1.5px solid ${poiColor(type)};
        border-radius: 50%;
        width: 22px;
        height: 22px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 0 8px ${poiColor(type)}66;
      `
      el.innerHTML = poiEmoji(type)

      const color = poiColor(type)
      const popupHTML = `
        <div style="font-family:'Space Grotesk',system-ui,sans-serif;min-width:170px;background:#0f1a14;padding:2px 0 0">
          <div style="font-size:0.62rem;text-transform:uppercase;letter-spacing:1.2px;color:${color};margin-bottom:4px;font-weight:600">${type}</div>
          <div style="font-weight:700;font-size:0.95rem;color:#e8f5f0;margin-bottom:6px;line-height:1.2">${name}</div>
          ${opening_hours ? `<div style="font-size:0.72rem;color:#8aab98;margin-bottom:3px">🕐 ${opening_hours}</div>` : ''}
          ${bicycle === 'yes' ? `<div style="font-size:0.68rem;background:#0d2f1e;color:#00ff88;border:1px solid #00ff8840;border-radius:4px;padding:2px 8px;display:inline-block;font-weight:600;margin-top:4px;letter-spacing:.5px">✦ BIKE FRIENDLY</div>` : ''}
          ${website ? `<a href="${website}" target="_blank" style="display:block;margin-top:8px;font-size:0.72rem;color:${color};font-weight:600;letter-spacing:.3px;text-decoration:none">OPEN ↗</a>` : ''}
        </div>
      `

      const popup = new mapboxgl.Popup({ offset: 14, closeButton: true, maxWidth: '240px' })
        .setHTML(popupHTML)

      const marker = new mapboxgl.Marker({ element: el })
        .setLngLat([lng, lat])
        .setPopup(popup)
        .addTo(map.current)

      poiMarkersRef.current.push(marker)
    })
  }

  // Civic issue markers
  useEffect(() => {
    if (!map.current || !civicIssues?.length) return

    civicMarkersRef.current.forEach(m => m.remove())
    civicMarkersRef.current = []

    civicIssues.forEach(issue => {
      const cat = CATEGORIES[issue.category] || CATEGORIES.other
      const { color, icon } = cat

      const el = document.createElement('div')
      el.style.cssText = `
        font-size: 11px;
        cursor: pointer;
        background: #0a0e0b;
        border: 1.5px solid ${color};
        border-radius: 4px;
        width: 22px;
        height: 22px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 0 10px ${color}55;
      `
      el.innerHTML = icon

      const voteCount = issue.vote_count || 0
      const sourceLabel = issue.source === 'seeclickfix' ? '311' : issue.source === 'reddit' ? 'Reddit' : 'Community'

      const popup = new mapboxgl.Popup({ offset: 12, closeButton: true, maxWidth: '260px' })
        .setHTML(`
          <div style="font-family:'Space Grotesk',system-ui,sans-serif;background:#0a0e0b;padding:2px 0 0">
            <div style="display:flex;align-items:center;gap:6px;margin-bottom:5px">
              <span style="font-size:0.6rem;text-transform:uppercase;letter-spacing:1px;color:${color};font-weight:700;border:1px solid ${color}44;padding:1px 6px;border-radius:3px">${cat.label}</span>
              <span style="font-size:0.58rem;color:#5a7a68;text-transform:uppercase;letter-spacing:.8px">${sourceLabel}</span>
            </div>
            <div style="font-weight:700;font-size:0.88rem;color:#e8f5f0;line-height:1.3;margin-bottom:8px">${issue.title}</div>
            <div style="display:flex;align-items:center;justify-content:space-between">
              <span style="font-family:'Space Mono',monospace;font-size:0.75rem;color:${color}">${voteCount} signatures</span>
              ${issue.external_url ? `<a href="${issue.external_url}" target="_blank" style="font-size:0.68rem;color:#5a7a68;text-decoration:none;font-weight:600">VIEW ↗</a>` : ''}
            </div>
          </div>
        `)

      const marker = new mapboxgl.Marker({ element: el })
        .setLngLat([issue.lng, issue.lat])
        .setPopup(popup)
        .addTo(map.current)

      civicMarkersRef.current.push(marker)
    })
  }, [civicIssues])

  // Layer visibility
  useEffect(() => {
    const m = map.current
    if (!m?.isStyleLoaded()) return
    const vis = on => (on ? 'visible' : 'none')
    const setVis = (id, on) => { if (m.getLayer(id)) m.setLayoutProperty(id, 'visibility', vis(on)) }

    ;['beltline-glow', 'beltline-line'].forEach(id => setVis(id, layers.beltline))
    ;['greenways-glow', 'greenways-line'].forEach(id => setVis(id, layers.greenways))
    ;['backroads-glow', 'backroads-line'].forEach(id => setVis(id, layers.backroads))
    setVis('strava-heat', layers.strava)
    ;[
      'lanes-protected-glow', 'lanes-protected-line',
      'lanes-painted-glow', 'lanes-painted-line',
      'lanes-sharrow-glow', 'lanes-sharrow-line',
    ].forEach(id => setVis(id, layers.bikeLanes))
  }, [layers])

  // Highlight curated route
  useEffect(() => {
    if (!map.current?.isStyleLoaded()) return
    const src = map.current.getSource('active-route')
    if (!src) return
    if (activeRoute) {
      src.setData(activeRoute)
      const coords = activeRoute.geometry.coordinates
      const bounds = coords.reduce((b, c) => b.extend(c), new mapboxgl.LngLatBounds(coords[0], coords[0]))
      map.current.fitBounds(bounds, { padding: 80 })
    } else {
      src.setData({ type: 'FeatureCollection', features: [] })
    }
  }, [activeRoute])

  // Show custom route
  useEffect(() => {
    if (!map.current?.isStyleLoaded()) return
    const src = map.current.getSource('active-route')
    if (!src || !customRoute?.geojson) return
    src.setData(customRoute.geojson)
    const coords = customRoute.geojson.geometry.coordinates
    const bounds = coords.reduce((b, c) => b.extend(c), new mapboxgl.LngLatBounds(coords[0], coords[0]))
    map.current.fitBounds(bounds, { padding: 80 })
  }, [customRoute])

  // Map click handler for custom routing
  const handleMapClick = useCallback((e) => {
    if (routeMode !== 'custom') return
    const { lng, lat } = e.lngLat
    onPinsChange(prev => prev.length < 2 ? [...prev, { lng, lat }] : [{ lng, lat }])
  }, [routeMode, onPinsChange])

  useEffect(() => {
    if (!map.current) return
    map.current.on('click', handleMapClick)
    return () => map.current?.off('click', handleMapClick)
  }, [handleMapClick])

  // Pin markers for A→B routing
  useEffect(() => {
    markersRef.current.forEach(m => m.remove())
    markersRef.current = []
    if (!map.current) return

    pins.forEach((pin, i) => {
      const el = document.createElement('div')
      el.style.cssText = `font-size: 22px; cursor: pointer; line-height: 1;`
      el.innerHTML = i === 0 ? '🟢' : '🔴'

      const marker = new mapboxgl.Marker({ element: el })
        .setLngLat([pin.lng, pin.lat])
        .addTo(map.current)
      markersRef.current.push(marker)
    })

    if (pins.length === 2) {
      fetchBikeRoute(pins[0], pins[1]).then(result => {
        if (result) onCustomRouteReady(result)
      })
    }
  }, [pins])

  return (
    <div
      ref={mapContainer}
      style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}
    />
  )
}
