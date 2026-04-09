import { createClient } from '@supabase/supabase-js'

const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL || ''
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY || ''

export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY)

// Generate or retrieve a stable anonymous device fingerprint
function getDeviceId() {
  let id = localStorage.getItem('velo_device_id')
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem('velo_device_id', id)
  }
  return id
}

/**
 * Fetch all civic issues from our Supabase table
 */
export async function fetchSupabaseIssues() {
  const { data, error } = await supabase
    .from('issues')
    .select('*')
    .order('vote_count', { ascending: false })
  if (error) throw error
  return data || []
}

/**
 * Vote on an issue (once per device). Returns updated vote count.
 */
export async function voteOnIssue(issueId) {
  const deviceId = getDeviceId()

  // Check if already voted
  const { data: existing } = await supabase
    .from('votes')
    .select('id')
    .eq('issue_id', issueId)
    .eq('device_id', deviceId)
    .maybeSingle()

  if (existing) return { alreadyVoted: true }

  // Cast vote
  await supabase.from('votes').insert({ issue_id: issueId, device_id: deviceId })

  // Increment count
  await supabase.rpc('increment_vote', { row_id: issueId })

  const { data } = await supabase
    .from('issues')
    .select('vote_count')
    .eq('id', issueId)
    .single()

  return { alreadyVoted: false, newCount: data?.vote_count }
}

/**
 * Check which issues this device has already voted on
 */
export async function getMyVotes(issueIds) {
  const deviceId = getDeviceId()
  const { data } = await supabase
    .from('votes')
    .select('issue_id')
    .eq('device_id', deviceId)
    .in('issue_id', issueIds)
  return new Set((data || []).map(v => v.issue_id))
}
