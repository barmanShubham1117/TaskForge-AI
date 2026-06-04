import { ArrowRight, RotateCcw, Square } from 'lucide-react'
import type { GenerateWorkflowStatus, WorkflowError } from '../../types/workflow'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

interface TranscriptInputProps {
  transcript: string
  onTranscriptChange: (value: string) => void
  onGenerate: () => void
  onCancel?: () => void
  onRetry?: () => void
  disabled?: boolean
  canCancel?: boolean
  canRetry?: boolean
  status?: GenerateWorkflowStatus
  error?: WorkflowError | null
}

const statusLabels: Record<GenerateWorkflowStatus, string> = {
  idle: 'Ready',
  connecting: 'Connecting',
  streaming: 'Streaming',
  hydrating: 'Hydrating',
  completed: 'Workspace ready',
  failed: 'Needs review',
  cancelled: 'Cancelled',
}

export default function TranscriptInput({
  transcript,
  onTranscriptChange,
  onGenerate,
  onCancel,
  onRetry,
  disabled,
  canCancel,
  canRetry,
  status = 'idle',
  error,
}: TranscriptInputProps) {
  const transcriptIsEmpty = transcript.trim().length === 0

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-slate-100">Transcript Input</p>
          <p className="text-sm text-slate-500">Paste meeting notes, requirements, or sprint planning text here.</p>
        </div>
        <span className="rounded-full bg-slate-900 px-3 py-1 text-xs uppercase tracking-[0.3em] text-slate-400">
          {statusLabels[status]}
        </span>
      </div>
      <textarea
        className="min-h-[250px] w-full rounded-3xl border border-slate-800 bg-slate-950/90 px-4 py-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
        placeholder="Paste meeting transcript, project requirements, or sprint planning notes..."
        value={transcript}
        onChange={(event) => onTranscriptChange(event.target.value)}
        disabled={disabled}
      />
      <div className="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center">
        <div className="text-sm text-slate-500">
          {error?.message ?? 'The backend will stream progress and return the persisted workspace.'}
        </div>
        <div className="flex flex-wrap gap-2">
          {canRetry && (
            <Tooltip>
              <TooltipTrigger asChild>
                <span className="inline-flex rounded-2xl">
                  <button
                    type="button"
                    onClick={onRetry}
                    disabled={disabled}
                    className="inline-flex items-center gap-2 rounded-2xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm font-semibold text-slate-200 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:text-slate-500"
                  >
                    <RotateCcw className="h-4 w-4" />
                    Retry
                  </button>
                </span>
              </TooltipTrigger>
              <TooltipContent>Retry the last planning request</TooltipContent>
            </Tooltip>
          )}
          {canCancel && (
            <Tooltip>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  onClick={onCancel}
                  className="inline-flex items-center gap-2 rounded-2xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm font-semibold text-rose-200 transition hover:border-rose-400"
                >
                  <Square className="h-4 w-4" />
                  Cancel
                </button>
              </TooltipTrigger>
              <TooltipContent>Stop the active streaming generation</TooltipContent>
            </Tooltip>
          )}
          <Tooltip>
            <TooltipTrigger asChild>
              <span className="inline-flex rounded-2xl">
                <button
                  type="button"
                  onClick={onGenerate}
                  disabled={disabled || transcriptIsEmpty}
                  className="inline-flex items-center gap-2 rounded-2xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
                >
                  Generate plan
                  <ArrowRight className="h-4 w-4" />
                </button>
              </span>
            </TooltipTrigger>
            <TooltipContent>
              {transcriptIsEmpty ? 'Paste transcript text before generating' : 'Check clarifications, then stream a sprint plan'}
            </TooltipContent>
          </Tooltip>
        </div>
      </div>
    </div>
  )
}
