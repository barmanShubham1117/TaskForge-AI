import { ArrowRight } from 'lucide-react'

interface TranscriptInputProps {
  transcript: string
  onTranscriptChange: (value: string) => void
  onGenerate: () => void
  disabled?: boolean
}

export default function TranscriptInput({ transcript, onTranscriptChange, onGenerate, disabled }: TranscriptInputProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-slate-100">Transcript Input</p>
          <p className="text-sm text-slate-500">Paste meeting notes, requirements, or sprint planning text here.</p>
        </div>
        <span className="rounded-full bg-slate-900 px-3 py-1 text-xs uppercase tracking-[0.3em] text-slate-400">
          Mock only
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
        <div className="text-sm text-slate-500">No real API action is performed for this mock workspace.</div>
        <button
          type="button"
          onClick={onGenerate}
          disabled={disabled}
          className="inline-flex items-center gap-2 rounded-2xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
        >
          Generate plan
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}
