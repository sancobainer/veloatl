import { useState } from 'react'
import { CATEGORIES } from '../lib/civicData'
import { voteOnIssue } from '../lib/supabase'

export default function IssuePanel({ issues, loading, myVotes, onVote }) {
  const [selected, setSelected] = useState(null)
  const [filter, setFilter] = useState('all')
  const [voted, setVoted] = useState({}) // local optimistic state

  const categories = ['all', ...Object.keys(CATEGORIES)]

  const filtered = filter === 'all'
    ? issues
    : issues.filter(i => i.category === filter)

  const sorted = [...filtered].sort((a, b) => (b.vote_count || 0) - (a.vote_count || 0))

  async function handleVote(issue) {
    if (voted[issue.id] || myVotes?.has(issue.id)) return
    const result = await voteOnIssue(issue.id)
    if (!result.alreadyVoted) {
      setVoted(prev => ({ ...prev, [issue.id]: true }))
      onVote?.(issue.id)
    }
  }

  if (selected) {
    const cat = CATEGORIES[selected.category] || CATEGORIES.other
    const hasVoted = voted[selected.id] || myVotes?.has(selected.id)
    const isSupabase = !selected.id.startsWith('scf_') && !selected.id.startsWith('reddit_')

    return (
      <div className="issue-detail">
        <button className="back-btn" onClick={() => setSelected(null)}>← ISSUES</button>

        <div className="issue-detail-header">
          <span className="issue-cat-badge" style={{ color: cat.color, borderColor: `${cat.color}44` }}>
            {cat.icon} {cat.label.toUpperCase()}
          </span>
          <span className="issue-source-badge">{selected.source}</span>
        </div>

        <h2 className="issue-detail-title">{selected.title}</h2>

        {selected.description && (
          <p className="issue-detail-desc">{selected.description}</p>
        )}

        <div className="issue-vote-block">
          <div className="issue-vote-count">
            <span className="vote-number" style={{ color: cat.color }}>{(selected.vote_count || 0) + (voted[selected.id] ? 1 : 0)}</span>
            <span className="vote-label">SIGNATURES</span>
          </div>
          <button
            className={`vote-btn ${hasVoted ? 'voted' : ''}`}
            style={hasVoted ? {} : { borderColor: cat.color, color: cat.color }}
            onClick={() => handleVote(selected)}
            disabled={hasVoted || !isSupabase}
          >
            {hasVoted ? '✦ SIGNED' : isSupabase ? '+ SIGN PETITION' : '↑ UPVOTED ON 311'}
          </button>
        </div>

        {selected.external_url && (
          <a className="issue-ext-link" href={selected.external_url} target="_blank" rel="noreferrer">
            VIEW ORIGINAL ↗
          </a>
        )}

        <div className="issue-meta">
          <span>📍 {selected.lat.toFixed(4)}, {selected.lng.toFixed(4)}</span>
          {selected.created_at && (
            <span>{new Date(selected.created_at).toLocaleDateString()}</span>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="issue-panel">
      <p className="section-label">City Issues · {filtered.length} open</p>

      {/* Category filter pills */}
      <div className="issue-filter-bar">
        {categories.map(cat => {
          const c = CATEGORIES[cat]
          return (
            <button
              key={cat}
              className={`filter-pill ${filter === cat ? 'active' : ''}`}
              style={filter === cat && c ? { borderColor: c.color, color: c.color } : {}}
              onClick={() => setFilter(cat)}
            >
              {c ? `${c.icon}` : '⬡'} {c?.label || 'ALL'}
            </button>
          )
        })}
      </div>

      {loading && (
        <div className="civic-loading">
          <span className="loading-dot" />
          <span>Fetching city data…</span>
        </div>
      )}

      <div className="issue-list">
        {sorted.map(issue => {
          const cat = CATEGORIES[issue.category] || CATEGORIES.other
          const hasVoted = voted[issue.id] || myVotes?.has(issue.id)
          return (
            <button key={issue.id} className="issue-card" onClick={() => setSelected(issue)}>
              <div className="issue-card-top">
                <span className="issue-icon" style={{ color: cat.color }}>{cat.icon}</span>
                <span className="issue-card-title">{issue.title}</span>
              </div>
              <div className="issue-card-bottom">
                <span className="issue-card-source">{issue.source}</span>
                <span className="issue-card-votes" style={{ color: hasVoted ? cat.color : undefined }}>
                  {hasVoted ? '✦ ' : ''}{(issue.vote_count || 0) + (voted[issue.id] ? 1 : 0)} votes
                </span>
              </div>
            </button>
          )
        })}

        {!loading && sorted.length === 0 && (
          <div className="issue-empty">No issues found for this category.</div>
        )}
      </div>
    </div>
  )
}
