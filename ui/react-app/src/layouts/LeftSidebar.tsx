import { AlertTriangle, Clock3, Loader2, Plus } from 'lucide-react'
import { useState } from 'react'
import { useWorkspace } from '../hooks/useWorkspace'
import { useWorkspaceList } from '../hooks/useWorkspaceList'
import { ApiClientError, getWorkspace } from '../services/workspaceApi'
import type { WorkspaceState } from '../types/WorkspaceState'
import { Tooltip, TooltipContent, TooltipTrigger } from '../components/ui/tooltip'

export default function LeftSidebar() {
  const { resetWorkspace, setWorkspace, workspace } = useWorkspace()
  const { error, isLoading, refresh, total, workspaces } = useWorkspaceList(workspace?.workspace_id ?? null)
  const [selectedError, setSelectedError] = useState<string | null>(null)
  const [loadingWorkspaceId, setLoadingWorkspaceId] = useState<string | null>(null)

  const handleSelectWorkspace = (workspaceId: string) => {
    if (workspace?.workspace_id === workspaceId || loadingWorkspaceId !== null) {
      return
    }

    setSelectedError(null)
    setLoadingWorkspaceId(workspaceId)
    getWorkspace(workspaceId)
      .then((response) => {
        setWorkspace(response.workspace)
        refresh()
      })
      .catch((selectError: unknown) => {
        if (selectError instanceof ApiClientError) {
          setSelectedError(selectError.message)
          return
        }

        setSelectedError('Unable to load the selected workspace.')
      })
      .finally(() => {
        setLoadingWorkspaceId(null)
      })
  }

  return (
    <aside className="hidden h-[calc(100vh-4rem)] min-h-[720px] min-h-0 flex-col rounded-3xl border border-slate-800 bg-slate-950/85 p-4 shadow-xl xl:flex overflow-hidden overflow-y-auto">
      <div className="mb-6">
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              onClick={resetWorkspace}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
            >
              <Plus className="h-4 w-4" />
              New Plan
            </button>
          </TooltipTrigger>
          <TooltipContent>Clear the active workspace and start a new plan</TooltipContent>
        </Tooltip>
      </div>
      <div className="space-y-3 overflow-y-auto pr-1 scrollbar-hidden">
        <div className="mb-3 px-2 text-xs uppercase tracking-[0.24em] text-slate-500">Current workspace</div>
        {workspace ? (
          <div className="rounded-3xl border border-cyan-500/20 bg-slate-900/80 px-4 py-4">
            <div className="flex items-center justify-between gap-4">
              <p className="font-semibold text-slate-100">{getWorkspaceDisplayTitle(workspace)}</p>
              <span className="rounded-full bg-cyan-500/10 px-2 py-1 text-[11px] uppercase tracking-[0.18em] text-cyan-300">
                Live
              </span>
            </div>
            <p className="mt-2 break-all text-xs text-slate-500">{workspace.workspace_id}</p>
          </div>
        ) : (
          <div className="rounded-3xl border border-slate-800 bg-slate-900/80 px-4 py-4 text-sm text-slate-500">
            Select a saved workspace or generate a new plan to begin.
          </div>
        )}

        <div className="pt-5">
          <div className="mb-3 flex items-center justify-between px-2">
            <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Saved workspaces</p>
            <span className="font-mono text-xs text-slate-500">{total}</span>
          </div>

          {isLoading ? (
            <div className="flex items-center gap-2 rounded-2xl border border-slate-800 bg-slate-900/70 px-4 py-3 text-sm text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading workspaces
            </div>
          ) : null}

          {error ? (
            <div className="flex gap-2 rounded-2xl border border-amber-500/20 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error.message}</span>
            </div>
          ) : null}

          {selectedError ? (
            <div className="mt-3 flex gap-2 rounded-2xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{selectedError}</span>
            </div>
          ) : null}

          {!isLoading && !error && workspaces.length === 0 ? (
            <div className="rounded-3xl border border-slate-800 bg-slate-900/80 px-4 py-4 text-sm text-slate-500">
              Saved planning workspaces will appear here after generation.
            </div>
          ) : null}

          <div className="space-y-2">
            {workspaces.map((summary) => {
              const isActive = workspace?.workspace_id === summary.workspace_id
              const isSelecting = loadingWorkspaceId === summary.workspace_id
              const title = summary.workspace_name ?? summary.project_name

              return (
                <Tooltip key={summary.workspace_id}>
                  <TooltipTrigger asChild>
                    <button
                      type="button"
                      onClick={() => handleSelectWorkspace(summary.workspace_id)}
                      className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                        isActive
                          ? 'border-cyan-500/40 bg-cyan-500/10'
                          : 'border-slate-800 bg-slate-900/70 hover:border-slate-700 hover:bg-slate-900'
                      }`}
                      disabled={isSelecting}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <p className="line-clamp-2 text-sm font-semibold text-slate-100">{title}</p>
                        {isSelecting ? <Loader2 className="h-4 w-4 shrink-0 animate-spin text-cyan-300" /> : null}
                      </div>
                      <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                        <span>{summary.sprint_count} sprints</span>
                        <span>{summary.task_count} tasks</span>
                        {summary.warning_count > 0 ? <span>{summary.warning_count} warnings</span> : null}
                      </div>
                      <div className="mt-2 flex items-center gap-1.5 text-[11px] text-slate-500">
                        <Clock3 className="h-3.5 w-3.5" />
                        <span>{formatWorkspaceTimestamp(summary.updated_at)}</span>
                      </div>
                    </button>
                  </TooltipTrigger>
                  <TooltipContent>Load this saved workspace</TooltipContent>
                </Tooltip>
              )
            })}
          </div>
        </div>
      </div>
    </aside>
  )
}

const genericProjectNames = new Set(['TaskForge Plan', 'TaskForge', 'Sprint Planning Workspace'])

function getWorkspaceDisplayTitle(workspace: WorkspaceState): string {
  if (workspace.metadata.workspace_name) {
    return workspace.metadata.workspace_name
  }

  if (workspace.plan.project_name && !genericProjectNames.has(workspace.plan.project_name)) {
    return workspace.plan.project_name
  }

  const transcript = workspace.transcript
  const summary = typeof transcript.summary === 'string' ? transcript.summary : null
  if (summary?.trim()) {
    return truncateWorkspaceTitle(summary)
  }

  const text = typeof transcript.text === 'string' ? transcript.text : null
  if (text?.trim()) {
    const firstLine = text.split(/\r?\n/).find((line) => line.trim())
    if (firstLine) {
      return truncateWorkspaceTitle(firstLine)
    }
  }

  return workspace.plan.project_name || workspace.workspace_id
}

function truncateWorkspaceTitle(value: string, limit = 64): string {
  const cleaned = value.trim().replace(/\s+/g, ' ')
  return cleaned.length <= limit ? cleaned : `${cleaned.slice(0, limit - 3).trim()}...`
}

function formatWorkspaceTimestamp(value: string | null): string {
  if (!value) {
    return 'No update timestamp'
  }

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }

  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
