import workspaceMock from '../../mocks/workspace.mock'

const totalTasks = workspaceMock.plan.sprints.reduce((sum, sprint) => sum + sprint.tasks.length, 0)
const employees = new Set(workspaceMock.plan.sprints.flatMap((s) => s.tasks.map((task) => task.assignee))).size
const sprintCount = workspaceMock.plan.sprints.length
const dependencies = workspaceMock.plan.sprints.reduce(
  (sum, sprint) => sum + sprint.tasks.reduce((acc, task) => acc + task.dependencies.length, 0),
  0,
)

const stats = [
  { label: 'Total Tasks', value: totalTasks },
  { label: 'Employees Assigned', value: employees },
  { label: 'Sprint Count', value: sprintCount },
  { label: 'Dependencies', value: dependencies },
]

export default function WorkspaceStatsWidget() {
  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Workspace statistics</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Overview</h2>
      </div>
      <div className="grid gap-3">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-3xl bg-slate-950/80 p-4">
            <p className="text-sm text-slate-500">{stat.label}</p>
            <p className="mt-2 text-2xl font-semibold text-slate-100">{stat.value}</p>
          </div>
        ))}
      </div>
    </section>
  )
}
