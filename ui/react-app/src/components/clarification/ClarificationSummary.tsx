import { motion } from 'framer-motion'

interface ClarificationSummaryProps {
  summary: string
  isReady: boolean
  onReady: () => void
}

export default function ClarificationSummary({ summary, isReady, onReady }: ClarificationSummaryProps) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.32, ease: 'easeOut' }}
      className="rounded-3xl border border-slate-800 bg-slate-950/80 p-6"
    >
      <div className="mb-4">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Clarification summary</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Ready for sprint planning</h2>
      </div>
      <div className="rounded-3xl bg-slate-900/90 p-4 text-sm leading-6 text-slate-300">
        {summary}
      </div>
      {!isReady && (
        <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={onReady}
            className="inline-flex items-center justify-center rounded-2xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
          >
            Continue to sprint planning
          </button>
        </div>
      )}
    </motion.div>
  )
}
