import React, { useEffect, useState } from 'react'
import { listParticipants, getTrialsForParticipants } from '../api'
import ParticipantSelector from '../components/ParticipantSelector'
import {
  filterByParticipants,
  filterT1Correct,
  filterByPhasePrefix,
  computeA1,
  computeA2,
  computeSummary,
  computeByTrialType,
  computeByTrialTypeLag,
  computeViolationsByOnsetLag,
} from '../analysis'

export default function Dashboard({ setFirebaseTrials, importedTrials }) {
  const [participants, setParticipants] = useState([])
  const [selected, setSelected] = useState([])
  const [trials, setTrials] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [results, setResults] = useState(null)

  useEffect(() => {
    (async () => {
      try {
        const ps = await listParticipants()
        setParticipants(ps)
        setSelected(ps) // default select all
      } catch (e) {
        setError('Failed to list participants')
      }
    })()
  }, [])

  // Whenever importedTrials change, merge their participant IDs into the selector
  useEffect(() => {
    if (!importedTrials || importedTrials.length === 0) return
    const importedIds = Array.from(
      new Set(importedTrials.map(t => t.participant).filter(Boolean)),
    )
    if (importedIds.length === 0) return

    setParticipants(prev => {
      const set = new Set(prev)
      importedIds.forEach(id => set.add(id))
      return Array.from(set).sort()
    })

    setSelected(prev => {
      const set = new Set(prev)
      importedIds.forEach(id => set.add(id))
      return Array.from(set).sort()
    })
  }, [importedTrials])

  const run = async () => {
    setLoading(true); setError(''); setResults(null)
    try {
      const data = await getTrialsForParticipants(selected)
      // Persist raw Firebase trials for export/participants view
      setFirebaseTrials && setFirebaseTrials(data)

      // Combine Firebase trials with any locally imported CSV trials
      const allTrials = [...data, ...(importedTrials || [])]

      setTrials(allTrials)
      const filtered = filterByParticipants(allTrials, selected)

      // Existing A1/A2 analyses (T1-correct only)
      const t1c = filterT1Correct(filtered)
      const A1 = computeA1(t1c)
      const A2 = computeA2(t1c)

      // New analyses
      const training = filterByPhasePrefix(filtered, 'training')
      const main = filterByPhasePrefix(filtered, 'main')

      const trainingSummary = computeSummary(training)
      const mainSummary = computeSummary(main)
      const mainByType = computeByTrialType(main)
      const mainByTypeLag = computeByTrialTypeLag(main)
      const violationsByOnsetLag = computeViolationsByOnsetLag(main)

      setResults({
        A1,
        A2,
        trainingSummary,
        mainSummary,
        mainByType,
        mainByTypeLag,
        violationsByOnsetLag,
      })
    } catch (e) {
      setError('Failed to fetch/compute')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <h2>Analysis Dashboard</h2>
      <ParticipantSelector participants={participants} selected={selected} setSelected={setSelected} />
      <div className="row">
        <button onClick={run} disabled={loading || selected.length === 0}>
          {loading ? 'Computing…' : 'Run Analysis'}
        </button>
      </div>
      {error && <div className="error">{error}</div>}
      {results && (
        <>
          <div className="grid">
            <div className="card">
              <h3>A1: Expected vs Violations (T1 correct only)</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Group</th>
                    <th>Mean T2_correct</th>
                    <th>N</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Expected</td>
                    <td>{results.A1.expected.mean.toFixed(3)}</td>
                    <td>{results.A1.expected.n}</td>
                  </tr>
                  <tr>
                    <td>Violations (Early+Late)</td>
                    <td>{results.A1.violations.mean.toFixed(3)}</td>
                    <td>{results.A1.violations.n}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div className="card">
              <h3>A2: Early vs Late (T1 correct only)</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Group</th>
                    <th>Mean T2_correct</th>
                    <th>N</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Early</td>
                    <td>{results.A2.early.mean.toFixed(3)}</td>
                    <td>{results.A2.early.n}</td>
                  </tr>
                  <tr>
                    <td>Late</td>
                    <td>{results.A2.late.mean.toFixed(3)}</td>
                    <td>{results.A2.late.n}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid">
            <div className="card">
              <h3>Summary: Training vs Main</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Scope</th>
                    <th>N</th>
                    <th>Order</th>
                    <th>T1_seen</th>
                    <th>T2_seen</th>
                    <th>T1_correct</th>
                    <th>T2_correct</th>
                    <th>T2_correct | T1_correct</th>
                    <th>T2_seen | T1_seen</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Training</td>
                    <td>{results.trainingSummary.order.n}</td>
                    <td>{results.trainingSummary.order.mean.toFixed(3)}</td>
                    <td>{results.trainingSummary.t1_seen.mean.toFixed(3)}</td>
                    <td>{results.trainingSummary.t2_seen.mean.toFixed(3)}</td>
                    <td>{results.trainingSummary.t1_correct.mean.toFixed(3)}</td>
                    <td>{results.trainingSummary.t2_correct.mean.toFixed(3)}</td>
                    <td>{results.trainingSummary.t2_given_t1.mean.toFixed(3)}</td>
                    <td>{results.trainingSummary.t2_seen_given_t1_seen.mean.toFixed(3)}</td>
                  </tr>
                  <tr>
                    <td>Main</td>
                    <td>{results.mainSummary.order.n}</td>
                    <td>{results.mainSummary.order.mean.toFixed(3)}</td>
                    <td>{results.mainSummary.t1_seen.mean.toFixed(3)}</td>
                    <td>{results.mainSummary.t2_seen.mean.toFixed(3)}</td>
                    <td>{results.mainSummary.t1_correct.mean.toFixed(3)}</td>
                    <td>{results.mainSummary.t2_correct.mean.toFixed(3)}</td>
                    <td>{results.mainSummary.t2_given_t1.mean.toFixed(3)}</td>
                    <td>{results.mainSummary.t2_seen_given_t1_seen.mean.toFixed(3)}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="card">
              <h3>Main: By Trial Type</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Trial Type</th>
                    <th>N</th>
                    <th>Order</th>
                    <th>T1_seen</th>
                    <th>T2_seen</th>
                    <th>T1_correct</th>
                    <th>T2_correct</th>
                    <th>T2_correct | T1_correct</th>
                  </tr>
                </thead>
                <tbody>
                  {results.mainByType.map(row => (
                    <tr key={row.trial_type}>
                      <td>{row.trial_type}</td>
                      <td>{row.n}</td>
                      <td>{row.order.toFixed(3)}</td>
                      <td>{row.t1_seen.toFixed(3)}</td>
                      <td>{row.t2_seen.toFixed(3)}</td>
                      <td>{row.t1_correct.toFixed(3)}</td>
                      <td>{row.t2_correct.toFixed(3)}</td>
                      <td>{row.t2_given_t1.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid">
            <div className="card">
              <h3>Main: By Trial Type × Lag</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Trial Type</th>
                    <th>Lag</th>
                    <th>N</th>
                    <th>Order</th>
                    <th>T1_seen</th>
                    <th>T2_seen</th>
                    <th>T1_correct</th>
                    <th>T2_correct</th>
                  </tr>
                </thead>
                <tbody>
                  {results.mainByTypeLag.map(row => (
                    <tr key={`${row.trial_type}-${row.lag}`}>
                      <td>{row.trial_type}</td>
                      <td>{row.lag}</td>
                      <td>{row.n}</td>
                      <td>{row.order.toFixed(3)}</td>
                      <td>{row.t1_seen.toFixed(3)}</td>
                      <td>{row.t2_seen.toFixed(3)}</td>
                      <td>{row.t1_correct.toFixed(3)}</td>
                      <td>{row.t2_correct.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="card">
              <h3>Violations: By Onset × Lag</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Trial Type</th>
                    <th>Onset (ms)</th>
                    <th>Lag</th>
                    <th>N</th>
                    <th>Order</th>
                    <th>T1_seen</th>
                    <th>T2_seen</th>
                    <th>T1_correct</th>
                    <th>T2_correct</th>
                  </tr>
                </thead>
                <tbody>
                  {results.violationsByOnsetLag.map(row => (
                    <tr key={`${row.trial_type}-${row.onset}-${row.lag}`}>
                      <td>{row.trial_type}</td>
                      <td>{row.onset}</td>
                      <td>{row.lag}</td>
                      <td>{row.n}</td>
                      <td>{row.order.toFixed(3)}</td>
                      <td>{row.t1_seen.toFixed(3)}</td>
                      <td>{row.t2_seen.toFixed(3)}</td>
                      <td>{row.t1_correct.toFixed(3)}</td>
                      <td>{row.t2_correct.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
      <div className="card">
        <h3>Notes</h3>
        <ul>
          <li>A1/A2 analyses are conditioned on T1_correct == 1.</li>
          <li>Summary and breakdown tables use all selected trials within Training or Main phases.</li>
          <li>Participant selection applies to all analyses.</li>
        </ul>
      </div>
    </div>
  )
}


