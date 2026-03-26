// Basic filters
export function filterByParticipants(trials, selected) {
  if (!selected || selected.length === 0) return trials
  const set = new Set(selected)
  return trials.filter(t => set.has(t.participant))
}

export function filterT1Correct(trials) {
  return trials.filter(t => Number(t.t1_correct) === 1)
}

// Phase helpers
export function filterByPhasePrefix(trials, phasePrefix) {
  if (!phasePrefix) return trials
  return trials.filter(t => typeof t.phase === 'string' && t.phase.startsWith(phasePrefix))
}

// Generic grouping helpers
export function groupBy(trials, keyFn) {
  const m = new Map()
  for (const t of trials) {
    const k = keyFn(t)
    if (!m.has(k)) m.set(k, [])
    m.get(k).push(t)
  }
  return m
}

export function groupByTrialType(trials) {
  const g = { expected: [], early: [], late: [] }
  for (const t of trials) {
    if (t.trial_type === 'expected') g.expected.push(t)
    else if (t.trial_type === 'early') g.early.push(t)
    else if (t.trial_type === 'late') g.late.push(t)
  }
  return g
}

// Mean helpers
export function meanField(trials, field) {
  if (!trials.length) return { mean: 0, n: 0 }
  const n = trials.length
  const sum = trials.reduce((acc, t) => acc + Number(t[field] || 0), 0)
  return { mean: sum / n, n }
}

export function meanWhere(trials, field, predicate) {
  const subset = trials.filter(predicate)
  return meanField(subset, field)
}

export function meanT2Correct(trials) {
  return meanField(trials, 't2_correct')
}

// A1: mean(T2_correct | T1_correct, expected) vs mean(T2_correct | T1_correct, early∪late)
export function computeA1(t1c) {
  const groups = groupByTrialType(t1c)
  const expected = meanT2Correct(groups.expected)
  const violations = meanT2Correct([...groups.early, ...groups.late])
  return { expected, violations }
}

// A2: mean(T2_correct | T1_correct, early) vs mean(T2_correct | T1_correct, late)
export function computeA2(t1c) {
  const groups = groupByTrialType(t1c)
  const early = meanT2Correct(groups.early)
  const late = meanT2Correct(groups.late)
  return { early, late }
}

// New summary and breakdown computations
export function computeSummary(trials) {
  // core rates
  const order = meanField(trials, 'order')
  const t1_seen = meanField(trials, 't1_seen')
  const t2_seen = meanField(trials, 't2_seen')
  const t1_correct = meanField(trials, 't1_correct')
  const t2_correct = meanField(trials, 't2_correct')

  // conditional measures
  const t2_given_t1 = meanWhere(trials, 't2_correct', t => Number(t.t1_correct) === 1)
  const t2_seen_given_t1_seen = meanWhere(trials, 't2_seen', t => Number(t.t1_seen) === 1)

  return {
    order,
    t1_seen,
    t2_seen,
    t1_correct,
    t2_correct,
    t2_given_t1,
    t2_seen_given_t1_seen,
  }
}

export function computeByTrialType(trials) {
  const groups = groupBy(trials, t => t.trial_type || 'unknown')
  const out = []
  for (const [trial_type, ts] of groups.entries()) {
    out.push({
      trial_type,
      n: ts.length,
      order: meanField(ts, 'order').mean,
      t1_seen: meanField(ts, 't1_seen').mean,
      t2_seen: meanField(ts, 't2_seen').mean,
      t1_correct: meanField(ts, 't1_correct').mean,
      t2_correct: meanField(ts, 't2_correct').mean,
      t2_given_t1: meanWhere(ts, 't2_correct', t => Number(t.t1_correct) === 1).mean,
    })
  }
  return out.sort((a, b) => a.trial_type.localeCompare(b.trial_type))
}

export function computeByTrialTypeLag(trials) {
  const groups = groupBy(trials, t => `${t.trial_type || 'unknown'}|${t.lag}`)
  const out = []
  for (const [key, ts] of groups.entries()) {
    const [trial_type, lagStr] = key.split('|')
    const lag = lagStr === 'undefined' ? null : Number(lagStr)
    out.push({
      trial_type,
      lag,
      n: ts.length,
      order: meanField(ts, 'order').mean,
      t1_seen: meanField(ts, 't1_seen').mean,
      t2_seen: meanField(ts, 't2_seen').mean,
      t1_correct: meanField(ts, 't1_correct').mean,
      t2_correct: meanField(ts, 't2_correct').mean,
    })
  }
  // sort by trial_type then numeric lag
  return out.sort((a, b) => {
    const t = a.trial_type.localeCompare(b.trial_type)
    if (t !== 0) return t
    return (a.lag ?? 0) - (b.lag ?? 0)
  })
}

export function computeViolationsByOnsetLag(trials) {
  const violations = trials.filter(
    t => t.trial_type === 'early' || t.trial_type === 'late'
  )
  const groups = groupBy(violations, t => `${t.trial_type}|${t.t1_onset_ms}|${t.lag}`)
  const out = []
  for (const [key, ts] of groups.entries()) {
    const [trial_type, onsetStr, lagStr] = key.split('|')
    const onset = onsetStr === 'undefined' ? null : Number(onsetStr)
    const lag = lagStr === 'undefined' ? null : Number(lagStr)
    out.push({
      trial_type,
      onset,
      lag,
      n: ts.length,
      order: meanField(ts, 'order').mean,
      t1_seen: meanField(ts, 't1_seen').mean,
      t2_seen: meanField(ts, 't2_seen').mean,
      t1_correct: meanField(ts, 't1_correct').mean,
      t2_correct: meanField(ts, 't2_correct').mean,
    })
  }
  return out.sort((a, b) => {
    const t = a.trial_type.localeCompare(b.trial_type)
    if (t !== 0) return t
    const o = (a.onset ?? 0) - (b.onset ?? 0)
    if (o !== 0) return o
    return (a.lag ?? 0) - (b.lag ?? 0)
  })
}

