import { Wrench } from 'lucide-react'
import { useApplyRepair } from '../../hooks/useApplyRepair'
import { useRepairCandidates } from '../../hooks/useRepairCandidates'
import { useWorkspace } from '../../hooks/useWorkspace'
import type { RepairCandidate } from '../../types/repair'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

const severityClass: Record<RepairCandidate['severity'], string> = {
  info: 'bg-sky-500/10 text-sky-300',
  warning: 'bg-amber-500/10 text-amber-300',
  critical: 'bg-rose-500/10 text-rose-300',
}

const repairLabel: Record<RepairCandidate['repair_type'], string> = {
  RERANK_ASSIGNMENT: 'Assignment',
  REBALANCE_SPRINT: 'Rebalance',
  REPAIR_DEPENDENCIES: 'Dependencies',
  ADD_QA_OWNERSHIP: 'QA ownership',
  MARK_REVIEW_REQUIRED: 'Review',
}

export default function RepairActionsPanel() {
  const { workspace } = useWorkspace()
  const { repairs, isLoading, error } = useRepairCandidates()
  const { activeRepairId, apply, isBusy, message } = useApplyRepair()

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-950/90 p-5">
      <div className="mb-4 flex items-start justify-between gap-3">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Self-healing</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">Repair actions</h2>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-2 text-cyan-300">
          <Wrench className="h-4 w-4" aria-hidden="true" />
        </div>
      </div>

      {!workspace ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-4 text-sm text-slate-500">
          Repair actions will appear after a workspace is loaded.
        </div>
      ) : isLoading ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-4 text-sm text-slate-500">
          Scanning repair candidates...
        </div>
      ) : error ? (
        <div className="rounded-3xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
          {error}
        </div>
      ) : repairs.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-4 text-sm text-slate-500">
          No deterministic repairs are available.
        </div>
      ) : (
        <div className="space-y-3">
          {repairs.map((repair) => (
            <article key={repair.repair_id} className="rounded-3xl border border-slate-800 bg-slate-900/90 p-4">
              <div className="mb-2 flex min-w-0 items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-slate-100">{repair.title}</p>
                  <p className="mt-1 text-xs text-slate-500">{repairLabel[repair.repair_type]}</p>
                </div>
                <span className={`shrink-0 rounded-full px-2 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] ${severityClass[repair.severity]}`}>
                  {repair.severity}
                </span>
              </div>
              <p className="text-sm leading-5 text-slate-400">{repair.summary}</p>
              <Tooltip>
                <TooltipTrigger asChild>
                  <span className="mt-3 inline-flex w-full rounded-2xl">
                    <button
                      type="button"
                      className="inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-cyan-400/30 bg-cyan-400/10 px-3 py-2 text-sm font-semibold text-cyan-200 transition hover:bg-cyan-400/15 disabled:cursor-not-allowed disabled:opacity-50"
                      disabled={isBusy}
                      onClick={() => void apply(repair)}
                    >
                      <Wrench className="h-4 w-4" aria-hidden="true" />
                      {activeRepairId === repair.repair_id ? 'Applying' : 'Apply repair'}
                    </button>
                  </span>
                </TooltipTrigger>
                <TooltipContent>Apply this deterministic repair to the workspace</TooltipContent>
              </Tooltip>
            </article>
          ))}
        </div>
      )}

      {message ? (
        <div className="mt-3 rounded-3xl border border-slate-800 bg-slate-900/80 p-3 text-sm text-slate-300">
          {message}
        </div>
      ) : null}
    </section>
  )
}
