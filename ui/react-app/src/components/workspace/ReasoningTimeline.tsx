import { CheckCircle2, Clock3 } from 'lucide-react'
import type { ReasoningEvent } from '../../types/ReasoningEvent'

interface ReasoningTimelineProps {
  events: ReasoningEvent[]
  isStreaming?: boolean
}

export default function ReasoningTimeline({ events, isStreaming }: ReasoningTimelineProps) {
  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-5 flex items-center justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">AI Reasoning</p>
          <h2 className="mt-2 text-xl font-semibold text-slate-100">Reasoning timeline</h2>
        </div>
        <CheckCircle2 className={`h-5 w-5 ${isStreaming ? 'text-amber-300' : 'text-cyan-400'}`} />
      </div>

      {events.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-950/90 p-4 text-sm text-slate-500">
          Reasoning summaries will appear as the backend pipeline reaches planning checkpoints.
        </div>
      ) : (
        <div className="space-y-4">
          {events.map((event) => (
            <div key={`${event.timestamp}-${event.title}`} className="rounded-3xl border border-slate-800 bg-slate-950/90 p-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="font-semibold text-slate-100">{event.title}</p>
                  <p className="mt-1 text-sm text-slate-500">{event.summary}</p>
                </div>
                <div className="flex items-center gap-2 text-xs uppercase tracking-[0.28em] text-slate-500">
                  <Clock3 className="h-4 w-4" />
                  {new Date(event.timestamp).toLocaleTimeString('en-US', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </div>
              </div>
            </div>
          ))}
          {isStreaming && (
            <div className="rounded-3xl border border-cyan-500/20 bg-cyan-500/10 p-4 text-sm text-cyan-100">
              Listening for the next planning update...
            </div>
          )}
        </div>
      )}
    </section>
  )
}
