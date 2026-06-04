import { Info } from 'lucide-react'
import { useWorkspace } from '../../hooks/useWorkspace'
import { buildEvaluationMetricDisplays } from '../../lib/evaluationMetrics'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

export default function EvaluationWidget() {
  const { workspace } = useWorkspace()
  const evaluation = workspace?.evaluation

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Evaluation Metrics</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Evaluation summary</h2>
      </div>
      {!evaluation ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-950/80 p-4 text-sm text-slate-500">
          Evaluation scores will appear after the backend persists a workspace.
        </div>
      ) : (
        <div className="space-y-4">
          {buildEvaluationMetricDisplays(evaluation).map((metric) => (
            <div key={metric.key}>
              <div className="flex items-center justify-between gap-3 text-sm text-slate-300">
                <div className="inline-flex min-w-0 items-center gap-1.5">
                  <span>{metric.label}</span>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <button
                        aria-label={`${metric.label} explanation`}
                        className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-slate-500 transition hover:bg-slate-800 hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-500/50"
                        type="button"
                      >
                        <Info className="h-3.5 w-3.5" />
                      </button>
                    </TooltipTrigger>
                    <TooltipContent>{metric.tooltip}</TooltipContent>
                  </Tooltip>
                </div>
                <span>{metric.valueLabel}</span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-800">
                <div className="h-full rounded-full bg-cyan-400" style={{ width: `${metric.barPercent}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
