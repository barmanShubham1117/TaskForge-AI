import { motion } from 'framer-motion'
import type { ClarificationQuestion } from '../../types/clarification'

interface ClarificationQuestionProps {
  question: ClarificationQuestion
  onAnswerChange: (id: string, answer: string) => void
}

export default function ClarificationQuestion({ question, onAnswerChange }: ClarificationQuestionProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.28, ease: 'easeOut' }}
      className="rounded-3xl border border-slate-800 bg-slate-950/80 p-5"
    >
      <div className="mb-3 flex items-center justify-between gap-4">
        <p className="text-sm font-semibold text-slate-100">{question.question}</p>
        {question.required && <span className="rounded-full bg-slate-900 px-3 py-1 text-[10px] uppercase tracking-[0.3em] text-slate-400">Required</span>}
      </div>
      <textarea
        value={question.answer ?? ''}
        onChange={(event) => onAnswerChange(question.id, event.target.value)}
        rows={4}
        className="w-full rounded-3xl border border-slate-800 bg-slate-900/90 px-4 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
        placeholder="Type your answer here..."
      />
    </motion.div>
  )
}
