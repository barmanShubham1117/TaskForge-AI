import type { Task } from '../../types/Task'

interface TaskCardProps {
  task: Task
}

const priorityColors: Record<string, string> = {
  high: 'bg-rose-500/10 text-rose-300',
  medium: 'bg-amber-500/10 text-amber-300',
  low: 'bg-sky-500/10 text-sky-300',
}

export default function TaskCard({ task }: TaskCardProps) {
  const priority = task.priority ?? 'Unscored'
  const priorityKey = priority.toLowerCase()
  const confidence = Math.round((task.confidence_score ?? 0) * 100)

  return (
    <div className="rounded-3xl border border-slate-800 bg-slate-900/90 p-4 shadow-sm shadow-slate-950/20">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <p className="font-semibold text-slate-100">{task.title}</p>
          <p className="mt-1 text-sm text-slate-500">{task.description ?? 'No description provided.'}</p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.26em] ${priorityColors[priorityKey] ?? 'bg-slate-800 text-slate-300'}`}>
          {priority}
        </span>
      </div>
      <div className="grid gap-2 border-t border-slate-800 pt-3 text-sm text-slate-400 sm:grid-cols-2">
        <div>
          <div className="font-medium text-slate-200">Assignee</div>
          {task.assignee ?? 'Unassigned'}
        </div>
        <div>
          <div className="font-medium text-slate-200">Story points</div>
          {task.story_points ?? 'TBD'}
        </div>
        <div>
          <div className="font-medium text-slate-200">Confidence</div>
          <div className="mt-1 flex items-center gap-2">
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
              <div className="h-full rounded-full bg-cyan-400" style={{ width: `${confidence}%` }} />
            </div>
            <span className="text-xs text-slate-400">{confidence}%</span>
          </div>
        </div>
        <div>
          <div className="font-medium text-slate-200">Dependencies</div>
          <span className="text-slate-400">{task.dependencies.length || 'None'}</span>
        </div>
      </div>
      {task.reasoning_summary && (
        <div className="mt-3 rounded-2xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs text-slate-500">
          {task.reasoning_summary}
        </div>
      )}
    </div>
  )
}
