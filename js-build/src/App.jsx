console.warn('[VELO] App module loaded')
import { useState, useEffect } from 'react'
import Map from './components/Map'
import CuratedRoutes from './components/CuratedRoutes'
import RoutePanel from './components/RoutePanel'
import LayerToggle from './components/LayerToggle'
import IssuePanel from './components/IssuePanel'
import { decodeRouteFromUrl, encodeRouteToUrl } from './lib/shareUrl'
import { fetchAllCivicIssues } from './lib/civicData'
import { getMyVotes } from './lib/supabase'
import curatedRoutes from './data/curated_routes.json'

export default function App() {
  const [activeRoute, setActiveRoute] = useState(null)
  const [customRoute, setCustomRoute] = useState(null)
  const [layers, setLayers] = useState({ beltline: true, greenways: true, backroads: true, bikeLanes: true, strava: false })
  const [sidebarView, setSidebarView] = useState('routes') // 'routes' | 'panel' | 'civic'
  const [routeMode, setRouteMode] = useState('browse')
  const [pins, setPins] = useState([])

  // Civic state
  const [civicIssues, setCivicIssues] = useState([])
  const [civicLoading, setCivicLoading] = useState(false)
  const [myVotes, setMyVotes] = useState(new Set())

  // Restore from URL
  useEffect(() => {
    const restored = decodeRouteFromUrl()
    if (restored?.type === 'curated') {
      const found = curatedRoutes.features.find(f => f.properties.id === restored.id)
      if (found) { setActiveRoute(found); setSidebarView('panel') }
    } else if (restored?.type === 'custom') {
      setPins([restored.start, restored.end]); setRouteMode('custom')
    }
  }, [])

  // Load civic data when civic tab is first opened
  async function loadCivicData() {
    if (civicIssues.length > 0) return
    setCivicLoading(true)
    try {
      const issues = await fetchAllCivicIssues()
      setCivicIssues(issues)
      const ids = issues.filter(i => !i.id.startsWith('scf_') && !i.id.startsWith('reddit_')).map(i => i.id)
      if (ids.length) {
        const votes = await getMyVotes(ids)
        setMyVotes(votes)
      }
    } catch (e) {
      console.error('Civic load failed:', e)
    }
    setCivicLoading(false)
  }

  function handleSelectRoute(route) {
    setActiveRoute(route); setCustomRoute(null)
    setSidebarView('panel')
    encodeRouteToUrl({ type: 'curated', id: route.properties.id })
  }

  function handleCustomRouteReady(routeData) {
    setCustomRoute(routeData); setActiveRoute(null)
    setSidebarView('panel')
    encodeRouteToUrl({ type: 'custom', start: routeData.start, end: routeData.end })
  }

  function handleBack() {
    setSidebarView('routes'); setActiveRoute(null); setCustomRoute(null)
    setPins([]); setRouteMode('browse'); encodeRouteToUrl(null)
  }

  function handleVote(issueId) {
    setCivicIssues(prev => prev.map(i =>
      i.id === issueId ? { ...i, vote_count: (i.vote_count || 0) + 1 } : i
    ))
    setMyVotes(prev => new Set([...prev, issueId]))
  }

  function openCivic() {
    setSidebarView('civic')
    loadCivicData()
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="logo-mark">🚲</div>
          <div className="logo-text">
            <span className="logo-title">VELO ATL</span>
            <span className="logo-sub">Unbeaten Paths</span>
          </div>
        </div>

        {/* Top-level nav */}
        <div className="nav-tabs">
          <button
            className={`nav-tab ${sidebarView !== 'civic' ? 'active' : ''}`}
            onClick={() => { if (sidebarView === 'civic') setSidebarView('routes') }}
          >
            EXPLORE
          </button>
          <button
            className={`nav-tab ${sidebarView === 'civic' ? 'active' : ''}`}
            style={sidebarView === 'civic' ? { color: '#ff6b6b', borderBottomColor: '#ff6b6b' } : {}}
            onClick={openCivic}
          >
            CITY ISSUES
          </button>
        </div>

        {/* Explore mode */}
        {sidebarView !== 'civic' && sidebarView === 'routes' && (
          <>
            <div className="mode-toggle">
              <button className={routeMode === 'browse' ? 'active' : ''} onClick={() => { setRouteMode('browse'); setPins([]) }}>
                Curated
              </button>
              <button className={routeMode === 'custom' ? 'active' : ''} onClick={() => setRouteMode('custom')}>
                Custom A→B
              </button>
            </div>

            {routeMode === 'browse' && (
              <CuratedRoutes routes={curatedRoutes.features} onSelect={handleSelectRoute} />
            )}

            {routeMode === 'custom' && (
              <div className="custom-instructions">
                <p>Click the map to drop <strong>Start</strong> pin, then <strong>End</strong> pin.</p>
                {pins.length === 1 && <p className="hint">Now click destination.</p>}
                {pins.length === 2 && <p className="hint">Calculating scenic route…</p>}
                {pins.length > 0 && <button className="btn-clear" onClick={() => setPins([])}>Clear pins</button>}
              </div>
            )}

            <LayerToggle layers={layers} onToggle={key => setLayers(prev => ({ ...prev, [key]: !prev[key] }))} />
          </>
        )}

        {sidebarView === 'panel' && (
          <RoutePanel route={activeRoute || customRoute} onBack={handleBack} />
        )}

        {/* Civic mode */}
        {sidebarView === 'civic' && (
          <IssuePanel
            issues={civicIssues}
            loading={civicLoading}
            myVotes={myVotes}
            onVote={handleVote}
          />
        )}
      </aside>

      <main className="map-container">
        <Map
          layers={layers}
          activeRoute={activeRoute}
          customRoute={customRoute}
          routeMode={routeMode}
          pins={pins}
          onPinsChange={setPins}
          onCustomRouteReady={handleCustomRouteReady}
          civicIssues={sidebarView === 'civic' ? civicIssues : []}
        />
      </main>
    </div>
  )
}
