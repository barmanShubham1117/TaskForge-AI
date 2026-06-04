import AppShell from './layouts/AppShell'
import { WorkspaceProvider } from './context/WorkspaceContext'
import { TooltipProvider } from './components/ui/tooltip'

function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <WorkspaceProvider>
        <TooltipProvider>
          <AppShell />
        </TooltipProvider>
      </WorkspaceProvider>
    </div>
  )
}

export default App
