import { Bot, Download, Users } from 'lucide-react'
import { useWorkspace } from '../hooks/useWorkspace'
import { Tooltip, TooltipContent, TooltipTrigger } from '../components/ui/tooltip'

interface TopBarProps {
  onManageEmployees: () => void
  onExportTrello: () => void
}

export default function TopBar({ onExportTrello, onManageEmployees }: TopBarProps) {
  const { workflow, workspace } = useWorkspace()
  const exportDisabled = !workspace || workflow.status === 'connecting' || workflow.status === 'streaming' || workflow.status === 'hydrating'
  const exportTooltip = workspace ? 'Export current workspace to Trello' : 'Generate or load a workspace before export'

  return (
    <header className="sticky top-0 z-40 flex h-16 items-center justify-between gap-4 border-b border-slate-800 bg-slate-950/95 px-4 backdrop-blur-xl xl:px-8">
      <div className="flex items-center gap-3 text-slate-100">
        <span className="grid h-10 w-10 place-items-center rounded-2xl bg-slate-900 text-cyan-300 ring-1 ring-slate-700">
          <Bot className="h-5 w-5" />
        </span>
        <div>
          <p className="text-sm text-slate-400">TaskForge AI</p>
          <p className="text-base font-semibold">Workspace Command Center</p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="rounded-full border border-slate-800 bg-slate-900/80 px-4 py-2 text-sm font-medium text-slate-200 shadow-sm shadow-slate-950/40">
          {workflow.status === 'idle' ? 'Planning Ready' : workflow.status}
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900/80 px-4 py-2 text-sm font-semibold text-slate-200 transition hover:border-slate-600"
          type="button"
          onClick={onManageEmployees}
        >
          <Users className="h-4 w-4" />
          Manage Employees
        </button>
        <Tooltip>
          <TooltipTrigger asChild>
            <span className="inline-flex rounded-full">
              <button
                disabled={exportDisabled}
                className="inline-flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900/80 px-4 py-2 text-sm font-semibold text-slate-400 transition hover:border-slate-600 disabled:cursor-not-allowed disabled:opacity-60"
                type="button"
                onClick={onExportTrello}
              >
                <Download className="h-4 w-4" />
                Export
              </button>
            </span>
          </TooltipTrigger>
          <TooltipContent>{exportTooltip}</TooltipContent>
        </Tooltip>
      </div>
    </header>
  )
}
