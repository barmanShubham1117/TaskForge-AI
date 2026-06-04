import { useState } from 'react'
import TaskCard from './TaskCard'
import type { Sprint } from '../../types/Sprint'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

interface SprintBoardProps {
  sprints: Sprint[]
  isPending?: boolean
}

export default function SprintBoard({ sprints, isPending }: SprintBoardProps) {
  const [requestedSprintId, setRequestedSprintId] = useState('')
  const activeSprint = sprints.find((sprint) => sprint.sprint_id === requestedSprintId) ?? sprints[0]
  const activeSprintId = activeSprint?.sprint_id ?? ''

  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-5 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Sprint boards</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">Sprint planning</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          {sprints.map((sprint) => (
            <Tooltip key={sprint.sprint_id}>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  onClick={() => setRequestedSprintId(sprint.sprint_id)}
                  className={`rounded-full px-4 py-2 text-sm font-semibold transition ${
                    sprint.sprint_id === activeSprintId
                      ? 'bg-cyan-500 text-slate-950'
                      : 'bg-slate-950/70 text-slate-400 hover:bg-slate-900'
                  }`}
                >
                  {sprint.title}
                </button>
              </TooltipTrigger>
              <TooltipContent>
                View {sprint.tasks.length} tasks for {sprint.title}
              </TooltipContent>
            </Tooltip>
          ))}
        </div>
      </div>

      {sprints.length === 0 || !activeSprint ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-950/80 p-6 text-sm text-slate-500">
          {isPending
            ? 'The backend is building the sprint board. Final tasks appear after workspace persistence.'
            : 'Generate a plan to populate sprint boards from the backend workspace.'}
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-800 bg-slate-950/80 p-4 shadow-inner shadow-slate-950/20">
          <div className="mb-4">
            <p className="text-sm uppercase tracking-[0.24em] text-slate-500">{activeSprint.title}</p>
            <h3 className="mt-2 text-lg font-semibold text-slate-100">{activeSprint.goal ?? 'Sprint goal pending'}</h3>
            <p className="mt-3 text-sm text-slate-500">
              {activeSprint.start_date ?? 'TBD'} to {activeSprint.end_date ?? 'TBD'}
            </p>
          </div>
          <div className="space-y-3">
            {activeSprint.tasks.map((task) => (
              <TaskCard key={task.task_id} task={task} />
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
