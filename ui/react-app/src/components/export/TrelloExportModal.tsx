import { CheckCircle2, ExternalLink, Loader2, XCircle } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { useTrelloExport } from '../../hooks/useTrelloExport'
import { useWorkspace } from '../../hooks/useWorkspace'
import type { TrelloExportOptions, TrelloExportRequest } from '../../types/export'
import { Button } from '../ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

interface TrelloExportModalProps {
  open: boolean
  onClose: () => void
}

const defaultOptions: TrelloExportOptions = {
  board_name: null,
  include_reasoning_summary: true,
  include_dependencies: true,
  include_story_points: true,
  include_priority: true,
  include_assignee: true,
  card_label_strategy: 'priority',
  failure_policy: 'continue_cards',
  idempotency_key: null,
}

export default function TrelloExportModal({ open, onClose }: TrelloExportModalProps) {
  const { workspace } = useWorkspace()
  const [apiKey, setApiKey] = useState('')
  const [token, setToken] = useState('')
  const [boardName, setBoardName] = useState('')
  const [options, setOptions] = useState<TrelloExportOptions>(defaultOptions)
  const exportFlow = useTrelloExport(workspace?.workspace_id ?? null)
  const { reset } = exportFlow

  const request = useMemo<TrelloExportRequest>(
    () => ({
      provider: 'trello',
      mode: 'CREATE_NEW_BOARD',
      credentials: { api_key: apiKey.trim(), token: token.trim() },
      options: {
        ...options,
        board_name: boardName.trim() || null,
      },
    }),
    [apiKey, boardName, options, token],
  )

  const canSubmit = Boolean(workspace && apiKey.trim() && token.trim() && !exportFlow.isBusy)
  const preview = exportFlow.state.validation?.data?.preview
  const submitTooltip = workspace ? 'Enter Trello credentials to continue' : 'Generate or load a workspace before export'

  useEffect(() => {
    if (!open) {
      setApiKey('')
      setToken('')
      setBoardName('')
      setOptions(defaultOptions)
      reset()
    }
  }, [open, reset])

  if (!open) return null

  const close = () => {
    setApiKey('')
    setToken('')
    reset()
    onClose()
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/85 p-3 backdrop-blur-md md:p-6">
      <section
        aria-label="Trello export"
        aria-modal="true"
        className="mx-auto flex max-h-[880px] max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl shadow-slate-950/70"
        role="dialog"
      >
        <header className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-100">Export to Trello</h2>
            <p className="text-sm text-slate-400">Create a Trello board from the current delivery plan.</p>
          </div>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button aria-label="Close Trello export" size="icon" type="button" variant="ghost" onClick={close}>
                <XCircle className="h-5 w-5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Close Trello export</TooltipContent>
          </Tooltip>
        </header>

        <main className="space-y-5 overflow-y-auto p-5">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <p className="text-sm font-semibold text-slate-100">Credentials</p>
            <p className="mt-1 text-xs text-slate-400">Used for this export request only. They are not saved.</p>
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              <label className="space-y-1 text-sm text-slate-300">
                <span>Trello API Key</span>
                <input
                  autoComplete="off"
                  className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none focus:border-cyan-500"
                  type="password"
                  value={apiKey}
                  onChange={(event) => setApiKey(event.target.value)}
                />
              </label>
              <label className="space-y-1 text-sm text-slate-300">
                <span>Trello Token</span>
                <input
                  autoComplete="off"
                  className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none focus:border-cyan-500"
                  type="password"
                  value={token}
                  onChange={(event) => setToken(event.target.value)}
                />
              </label>
            </div>
            <label className="mt-3 block space-y-1 text-sm text-slate-300">
              <span>Board Name</span>
              <input
                className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none focus:border-cyan-500"
                maxLength={128}
                placeholder={`${workspace?.plan.project_name ?? 'TaskForge'} - TaskForge Plan`}
                value={boardName}
                onChange={(event) => setBoardName(event.target.value)}
              />
            </label>
          </div>

          <div className="grid gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-4 md:grid-cols-2">
            {[
              ['include_assignee', 'Assignee'],
              ['include_priority', 'Priority'],
              ['include_story_points', 'Story points'],
              ['include_dependencies', 'Dependencies'],
              ['include_reasoning_summary', 'Reasoning summary'],
            ].map(([key, label]) => (
              <label className="flex items-center gap-2 text-sm text-slate-300" key={key}>
                <input
                  checked={Boolean(options[key as keyof TrelloExportOptions])}
                  className="h-4 w-4 rounded border-slate-700 bg-slate-950"
                  type="checkbox"
                  onChange={(event) =>
                    setOptions((current) => ({ ...current, [key]: event.target.checked }))
                  }
                />
                {label}
              </label>
            ))}
          </div>

          {preview ? (
            <div className="rounded-xl border border-cyan-900/70 bg-cyan-950/20 p-4 text-sm text-cyan-100">
              <p className="font-semibold">Export preview ready</p>
              <p className="mt-1 text-cyan-200/80">
                {preview.sprint_count} sprint lists and {preview.estimated_cards} task cards will be created on{' '}
                {preview.board_name}.
              </p>
            </div>
          ) : null}

          {exportFlow.state.message ? (
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-sm text-slate-300">
              {exportFlow.state.status === 'streaming' || exportFlow.state.status === 'validating' ? (
                <Loader2 className="mr-2 inline h-4 w-4 animate-spin text-cyan-300" />
              ) : null}
              {exportFlow.state.status === 'completed' ? (
                <CheckCircle2 className="mr-2 inline h-4 w-4 text-emerald-400" />
              ) : null}
              {exportFlow.state.message}
            </div>
          ) : null}

          {exportFlow.state.summary ? (
            <div className="grid gap-3 text-sm md:grid-cols-3">
              <Metric label="Lists" value={exportFlow.state.summary.sprints_exported ?? 0} />
              <Metric label="Cards" value={exportFlow.state.summary.cards_created} />
              <Metric label="Failed" value={exportFlow.state.summary.cards_failed} />
            </div>
          ) : null}

          {exportFlow.state.board?.url ? (
            <a
              className="inline-flex items-center gap-2 text-sm font-semibold text-cyan-300 hover:text-cyan-200"
              href={exportFlow.state.board.url}
              rel="noreferrer"
              target="_blank"
            >
              Open Trello board
              <ExternalLink className="h-4 w-4" />
            </a>
          ) : null}

          {exportFlow.state.errors.length > 0 ? (
            <div className="rounded-xl border border-red-900/70 bg-red-950/20 p-4 text-sm text-red-100">
              {exportFlow.state.errors[0].message}
            </div>
          ) : null}
        </main>

        <footer className="flex items-center justify-end gap-3 border-t border-slate-800 px-5 py-4">
          <Button type="button" variant="ghost" onClick={close}>
            Close
          </Button>
          <Tooltip>
            <TooltipTrigger asChild>
              <span className="inline-flex rounded-lg">
                <Button disabled={!canSubmit} type="button" variant="secondary" onClick={() => void exportFlow.validate(request)}>
                  Validate
                </Button>
              </span>
            </TooltipTrigger>
            <TooltipContent>{canSubmit ? 'Preview board, lists, and cards before export' : submitTooltip}</TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger asChild>
              <span className="inline-flex rounded-lg">
                <Button
                  disabled={!canSubmit || exportFlow.state.status !== 'ready'}
                  type="button"
                  onClick={() => void exportFlow.start(request)}
                >
                  Export Board
                </Button>
              </span>
            </TooltipTrigger>
            <TooltipContent>
              {exportFlow.state.status === 'ready' ? 'Create the Trello board now' : 'Validate the export before creating a board'}
            </TooltipContent>
          </Tooltip>
        </footer>
      </section>
    </div>
  )
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 font-mono text-lg text-slate-100">{value}</p>
    </div>
  )
}
