import { AlertTriangle, CheckCircle2, Circle, Loader2 } from 'lucide-react'
import type { GenerateWorkflowState, WorkflowStageStatus } from '../../types/workflow'

interface WorkflowProgressProps {
  workflow: GenerateWorkflowState
}

const statusIcon = (status: WorkflowStageStatus) => {
  if (status === 'completed') {
    return <CheckCircle2 className="h-4 w-4 text-cyan-300" />
  }

  if (status === 'active') {
    return <Loader2 className="h-4 w-4 animate-spin text-cyan-300" />
  }

  if (status === 'failed') {
    return <AlertTriangle className="h-4 w-4 text-rose-300" />
  }

  return <Circle className="h-4 w-4 text-slate-600" />
}

export default function WorkflowProgress({ workflow }: WorkflowProgressProps) {
  const percent = Math.round(workflow.progress * 100)
  const activeStage = workflow.stages.find((stage) => stage.stage === workflow.activeStage)

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Workflow Status</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">
            {activeStage?.label ?? (workflow.status === 'idle' ? 'Ready for generation' : 'Planning workflow')}
          </h2>
        </div>
        <div className="rounded-2xl bg-slate-950 px-4 py-2 text-sm font-semibold uppercase tracking-[0.22em] text-slate-300">
          {workflow.status}
        </div>
      </div>

      <div className="h-2 overflow-hidden rounded-full bg-slate-800">
        <div className="h-full rounded-full bg-cyan-400 transition-all duration-300" style={{ width: `${percent}%` }} />
      </div>

      <div className="mt-4 grid gap-2 md:grid-cols-2">
        {workflow.stages.map((stage) => (
          <div
            key={stage.stage}
            className="flex min-h-12 items-center gap-3 rounded-2xl border border-slate-800 bg-slate-950/70 px-3 py-2"
          >
            {statusIcon(stage.status)}
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-200">{stage.label}</p>
              {stage.message && <p className="truncate text-xs text-slate-500">{stage.message}</p>}
            </div>
          </div>
        ))}
      </div>

      {workflow.error && (
        <div className="mt-4 rounded-2xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-100">
          {workflow.error.message}
        </div>
      )}
    </section>
  )
}
