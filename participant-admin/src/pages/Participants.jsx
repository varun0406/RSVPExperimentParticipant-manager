import React, { useState, useEffect } from 'react'

function toCsvValue(value) {
  if (value === null || value === undefined) return ''
  const str = String(value)
  if (/[",\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`
  }
  return str
}

function downloadCsv(filename, rows) {
  const csv = rows.map(row => row.map(toCsvValue).join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', filename)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export default function Participants({ trials, setImportedTrials }) {
  const [localTrials, setLocalTrials] = useState(trials)
  const [newParticipantId, setNewParticipantId] = useState('')

  // Keep local view in sync when upstream trials change
  useEffect(() => {
    setLocalTrials(trials)
  }, [trials])

  const byP = new Map()
  for (const t of localTrials) {
    if (!byP.has(t.participant)) byP.set(t.participant, [])
    byP.get(t.participant).push(t)
  }

  const headers = [
    'participant',
    'trial_num',
    'phase',
    'trial_type',
    'block',
    't1_onset_ms',
    'lag',
    't1_val',
    't2_val',
    'response',
    't1_correct',
    't2_correct',
    'rt',
    'order',
    't1_seen',
    't2_seen',
    'timestamp',
  ]

  const rows = [...byP.entries()].map(([p, ts]) => {
    const training = ts.filter(
      t => typeof t.phase === 'string' && t.phase.startsWith('training')
    ).length
    const main = ts.filter(
      t => typeof t.phase === 'string' && t.phase.startsWith('main')
    ).length
    return {
      participant: p,
      trials: ts.length,
      training,
      main,
      last: ts.reduce(
        (acc, t) => (t.timestamp && String(t.timestamp) > acc ? String(t.timestamp) : acc),
        ''
      ),
      trialsList: ts.slice().sort((a, b) => (a.trial_num || 0) - (b.trial_num || 0)),
    }
  })

  rows.sort((a, b) => a.participant.localeCompare(b.participant))

  const totalParticipants = rows.length
  const totalTrials = rows.reduce((acc, r) => acc + r.trials, 0)
  const totalTraining = rows.reduce((acc, r) => acc + r.training, 0)
  const totalMain = rows.reduce((acc, r) => acc + r.main, 0)

  const parseCsv = (text, forcedParticipantId) => {
    const lines = text.split(/\r?\n/).filter(l => l.trim().length > 0)
    if (lines.length < 2) return []

    const parseLine = (line) => {
      const cells = []
      let current = ''
      let inQuotes = false
      for (let i = 0; i < line.length; i++) {
        const ch = line[i]
        if (ch === '"') {
          if (inQuotes && line[i + 1] === '"') {
            current += '"'
            i++
          } else {
            inQuotes = !inQuotes
          }
        } else if (ch === ',' && !inQuotes) {
          cells.push(current)
          current = ''
        } else {
          current += ch
        }
      }
      cells.push(current)
      return cells
    }

    const headerCells = parseLine(lines[0]).map(h => h.trim().replace(/^"|"$/g, ''))
    const idx = (names) => {
      for (const name of names) {
        const i = headerCells.findIndex(h => h.toLowerCase() === name.toLowerCase())
        if (i !== -1) return i
      }
      return -1
    }

    const col = {
      participant: idx(['participant', 'participant name']),
      trial_num: idx(['trial_num', 'trial number', 'trial']),
      phase: idx(['phase']),
      trial_type: idx(['trial_type', 'trial type']),
      block: idx(['block', 'block number']),
      t1_onset_ms: idx(['t1_onset_ms', 't1 onset (ms)', 't1 onset ms']),
      lag: idx(['lag']),
      t1_val: idx(['t1_val', 't1 value']),
      t2_val: idx(['t2_val', 't2 value']),
      response: idx(['response']),
      t1_correct: idx(['t1_correct', 't1 correct']),
      t2_correct: idx(['t2_correct', 't2 correct']),
      rt: idx(['rt']),
      order: idx(['order']),
      t1_seen: idx(['t1_seen']),
      t2_seen: idx(['t2_seen']),
      timestamp: idx(['timestamp']),
    }

    const toNumber = (s) => {
      const v = Number(s)
      return Number.isNaN(v) ? null : v
    }

    const getCell = (cells, index) =>
      index >= 0 && index < cells.length ? cells[index].replace(/^"|"$/g, '') : ''

    const parsed = []
    for (let li = 1; li < lines.length; li++) {
      const rawCells = parseLine(lines[li])
      if (rawCells.length === 1 && rawCells[0].trim() === '') continue

      const participant =
        forcedParticipantId ||
        getCell(rawCells, col.participant) ||
        'csv_import'

      const trial_num = toNumber(getCell(rawCells, col.trial_num)) ?? li
      const phase = getCell(rawCells, col.phase) || 'main_expected'
      const trial_type = getCell(rawCells, col.trial_type) || 'expected'
      const block = getCell(rawCells, col.block) || ''

      parsed.push({
        participant,
        trial_num,
        phase,
        trial_type,
        block,
        t1_onset_ms: toNumber(getCell(rawCells, col.t1_onset_ms)),
        lag: toNumber(getCell(rawCells, col.lag)),
        t1_val: getCell(rawCells, col.t1_val),
        t2_val: getCell(rawCells, col.t2_val),
        response: getCell(rawCells, col.response),
        t1_correct: toNumber(getCell(rawCells, col.t1_correct)) ?? 0,
        t2_correct: toNumber(getCell(rawCells, col.t2_correct)) ?? 0,
        rt: getCell(rawCells, col.rt),
        order: toNumber(getCell(rawCells, col.order)) ?? 0,
        t1_seen: toNumber(getCell(rawCells, col.t1_seen)) ?? 0,
        t2_seen: toNumber(getCell(rawCells, col.t2_seen)) ?? 0,
        timestamp: getCell(rawCells, col.timestamp),
      })
    }

    return parsed
  }

  const handleImportForParticipant = (event) => {
    const fileInput = event.target
    const file = fileInput.files && fileInput.files[0]
    const pid = newParticipantId.trim()
    if (!file || !pid) {
      fileInput.value = ''
      return
    }

    const reader = new FileReader()
    reader.onload = (ev) => {
      const text = String(ev.target?.result || '')
      const parsed = parseCsv(text, pid)
      if (parsed.length) {
        setImportedTrials && setImportedTrials(prev => [...prev, ...parsed])
      }
      fileInput.value = ''
    }
    reader.readAsText(file, 'utf-8')
  }

  const handleDownloadParticipant = (row) => {
    const dataRows = row.trialsList.map(t => [
      t.participant,
      t.trial_num,
      t.phase,
      t.trial_type,
      t.block,
      t.t1_onset_ms,
      t.lag,
      t.t1_val,
      t.t2_val,
      t.response,
      t.t1_correct,
      t.t2_correct,
      t.rt,
      t.order,
      t.t1_seen,
      t.t2_seen,
      t.timestamp,
    ])
    downloadCsv(`RSVP_${row.participant}.csv`, [headers, ...dataRows])
  }

  const handleDownloadAll = () => {
    const allTrials = rows.flatMap(r => r.trialsList)
    if (allTrials.length === 0) return
    const dataRows = allTrials.map(t => [
      t.participant,
      t.trial_num,
      t.phase,
      t.trial_type,
      t.block,
      t.t1_onset_ms,
      t.lag,
      t.t1_val,
      t.t2_val,
      t.response,
      t.t1_correct,
      t.t2_correct,
      t.rt,
      t.order,
      t.t1_seen,
      t.t2_seen,
      t.timestamp,
    ])
    downloadCsv('RSVP_all_participants.csv', [headers, ...dataRows])
  }

  return (
    <div className="card">
      <div className="row">
        <h3>Participants</h3>
        <div className="spacer" />
        <label>
          <span style={{ marginRight: 8 }}>Import CSV for new participant:</span>
          <input
            type="text"
            placeholder="participant id"
            value={newParticipantId}
            onChange={(e) => setNewParticipantId(e.target.value)}
            style={{ marginRight: 8 }}
          />
          <input
            type="file"
            accept=".csv,text/csv"
            style={{ marginLeft: 8 }}
            onChange={handleImportForParticipant}
          />
        </label>
        <button onClick={handleDownloadAll} disabled={totalTrials === 0}>
          Download All as CSV
        </button>
      </div>
      <table className="table">
        <thead>
          <tr>
            <th>Participant</th>
            <th>Total Trials</th>
            <th>Training Trials</th>
            <th>Main Trials</th>
            <th>Last Timestamp</th>
            <th>Export</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(r => (
            <tr key={r.participant}>
              <td>{r.participant}</td>
              <td>{r.trials}</td>
              <td>{r.training}</td>
              <td>{r.main}</td>
              <td>{r.last || '-'}</td>
              <td>
                <button onClick={() => handleDownloadParticipant(r)} disabled={r.trials === 0}>
                  Download CSV
                </button>
              </td>
            </tr>
          ))}
          <tr>
            <td><strong>Total ({totalParticipants} participants)</strong></td>
            <td><strong>{totalTrials}</strong></td>
            <td><strong>{totalTraining}</strong></td>
            <td><strong>{totalMain}</strong></td>
            <td />
            <td />
          </tr>
        </tbody>
      </table>
    </div>
  )
}

