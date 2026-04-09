export default function LayerToggle({ layers, onToggle }) {
  const options = [
    { key: 'beltline', label: '⬡ BeltLine Trails', color: '#00ff88' },
    { key: 'greenways', label: '⬡ Greenways & Paths', color: '#00d4ff' },
    { key: 'backroads', label: '⬡ Quiet Backroads', color: '#4a9e7a' },
    { key: 'strava',    label: '⬡ Strava Heatmap', color: '#fc4c02' },
    { key: 'bikeLanes', label: '⬡ Bike Lanes', color: '#ffb700', sublabels: [
      { color: '#00ff88', text: '▬ Protected' },
      { color: '#ffb700', text: '╌ Painted' },
      { color: '#ff6b6b', text: '┄ Sharrow' },
    ]},
  ]

  return (
    <div className="layer-toggle">
      <p className="section-label">Layers</p>
      {options.map(({ key, label, color, sublabels }) => (
        <div key={key}>
          <label className="toggle-row" style={{ '--layer-color': color }}>
            <input
              type="checkbox"
              checked={layers[key]}
              onChange={() => onToggle(key)}
            />
            <span className="toggle-check" style={layers[key] ? { borderColor: color, background: `${color}22` } : {}}>
              {layers[key] && <span style={{ width: 6, height: 6, background: color, borderRadius: 1, display: 'block', boxShadow: `0 0 4px ${color}` }} />}
            </span>
            <span style={layers[key] ? { color } : {}}>{label}</span>
          </label>
          {sublabels && layers[key] && (
            <div style={{ display: 'flex', gap: 10, paddingLeft: 28, marginBottom: 6, flexWrap: 'wrap' }}>
              {sublabels.map(s => (
                <span key={s.text} style={{ fontSize: '0.65rem', color: s.color, letterSpacing: '.5px', fontFamily: "'Space Mono', monospace" }}>
                  {s.text}
                </span>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
