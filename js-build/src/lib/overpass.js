const ATLANTA_BBOX = '33.65,-84.55,33.89,-84.28'
const OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
const CACHE_TTL_MS = 24 * 60 * 60 * 1000 // 24 hours

function cacheGet(key) {
  try {
    const raw = localStorage.getItem(key)
    if (!raw) return null
    const { ts, data } = JSON.parse(raw)
    if (Date.now() - ts > CACHE_TTL_MS) { localStorage.removeItem(key); return null }
    return data
  } catch { return null }
}

function cacheSet(key, data) {
  try { localStorage.setItem(key, JSON.stringify({ ts: Date.now(), data })) } catch {}
}

async function query(ql, label) {
  console.log(`[VELO] ${label}: sending Overpass request…`)
  const res = await fetch(OVERPASS_URL, {
    method: 'POST',
    body: `data=${encodeURIComponent(ql)}`,
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
  console.log(`[VELO] ${label}: HTTP ${res.status}`)
  if (!res.ok) throw new Error(`Overpass ${res.status}`)
  const json = await res.json()
  console.warn(`[VELO] ${label}: ${json.elements?.length ?? 0} elements received`)
  return json
}

export async function fetchBikePOIs() {
  const cached = cacheGet('atl_bike_pois')
  if (cached) { console.warn('[VELO] POIs: cache hit,', cached.features.length, 'features'); return cached }

  const ql = `
    [out:json][timeout:30][bbox:${ATLANTA_BBOX}];
    (
      node[amenity=cafe];
      node[amenity=pub];
      node[amenity=bar];
      node[shop=bicycle];
    );
    out body;
  `
  const data = await query(ql, 'POIs')
  const geojson = {
    type: 'FeatureCollection',
    features: data.elements
      .filter(el => el.lat && el.lon && el.tags?.name)
      .map(el => ({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [el.lon, el.lat] },
        properties: {
          id: el.id,
          name: el.tags.name,
          type: el.tags.amenity || el.tags.shop,
          opening_hours: el.tags.opening_hours || null,
          website: el.tags.website || null,
          bicycle: el.tags.bicycle || null,
        },
      })),
  }
  console.warn('[VELO] POIs: cached', geojson.features.length, 'named places')
  cacheSet('atl_bike_pois', geojson)
  return geojson
}

export async function fetchBikeLanes() {
  const cached = cacheGet('atl_bike_lanes_v4')
  if (cached) { console.warn('[VELO] BikeLanes: cache hit,', cached.features.length, 'features'); return cached }

  console.warn('[VELO] BikeLanes: fetching from Overpass…')
  const ql = `
    [out:json][timeout:45][bbox:${ATLANTA_BBOX}];
    (
      way[highway=cycleway];
      way[cycleway=track];
      way[cycleway:right=track];
      way[cycleway:left=track];
      way[cycleway=lane];
      way[cycleway:right=lane];
      way[cycleway:left=lane];
      way[cycleway=shared_lane];
      way[cycleway=shared];
      way[bicycle=designated][highway!=cycleway];
    );
    out geom;
  `
  const data = await query(ql, 'BikeLanes')

  // Classify each way into protection level
  function laneType(tags) {
    const h = tags.highway || ''
    const cy = tags.cycleway || tags['cycleway:right'] || tags['cycleway:left'] || ''
    if (h === 'cycleway' || cy === 'track') return 'protected'
    if (cy === 'lane') return 'painted'
    return 'sharrow'
  }

  const geojson = {
    type: 'FeatureCollection',
    features: data.elements
      .filter(el => el.geometry?.length > 1)
      .map(el => ({
        type: 'Feature',
        geometry: {
          type: 'LineString',
          coordinates: el.geometry.map(pt => [pt.lon, pt.lat]),
        },
        properties: {
          laneType: laneType(el.tags || {}),
          name: el.tags?.name || null,
          surface: el.tags?.surface || null,
        },
      })),
  }
  const counts = geojson.features.reduce((a, f) => { a[f.properties.laneType] = (a[f.properties.laneType] || 0) + 1; return a }, {})
  console.warn('[VELO] BikeLanes: parsed', geojson.features.length, 'features', counts)
  cacheSet('atl_bike_lanes_v4', geojson)
  return geojson
}

const ATL_GIS_BIKE_LANES_URL =
  'https://gis.atlantaga.gov/dpcd/rest/services/OpenDataService/FeatureServer/30/query'

export async function fetchAtlantaGISLanes() {
  const cached = cacheGet('atl_gis_lanes')
  if (cached) { console.warn('[VELO] GIS: cache hit,', cached.features.length, 'features'); return cached }

  console.warn('[VELO] GIS: fetching Atlanta city bike lane data…')
  try {
    const url = new URL(ATL_GIS_BIKE_LANES_URL)
    url.searchParams.set('where', '1=1')
    url.searchParams.set('outFields', '*')
    url.searchParams.set('outSR', '4326')
    url.searchParams.set('f', 'geojson')
    url.searchParams.set('resultRecordCount', '2000')

    const res = await fetch(url.toString(), { headers: { 'Accept': 'application/json' } })
    console.warn('[VELO] GIS: HTTP', res.status)
    if (!res.ok) throw new Error(`GIS ${res.status}`)
    const geojson = await res.json()
    console.warn('[VELO] GIS: raw features received:', geojson.features?.length ?? 0)

    if (geojson.features) {
      geojson.features = geojson.features.map(f => {
        const ft = (f.properties?.FACILITYPE || f.properties?.BIKE_FACIL || '').toLowerCase()
        let laneType = 'painted'
        if (ft.includes('protected') || ft.includes('separated') || ft.includes('track')) laneType = 'protected'
        else if (ft.includes('shared') || ft.includes('sharrow')) laneType = 'sharrow'
        return { ...f, properties: { ...f.properties, laneType, _source: 'gis' } }
      })
    }

    console.warn('[VELO] GIS: cached', geojson.features?.length ?? 0, 'features')
    cacheSet('atl_gis_lanes', geojson)
    return geojson
  } catch (e) {
    console.warn('[VELO] GIS: fetch failed —', e.message)
    return { type: 'FeatureCollection', features: [] }
  }
}

export async function fetchBackroads() {
  const cached = cacheGet('atl_backroads_v3')
  if (cached) { console.warn('[VELO] Backroads: cache hit,', cached.features.length, 'features'); return cached }

  console.warn('[VELO] Backroads: fetching from Overpass…')
  const ql = `
    [out:json][timeout:45][bbox:${ATLANTA_BBOX}];
    (
      way[highway=living_street];
      way[highway=residential][surface~"asphalt|paved|concrete"];
      way[highway=path][bicycle!=no];
      way[highway=footway][bicycle=yes];
      way[highway=track][bicycle!=no];
    );
    out geom;
  `
  const data = await query(ql, 'Backroads')
  const geojson = {
    type: 'FeatureCollection',
    features: data.elements
      .filter(el => el.geometry?.length > 1)
      .map(el => ({
        type: 'Feature',
        geometry: {
          type: 'LineString',
          coordinates: el.geometry.map(pt => [pt.lon, pt.lat]),
        },
        properties: { highway: el.tags?.highway, name: el.tags?.name || null },
      })),
  }
  console.warn('[VELO] Backroads: parsed', geojson.features.length, 'features')
  cacheSet('atl_backroads_v3', geojson)
  return geojson
}
