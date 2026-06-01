import workspaceMock from '../../mocks/workspace.mock'

const severityColor: Record<string, string> = {
  INFO: 'bg-slate-800 text-slate-300',
  WARNING: 'bg-amber-500/10 text-amber-300',
  CRITICAL: 'bg-rose-500/10 text-rose-300',
}

export default function WarningsWidget() {
  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-950/90 p-5">
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Intelligent warnings</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Warnings</h2>
      </div>
      <div className="space-y-3">
        {workspaceMock.warnings.map((warning) => (
          <div key={warning.warning_id} className="rounded-3xl border border-slate-800 bg-slate-900/90 p-4">
            <div className="mb-2 flex items-center justify-between gap-3">
              <span className="text-sm font-semibold text-slate-100">{warning.message}</span>
              <span className={`rounded-full px-2 py-1 text-[11px] font-semibold uppercase tracking-[0.26em] ${severityColor[warning.severity] ?? 'bg-slate-800 text-slate-300'}`}>
                {warning.severity}
              </span>
            </div>
            <p className="text-xs text-slate-500">Code: {warning.code}</p>
          </div>
        ))}
      </div>
    </section>
  )
}
