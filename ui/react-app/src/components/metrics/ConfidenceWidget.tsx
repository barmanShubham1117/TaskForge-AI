import { TrendingUp } from 'lucide-react'
import { useWorkspace } from '../../hooks/useWorkspace'
import { ratioToPercent } from '../../lib/evaluationMetrics'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

export default function ConfidenceWidget() {
  const { workflow, workspace } = useWorkspace()
  const value = workspace ? ratioToPercent(workspace.evaluation.assignment_confidence) : Math.round(workflow.progress * 100)
  const tooltip = workspace
    ? 'Overall confidence is based on backend assignment confidence for the persisted workspace.'
    : 'Before planning completes, this shows workflow progress from streaming events.'

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-950/90 p-5">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Planning Confidence</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">Overall confidence</h2>
        </div>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              aria-label="Overall confidence explanation"
              className="inline-flex h-8 w-8 items-center justify-center rounded-full text-cyan-400 transition hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-500/50"
              type="button"
            >
              <TrendingUp className="h-5 w-5" />
            </button>
          </TooltipTrigger>
          <TooltipContent>{tooltip}</TooltipContent>
        </Tooltip>
      </div>
      <div className="relative mx-auto h-36 w-36 rounded-full bg-slate-900/80 p-6">
        <div className="absolute inset-0 rounded-full border border-slate-800" />
        <div className="flex h-full flex-col items-center justify-center text-center">
          <p className="text-4xl font-semibold text-slate-100">{value}%</p>
          <p className="text-sm text-slate-500">{workspace ? 'Assignment confidence' : 'Workflow progress'}</p>
        </div>
      </div>
    </section>
  )
}
