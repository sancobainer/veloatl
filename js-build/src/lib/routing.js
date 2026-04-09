/**
 * Fetch a bike-friendly route between two points using OSRM public API.
 * Uses the "bike" profile which respects cycleways, avoids highways.
 */
export async function fetchBikeRoute(start, end) {
  const coords = `${start.lng},${start.lat};${end.lng},${end.lat}`
  const url = `https://router.project-osrm.org/route/v1/bike/${coords}?overview=full&geometries=geojson&steps=false`

  try {
    const res = await fetch(url)
    if (!res.ok) throw new Error(`OSRM error: ${res.status}`)
    const data = await res.json()

    if (!data.routes?.length) return null

    const route = data.routes[0]
    const distanceKm = route.distance / 1000
    const distanceMi = (distanceKm * 0.621371).toFixed(1)
    const durationMin = Math.round(route.duration / 60)

    return {
      start,
      end,
      geojson: {
        type: 'Feature',
        properties: {
          distance_mi: parseFloat(distanceMi),
          estimated_time_min: durationMin,
          elevation_gain_ft: null, // would require elevation API
          surface: 'mixed',
          vibe: ['🚲 Custom Route'],
        },
        geometry: route.geometry,
      },
    }
  } catch (err) {
    console.error('Routing failed:', err)
    return null
  }
}
