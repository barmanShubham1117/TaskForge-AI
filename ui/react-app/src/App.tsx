import AppShell from './layouts/AppShell'
import { WorkspaceProvider } from './context/WorkspaceContext'

function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <WorkspaceProvider>
        <AppShell />
      </WorkspaceProvider>
    </div>
  )
}

export default App
