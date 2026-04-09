import { useRef, useEffect } from 'react'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
} from 'chart.js'
import { Line } from 'react-chartjs-2'
import { buildShareUrl } from '../lib/shareUrl'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip)

export default function RoutePanel({ route, onBack }) {
  if (!route) return null

  const isCustom = !route.properties?.id
  const p = route.properties || {}

  const elevationProfile = p.elevation_profile || generateFlatProfile()
  const labels = elevationProfile.map((_, i) => `${Math.round((i / (elevationProfile.length - 1)) * (p.distance_mi || 5))} mi`)

  const chartData = {
    labels,
    datasets: [{
      label: 'Elevation (ft)',
      data: elevationProfile,
      fill: true,
      borderColor: '#00ff88',
      backgroundColor: 'rgba(0,255,136,0.07)',
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 1.5,
    }],
  }

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        mode: 'index',
        intersect: false,
        backgroundColor: '#0d1a12',
        borderColor: '#1a2e20',
        borderWidth: 1,
        titleColor: '#8aab98',
        bodyColor: '#00ff88',
      },
    },
    scales: {
      x: { ticks: { maxTicksLimit: 5, color: '#5a7a68', font: { family: 'Space Mono', size: 9 } }, grid: { display: false } },
      y: { ticks: { color: '#5a7a68', font: { family: 'Space Mono', size: 9 } }, grid: { color: 'rgba(255,255,255,0.04)' } },
    },
  }

  const flatness = computeFlatness(elevationProfile)
  const shareUrl = p.id ? buildShareUrl({ type: 'curated', id: p.id }) : null

  function handleShare() {
    if (!shareUrl) return
    navigator.clipboard.writeText(shareUrl).then(() => {
      alert('Link copied to clipboard!')
    })
  }

  return (
    <div className="route-panel">
      <button className="back-btn" onClick={onBack}>← Back</button>

      <h2 className="panel-title">{isCustom ? 'Custom Route' : p.name}</h2>

      {!isCustom && <p className="panel-desc">{p.description}</p>}

      <div className="panel-stats">
        {p.distance_mi && <Stat label="Distance" value={`${p.distance_mi} mi`} />}
        {p.estimated_time_min && <Stat label="Est. Time" value={`${p.estimated_time_min} min`} />}
        {p.elevation_gain_ft !== undefined && <Stat label="Climb" value={`${p.elevation_gain_ft} ft`} />}
        <Stat label="Flatness" value={flatnessLabel(flatness)} highlight={flatness > 80} />
      </div>

      {p.vibe && (
        <div className="vibe-section">
          {p.vibe.map(v => <span key={v} className="vibe-tag">{v}</span>)}
        </div>
      )}

      <div className="elevation-chart-wrap">
        <p className="chart-label">Elevation Profile</p>
        <div style={{ height: 120 }}>
          <Line data={chartData} options={chartOptions} />
        </div>
      </div>

      {p.surface && (
        <div className="surface-info">
          <span className="surface-badge surface-{p.surface}">{surfaceIcon(p.surface)} {p.surface}</span>
        </div>
      )}

      {shareUrl && (
        <button className="share-btn" onClick={handleShare}>
          🔗 Share this route
        </button>
      )}
    </div>
  )
}

function Stat({ label, value, highlight }) {
  return (
    <div className={`stat ${highlight ? 'stat-highlight' : ''}`}>
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  )
}

function generateFlatProfile() {
  return Array.from({ length: 10 }, (_, i) => 800 + Math.sin(i * 0.5) * 10)
}

function computeFlatness(profile) {
  if (!profile?.length) return 100
  const gain = profile.reduce((acc, v, i) => {
    if (i === 0) return acc
    const diff = v - profile[i - 1]
    return acc + (diff > 0 ? diff : 0)
  }, 0)
  return Math.max(0, Math.round(100 - gain / 2))
}

function flatnessLabel(score) {
  if (score >= 90) return '◆ FLAT'
  if (score >= 75) return '◈ MOSTLY FLAT'
  if (score >= 55) return '◉ SOME HILLS'
  return '▲ HILLY'
}

function surfaceIcon(surface) {
  if (surface === 'paved') return '🛣'
  if (surface === 'gravel') return '🪨'
  if (surface === 'natural') return '🌿'
  return '🛤'
}
