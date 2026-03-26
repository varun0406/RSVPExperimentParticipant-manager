import { db } from './firebase'
import { ref, get, child } from 'firebase/database'

export async function listParticipants() {
  const snap = await get(ref(db, 'results'))
  if (!snap.exists()) return []
  return Object.keys(snap.val() || {})
}

function computeDerivedScoringFields(base) {
  const resp = (base.response ?? '').toString()
  const t1Val = base.t1_val != null ? base.t1_val.toString() : ''
  const t2Val = base.t2_val != null ? base.t2_val.toString() : ''

  const t1Correct = Number(base.t1_correct ?? 0)
  const t2Correct = Number(base.t2_correct ?? 0)

  // Order: 1 if correct sequence (both T1 and T2 correct), else 0
  const order = t1Correct === 1 && t2Correct === 1 ? 1 : 0

  // T1_seen: 1 if T1 value is present anywhere in the response
  const t1_seen = t1Val && resp.includes(t1Val) ? 1 : 0

  // T2_seen: 1 if T2 value is present anywhere in the response
  const t2_seen = t2Val && resp.includes(t2Val) ? 1 : 0

  return {
    ...base,
    order,
    t1_seen,
    t2_seen,
  }
}

export async function getTrialsForParticipants(participantIds) {
  const rootRef = ref(db)
  const out = []
  for (const pid of participantIds) {
    const snap = await get(child(rootRef, `results/${pid}`))
    if (!snap.exists()) continue
    const trialsObj = snap.val()
    for (const key of Object.keys(trialsObj)) {
      const t = trialsObj[key]
      const base = {
        participant: pid,
        trial_num: Number(t.trial_num ?? key),
        phase: t.phase,
        trial_type: t.trial_type,
        block: t.block,
        t1_onset_ms: t.t1_onset_ms ?? t.T1_onset ?? t.onset,
        lag: typeof t.lag === 'string' ? Number(t.lag) : t.lag,
        t1_val: t.t1_val ?? t.T1_val,
        t2_val: t.t2_val ?? t.T2_val,
        response: t.response ?? t.Response,
        t1_correct: Number(t.t1_correct ?? t.T1_correct ?? 0),
        t2_correct: Number(t.t2_correct ?? t.T2_correct ?? 0),
        rt: t.rt ?? t.RT,
        timestamp: t.timestamp ?? t.Timestamp,
      }

      // Attach derived scoring fields so analysis can use:
      // - order
      // - t1_seen
      // - t2_seen
      out.push(computeDerivedScoringFields(base))
    }
  }
  // sort by participant then trial_num
  out.sort((a, b) => a.participant.localeCompare(b.participant) || a.trial_num - b.trial_num)
  return out
}


