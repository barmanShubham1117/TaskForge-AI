import { useWorkspace } from '../../hooks/useWorkspace'

export default function WorkspaceStatsWidget() {
  const { workflow, workspace } = useWorkspace()
  const sprints = workspace?.plan.sprints ?? []
  const totalTasks = sprints.reduce((sum, sprint) => sum + sprint.tasks.length, 0)
  const employees = new Set(sprints.flatMap((sprint) => sprint.tasks.map((task) => task.assignee).filter(Boolean))).size
  const dependencies = sprints.reduce(
    (sum, sprint) => sum + sprint.tasks.reduce((acc, task) => acc + task.dependencies.length, 0),
    0,
  )

  const stats = [
    { label: 'Total Tasks', value: totalTasks },
    { label: 'Employees Assigned', value: employees },
    { label: 'Sprint Count', value: sprints.length },
    { label: 'Dependencies', value: dependencies },
  ]

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Workspace statistics</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Overview</h2>
      </div>
      {workspace ? (
        <div className="grid gap-3">
          {stats.map((stat) => (
            <div key={stat.label} className="rounded-3xl bg-slate-950/80 p-4">
              <p className="text-sm text-slate-500">{stat.label}</p>
              <p className="mt-2 text-2xl font-semibold text-slate-100">{stat.value}</p>
            </div>
          ))}
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-800 bg-slate-950/80 p-4 text-sm text-slate-500">
          {workflow.status === 'idle'
            ? 'Workspace statistics will populate after generation.'
            : 'Waiting for the final workspace snapshot.'}
        </div>
      )}
    </section>
  )
}
