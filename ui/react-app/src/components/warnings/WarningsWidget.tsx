import { useWorkspace } from '../../hooks/useWorkspace'

const severityColor: Record<string, string> = {
  INFO: 'bg-slate-800 text-slate-300',
  WARNING: 'bg-amber-500/10 text-amber-300',
  CRITICAL: 'bg-rose-500/10 text-rose-300',
}

export default function WarningsWidget() {
  const { workspace } = useWorkspace()
  const warnings = workspace?.warnings ?? []

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-950/90 p-5">
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Intelligent warnings</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Warnings</h2>
      </div>
      {warnings.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-4 text-sm text-slate-500">
          {workspace ? 'No warnings detected for the current workspace.' : 'Warnings will appear after validation completes.'}
        </div>
      ) : (
        <div className="space-y-3">
          {warnings.map((warning) => (
            <div key={warning.warning_id} className="rounded-3xl border border-slate-800 bg-slate-900/90 p-4">
              <div className="mb-2 flex min-w-0 items-start justify-between gap-3">
                <span className="min-w-0 text-sm font-semibold text-slate-100">{warning.message}</span>
                <span className={`shrink-0 rounded-full px-2 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] ${severityColor[warning.severity.toUpperCase()] ?? 'bg-slate-800 text-slate-300'}`}>
                  {warning.severity}
                </span>
              </div>
              <p className="break-all text-xs text-slate-500">Code: {warning.code}</p>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
