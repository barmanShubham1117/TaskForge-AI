import workspaceMock from '../../mocks/workspace.mock'

const metrics = [
  { label: 'Context relevance', value: workspaceMock.evaluation.context_relevance },
  { label: 'Assignment confidence', value: workspaceMock.evaluation.assignment_confidence },
  { label: 'Retrieval precision', value: workspaceMock.evaluation.retrieval_precision },
  { label: 'Sprint balance', value: workspaceMock.evaluation.sprint_balance },
  { label: 'Workload distribution', value: workspaceMock.evaluation.workload_distribution },
]

export default function EvaluationWidget() {
  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Evaluation Metrics</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Evaluation summary</h2>
      </div>
      <div className="space-y-4">
        {metrics.map((metric) => {
          const percent = Math.round(metric.value * 100)
          return (
            <div key={metric.label}>
              <div className="flex items-center justify-between gap-3 text-sm text-slate-300">
                <span>{metric.label}</span>
                <span>{percent}%</span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-800">
                <div className="h-full rounded-full bg-cyan-400" style={{ width: `${percent}%` }} />
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
