import React from 'react'

export default function ParticipantSelector({ participants, selected, setSelected }) {
  const toggle = (p) => {
    if (selected.includes(p)) {
      setSelected(selected.filter(x => x !== p))
    } else {
      setSelected([...selected, p])
    }
  }
  const all = () => setSelected(participants.slice())
  const none = () => setSelected([])
  return (
    <div className="card">
      <div className="row">
        <strong>Participants</strong>
        <div className="spacer" />
        <button onClick={all}>Select All</button>
        <button onClick={none}>Clear</button>
      </div>
      <div className="chips">
        {participants.map(p => (
          <button
            key={p}
            className={`chip ${selected.includes(p) ? 'chip-on' : ''}`}
            onClick={() => toggle(p)}
          >
            {p}
          </button>
        ))}
      </div>
    </div>
  )
}


