import { AnimatePresence, motion } from 'framer-motion'
import ClarificationProgress from './ClarificationProgress'
import ClarificationQuestion from './ClarificationQuestion'
import ClarificationSummary from './ClarificationSummary'
import type { ClarificationQuestion as ClarificationQuestionType } from '../../types/clarification'

interface ClarificationPanelProps {
  stage: 'idle' | 'analyzing' | 'questions' | 'summary' | 'ready'
  questions: ClarificationQuestionType[]
  summary?: string
  isReady: boolean
  onAnswerChange: (id: string, answer: string) => void
  onSubmitAnswers: () => void
  onContinue: () => void
}

const analysisMessages = [
  'Reading requirements...',
  'Detecting project details...',
  'Preparing clarification questions...',
]

export default function ClarificationPanel({
  stage,
  questions,
  summary,
  isReady,
  onAnswerChange,
  onSubmitAnswers,
  onContinue,
}: ClarificationPanelProps) {
  const answeredRequired = questions
    .filter((question) => question.required)
    .every((question) => !!question.answer?.trim())

  return (
    <motion.section
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: 'easeOut' }}
      className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5"
    >
      <div className="mb-6">
        <div>
          <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Clarification engine</p>
          <h2 className="mt-2 text-2xl font-semibold text-slate-100">Review requirements before planning</h2>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">
            The AI analyzes your transcript first, then asks high-value clarification questions before creating a sprint plan.
          </p>
        </div>
      </div>

      <AnimatePresence mode="wait">
        {stage === 'idle' && (
          <motion.div
            key="idle"
            initial={{ opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.98 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
            className="rounded-3xl border border-slate-800 bg-slate-950/80 p-5 text-sm text-slate-300"
          >
            Paste or edit the transcript and start the clarification workflow. The sprint board, reasoning timeline, and conversation thread remain hidden until the transcript is reviewed.
          </motion.div>
        )}
      </AnimatePresence>

      {stage === 'analyzing' && (
        <motion.div
          key="analyzing"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -10 }}
          transition={{ duration: 0.3, ease: 'easeOut' }}
          className="space-y-5"
        >
          <ClarificationProgress currentStep={1} totalSteps={3} />
          <div className="rounded-3xl border border-slate-800 bg-slate-950/80 p-5">
            <p className="text-sm font-semibold text-slate-100">Analyzing transcript</p>
            <div className="mt-4 space-y-3">
              {analysisMessages.map((message) => (
                <motion.div
                  key={message}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.25, ease: 'easeOut' }}
                  className="rounded-2xl border border-slate-800 bg-slate-900/90 px-4 py-3 text-sm text-slate-300"
                >
                  {message}
                </motion.div>
              ))}
            </div>
          </div>
        </motion.div>
      )}

      {stage === 'questions' && (
        <motion.div
          key="questions"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -10 }}
          transition={{ duration: 0.3, ease: 'easeOut' }}
          className="space-y-5"
        >
          <ClarificationProgress currentStep={2} totalSteps={3} />
          <div className="space-y-4">
            {questions.map((question) => (
              <ClarificationQuestion key={question.id} question={question} onAnswerChange={onAnswerChange} />
            ))}
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-slate-500">
              Answer all required questions to continue to the summary step.
            </p>
            <button
              type="button"
              onClick={onSubmitAnswers}
              disabled={!answeredRequired}
              className="inline-flex items-center justify-center rounded-2xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
            >
              Generate summary
            </button>
          </div>
        </motion.div>
      )}

      {(stage === 'summary' || stage === 'ready') && summary && (
        <motion.div
          key="summary"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -10 }}
          transition={{ duration: 0.3, ease: 'easeOut' }}
          className="space-y-5"
        >
          <ClarificationProgress currentStep={3} totalSteps={3} />
          <ClarificationSummary summary={summary} isReady={isReady} onReady={onContinue} />
          {isReady && (
            <p className="text-sm text-slate-400">Sprint planning is now available below.</p>
          )}
        </motion.div>
      )}
    </motion.section>
  )
}
