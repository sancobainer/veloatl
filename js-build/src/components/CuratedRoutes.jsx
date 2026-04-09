export default function CuratedRoutes({ routes, onSelect }) {
  return (
    <div className="curated-routes">
      <p className="section-label">Pick a route to explore</p>
      <div className="route-list">
        {routes.map(route => {
          const p = route.properties
          return (
            <button
              key={p.id}
              className="route-card"
              onClick={() => onSelect(route)}
            >
              <div className="route-card-header">
                <span className="route-name">{p.name}</span>
                <span className="fun-score" title="Fun score">{p.fun_score}</span>
              </div>
              <p className="route-desc">{p.description}</p>
              <div className="route-stats">
                <span>📏 {p.distance_mi} mi</span>
                <span>⏱ {p.estimated_time_min} min</span>
                <span>⛰ {p.elevation_gain_ft} ft</span>
              </div>
              <div className="route-vibe">
                {p.vibe.map(v => (
                  <span key={v} className="vibe-tag">{v}</span>
                ))}
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}
