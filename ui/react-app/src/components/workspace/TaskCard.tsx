interface TaskCardProps {
  task: {
    task_id: string
    title: string
    description: string
    assignee: string
    priority: string
    story_points: number
    dependencies: string[]
    confidence_score: number
  }
}

const priorityColors: Record<string, string> = {
  High: 'bg-rose-500/10 text-rose-300',
  Medium: 'bg-amber-500/10 text-amber-300',
  Low: 'bg-sky-500/10 text-sky-300',
}

export default function TaskCard({ task }: TaskCardProps) {
  return (
    <div className="rounded-3xl border border-slate-800 bg-slate-900/90 p-4 shadow-sm shadow-slate-950/20">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <p className="font-semibold text-slate-100">{task.title}</p>
          <p className="mt-1 text-sm text-slate-500">{task.description}</p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.26em] ${priorityColors[task.priority] ?? 'bg-slate-800 text-slate-300'}`}>
          {task.priority}
        </span>
      </div>
      <div className="grid gap-2 border-t border-slate-800 pt-3 text-sm text-slate-400 sm:grid-cols-2">
        <div>
          <div className="font-medium text-slate-200">Assignee</div>
          {task.assignee}
        </div>
        <div>
          <div className="font-medium text-slate-200">Story points</div>
          {task.story_points}
        </div>
        <div>
          <div className="font-medium text-slate-200">Confidence</div>
          <div className="mt-1 flex items-center gap-2">
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
              <div className="h-full rounded-full bg-cyan-400" style={{ width: `${Math.round(task.confidence_score * 100)}%` }} />
            </div>
            <span className="text-xs text-slate-400">{Math.round(task.confidence_score * 100)}%</span>
          </div>
        </div>
        <div>
          <div className="font-medium text-slate-200">Dependencies</div>
          <span className="text-slate-400">{task.dependencies.length || 'None'}</span>
        </div>
      </div>
    </div>
  )
}
