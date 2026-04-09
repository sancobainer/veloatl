/**
 * Encode route state into URL query params (no backend needed).
 */
export function encodeRouteToUrl(routeState) {
  const url = new URL(window.location.href)
  url.search = ''

  if (!routeState) {
    window.history.replaceState({}, '', url.toString())
    return
  }

  if (routeState.type === 'curated') {
    url.searchParams.set('route', routeState.id)
  } else if (routeState.type === 'custom') {
    url.searchParams.set('start', `${routeState.start.lng},${routeState.start.lat}`)
    url.searchParams.set('end', `${routeState.end.lng},${routeState.end.lat}`)
  }

  window.history.replaceState({}, '', url.toString())
}

export function decodeRouteFromUrl() {
  const params = new URLSearchParams(window.location.search)

  if (params.has('route')) {
    return { type: 'curated', id: params.get('route') }
  }

  if (params.has('start') && params.has('end')) {
    const [sLng, sLat] = params.get('start').split(',').map(Number)
    const [eLng, eLat] = params.get('end').split(',').map(Number)
    if (!isNaN(sLng) && !isNaN(sLat) && !isNaN(eLng) && !isNaN(eLat)) {
      return {
        type: 'custom',
        start: { lng: sLng, lat: sLat },
        end: { lng: eLng, lat: eLat },
      }
    }
  }

  return null
}

export function buildShareUrl(routeState) {
  const url = new URL(window.location.href)
  url.search = ''
  if (routeState?.type === 'curated') url.searchParams.set('route', routeState.id)
  return url.toString()
}
