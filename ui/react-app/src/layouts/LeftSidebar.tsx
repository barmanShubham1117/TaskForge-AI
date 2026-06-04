import { Plus } from 'lucide-react'
import { useWorkspace } from '../hooks/useWorkspace'

export default function LeftSidebar() {
  const { resetWorkspace, workspace } = useWorkspace()

  return (
    <aside className="hidden h-[calc(100vh-4rem)] min-h-[720px] min-h-0 flex-col rounded-3xl border border-slate-800 bg-slate-950/85 p-4 shadow-xl xl:flex overflow-hidden overflow-y-auto">
      <div className="mb-6">
        <button
          type="button"
          onClick={resetWorkspace}
          className="flex w-full items-center justify-center gap-2 rounded-2xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
        >
          <Plus className="h-4 w-4" />
          New Plan
        </button>
      </div>
      <div className="space-y-3 overflow-y-auto pr-1 scrollbar-hidden">
        <div className="mb-3 px-2 text-xs uppercase tracking-[0.24em] text-slate-500">Current workspace</div>
        {workspace ? (
          <div className="rounded-3xl border border-cyan-500/20 bg-slate-900/80 px-4 py-4">
            <div className="flex items-center justify-between gap-4">
              <p className="font-semibold text-slate-100">{workspace.plan.project_name}</p>
              <span className="rounded-full bg-cyan-500/10 px-2 py-1 text-[11px] uppercase tracking-[0.18em] text-cyan-300">
                Live
              </span>
            </div>
            <p className="mt-2 break-all text-xs text-slate-500">{workspace.workspace_id}</p>
          </div>
        ) : (
          <div className="rounded-3xl border border-slate-800 bg-slate-900/80 px-4 py-4 text-sm text-slate-500">
            Saved workspace shortcuts will appear after the backend exposes a listing endpoint.
          </div>
        )}
      </div>
    </aside>
  )
}
