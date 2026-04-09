const TYPE_LABELS = {
  cafe: '☕ Cafe',
  pub: '🍺 Pub',
  bar: '🍹 Bar',
  restaurant: '🍽 Restaurant',
  bicycle: '🚲 Bike Shop',
  park: '🌳 Park',
  food_court: '🥡 Food Court',
}

export function poiColor(type) {
  switch (type) {
    case 'cafe': return '#ffb700'
    case 'pub':
    case 'bar': return '#ff6b6b'
    case 'restaurant': return '#ff9f43'
    case 'bicycle': return '#00d4ff'
    case 'park': return '#00ff88'
    default: return '#8aab98'
  }
}

export function poiEmoji(type) {
  switch (type) {
    case 'cafe': return '☕'
    case 'pub':
    case 'bar': return '🍺'
    case 'restaurant': return '🍽'
    case 'bicycle': return '🚲'
    case 'park': return '🌳'
    default: return '📍'
  }
}

export default function POIPopup({ feature, onClose }) {
  if (!feature) return null
  const p = feature.properties
  return (
    <div className="poi-popup">
      <button className="poi-popup-close" onClick={onClose}>×</button>
      <div className="poi-popup-type">{TYPE_LABELS[p.type] || p.type}</div>
      <div className="poi-popup-name">{p.name}</div>
      {p.cuisine && <div className="poi-popup-detail">🍴 {p.cuisine}</div>}
      {p.opening_hours && <div className="poi-popup-detail">🕐 {p.opening_hours}</div>}
      {p.bicycle === 'yes' && <div className="poi-popup-badge">✅ Bike friendly</div>}
      {p.website && (
        <a className="poi-popup-link" href={p.website} target="_blank" rel="noreferrer">
          Visit website →
        </a>
      )}
    </div>
  )
}
