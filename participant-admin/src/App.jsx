import React, { useState } from "react"
import Dashboard from "./pages/Dashboard"
import Participants from "./pages/Participants"

export default function App() {
  const [view, setView] = useState("dashboard")
  const [firebaseTrials, setFirebaseTrials] = useState([])
  const [importedTrials, setImportedTrials] = useState([])

  const combinedTrials = [...firebaseTrials, ...importedTrials]

  return (
    <div>
      <nav className="nav">
        <div className="brand">Participant Admin</div>
        <div className="spacer" />
        <button onClick={() => setView("dashboard")}>Dashboard</button>
        <button onClick={() => setView("participants")}>Participants</button>
      </nav>
      {view === "dashboard" && (
        <Dashboard
          setFirebaseTrials={setFirebaseTrials}
          importedTrials={importedTrials}
        />
      )}
      {view === "participants" && (
        <Participants
          trials={combinedTrials}
          setImportedTrials={setImportedTrials}
        />
      )}
    </div>
  )
}
