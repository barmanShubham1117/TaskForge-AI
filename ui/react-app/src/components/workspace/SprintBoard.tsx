import { useState } from 'react'
import TaskCard from './TaskCard'

interface Task {
  task_id: string
  title: string
  description: string
  assignee: string
  priority: string
  story_points: number
  dependencies: string[]
  reasoning_summary: string
  confidence_score: number
}

interface Sprint {
  sprint_id: string
  title: string
  goal: string
  start_date: string
  end_date: string
  tasks: Task[]
}

interface SprintBoardProps {
  sprints: Sprint[]
}

export default function SprintBoard({ sprints }: SprintBoardProps) {
  const [activeSprintId, setActiveSprintId] = useState(sprints[0]?.sprint_id ?? '')
  const activeSprint = sprints.find((sprint) => sprint.sprint_id === activeSprintId) ?? sprints[0]

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-5 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Sprint boards</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">Sprint planning</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          {sprints.map((sprint) => (
            <button
              key={sprint.sprint_id}
              type="button"
              onClick={() => setActiveSprintId(sprint.sprint_id)}
              className={`rounded-full px-4 py-2 text-sm font-semibold transition ${
                sprint.sprint_id === activeSprintId
                  ? 'bg-cyan-500 text-slate-950'
                  : 'bg-slate-950/70 text-slate-400 hover:bg-slate-900'
              }`}
            >
              {sprint.title}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-3xl border border-slate-800 bg-slate-950/80 p-4 shadow-inner shadow-slate-950/20">
        <div className="mb-4">
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">{activeSprint.title}</p>
          <h3 className="mt-2 text-lg font-semibold text-slate-100">{activeSprint.goal}</h3>
          <p className="mt-3 text-sm text-slate-500">{activeSprint.start_date} → {activeSprint.end_date}</p>
        </div>
        <div className="space-y-3">
          {activeSprint.tasks.map((task) => (
            <TaskCard key={task.task_id} task={task} />
          ))}
        </div>
      </div>
    </section>
  )
}
