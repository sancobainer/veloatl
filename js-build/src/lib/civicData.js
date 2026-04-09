import { fetchSupabaseIssues } from './supabase'

const CACHE_TTL = 30 * 60 * 1000 // 30 min

function cacheGet(key) {
  try {
    const raw = localStorage.getItem(key)
    if (!raw) return null
    const { ts, data } = JSON.parse(raw)
    if (Date.now() - ts > CACHE_TTL) { localStorage.removeItem(key); return null }
    return data
  } catch { return null }
}
function cacheSet(key, data) {
  try { localStorage.setItem(key, JSON.stringify({ ts: Date.now(), data })) } catch {}
}

// ── SeeClickFix ────────────────────────────────────────────────────────────
const SCF_URL = 'https://seeclickfix.com/api/v2/issues'
const SCF_PARAMS = new URLSearchParams({
  place_url: 'atlanta',
  per_page: '100',
  status: 'open',
})

const SCF_CATEGORY_MAP = {
  'Pothole': 'pothole',
  'Street Light': 'visibility',
  'Traffic Signal': 'traffic_light',
  'Bike Lane': 'bike_lane',
  'Sidewalk': 'pedestrian',
  'Sign': 'signage',
  'Crosswalk': 'pedestrian',
  'Street Marking': 'signage',
}

function mapSCFCategory(summary = '') {
  for (const [keyword, cat] of Object.entries(SCF_CATEGORY_MAP)) {
    if (summary.toLowerCase().includes(keyword.toLowerCase())) return cat
  }
  return 'other'
}

export async function fetchSeeClickFixIssues() {
  const cached = cacheGet('scf_issues')
  if (cached) return cached

  try {
    const res = await fetch(`${SCF_URL}?${SCF_PARAMS}`)
    if (!res.ok) throw new Error(`SCF ${res.status}`)
    const data = await res.json()

    const issues = (data.issues || [])
      .filter(i => i.lat && i.lng)
      .map(i => ({
        id: `scf_${i.id}`,
        source: 'seeclickfix',
        external_url: i.html_url,
        title: i.summary,
        description: i.description,
        category: mapSCFCategory(i.summary),
        lat: parseFloat(i.lat),
        lng: parseFloat(i.lng),
        vote_count: i.rating || 0,
        created_at: i.created_at,
      }))

    cacheSet('scf_issues', issues)
    return issues
  } catch (e) {
    console.warn('SeeClickFix fetch failed:', e)
    return []
  }
}

// ── Reddit ─────────────────────────────────────────────────────────────────
const REDDIT_QUERIES = [
  'pothole atlanta',
  'bike lane atlanta',
  'sidewalk broken atlanta',
  'street light out atlanta',
  'crosswalk dangerous atlanta',
  'traffic light atlanta',
]

const STREET_PATTERN = /\b([\w\s]+ (st|ave|blvd|rd|dr|ln|way|pkwy|hwy|pl|ct|terr?|trail)\b[.,]?\s*(nw|ne|sw|se)?)/gi

async function geocodeStreet(streetMention) {
  try {
    const q = encodeURIComponent(`${streetMention}, Atlanta, GA`)
    const res = await fetch(`https://nominatim.openstreetmap.org/search?q=${q}&format=json&limit=1`, {
      headers: { 'Accept-Language': 'en' }
    })
    const data = await res.json()
    if (data[0]) return { lat: parseFloat(data[0].lat), lng: parseFloat(data[0].lon) }
  } catch {}
  return null
}

function extractStreetMentions(text = '') {
  const matches = text.match(STREET_PATTERN) || []
  return [...new Set(matches.map(m => m.trim()))]
}

function guessCategory(text = '') {
  const t = text.toLowerCase()
  if (t.includes('pothole') || t.includes('cracked') || t.includes('broken road')) return 'pothole'
  if (t.includes('bike lane') || t.includes('bicycle lane') || t.includes('cycling')) return 'bike_lane'
  if (t.includes('sidewalk') || t.includes('pedestrian') || t.includes('crosswalk')) return 'pedestrian'
  if (t.includes('street light') || t.includes('dark street') || t.includes('visibility')) return 'visibility'
  if (t.includes('traffic light') || t.includes('signal') || t.includes('light timing')) return 'traffic_light'
  if (t.includes('sign') || t.includes('marking')) return 'signage'
  return 'other'
}

export async function fetchRedditIssues() {
  const cached = cacheGet('reddit_civic_issues')
  if (cached) return cached

  const issues = []

  try {
    // Only fetch one query to avoid rate limits
    const query = encodeURIComponent('pothole OR "bike lane" OR sidewalk OR "street light" OR crosswalk')
    const res = await fetch(
      `https://www.reddit.com/r/atlanta+bikeatlanta/search.json?q=${query}&sort=new&limit=25&t=month&restrict_sr=1`,
      { headers: { 'Accept': 'application/json' } }
    )
    if (!res.ok) throw new Error(`Reddit ${res.status}`)
    const data = await res.json()

    const posts = data?.data?.children || []

    // Process up to 8 posts with geocodable street mentions
    let processed = 0
    for (const post of posts) {
      if (processed >= 8) break
      const { title, selftext, permalink, url, score } = post.data
      const fullText = `${title} ${selftext}`
      const streets = extractStreetMentions(fullText)
      if (!streets.length) continue

      const coords = await geocodeStreet(streets[0])
      if (!coords) continue

      // Small delay to be kind to Nominatim
      await new Promise(r => setTimeout(r, 500))

      issues.push({
        id: `reddit_${post.data.id}`,
        source: 'reddit',
        external_url: `https://reddit.com${permalink}`,
        title: title.slice(0, 100),
        description: selftext.slice(0, 300) || '(No description)',
        category: guessCategory(fullText),
        lat: coords.lat,
        lng: coords.lng,
        vote_count: score,
        created_at: new Date(post.data.created_utc * 1000).toISOString(),
      })
      processed++
    }
  } catch (e) {
    console.warn('Reddit fetch failed:', e)
  }

  cacheSet('reddit_civic_issues', issues)
  return issues
}

// ── Merge all sources ──────────────────────────────────────────────────────
export async function fetchAllCivicIssues() {
  const [scf, reddit, supabaseIssues] = await Promise.allSettled([
    fetchSeeClickFixIssues(),
    fetchRedditIssues(),
    fetchSupabaseIssues().catch(() => []),
  ])

  return [
    ...(scf.status === 'fulfilled' ? scf.value : []),
    ...(reddit.status === 'fulfilled' ? reddit.value : []),
    ...(supabaseIssues.status === 'fulfilled' ? supabaseIssues.value : []),
  ]
}

// ── Issue category config ──────────────────────────────────────────────────
export const CATEGORIES = {
  bike_lane:     { label: 'Bike Lane',      icon: '🚲', color: '#00ff88' },
  pothole:       { label: 'Pothole',         icon: '⚠️', color: '#ff6b6b' },
  pedestrian:    { label: 'Pedestrian',      icon: '🚶', color: '#00d4ff' },
  signage:       { label: 'Signage',         icon: '🪧', color: '#ffb700' },
  visibility:    { label: 'Visibility',      icon: '💡', color: '#c084fc' },
  traffic_light: { label: 'Traffic Light',   icon: '🚦', color: '#fb923c' },
  other:         { label: 'Other',           icon: '📍', color: '#8aab98' },
}
