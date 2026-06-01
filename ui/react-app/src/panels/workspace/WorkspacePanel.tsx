import { AnimatePresence, motion } from 'framer-motion'
import { useMemo, useState } from 'react'
import TranscriptInput from '../../components/workspace/TranscriptInput'
import ReasoningTimeline from '../../components/workspace/ReasoningTimeline'
import ConversationThread from '../../components/workspace/ConversationThread'
import SprintBoard from '../../components/workspace/SprintBoard'
import ClarificationPanel from '../../components/clarification/ClarificationPanel'
import clarificationMock from '../../mocks/clarification.mock'
import workspaceMock from '../../mocks/workspace.mock'
import conversation from '../../mocks/conversation.mock'
import reasoning from '../../mocks/reasoning.mock'
import type { ClarificationQuestion } from '../../types/clarification'

export default function WorkspacePanel() {
  const [stage, setStage] = useState<'idle' | 'analyzing' | 'questions' | 'summary' | 'ready'>('idle')
  const [transcript, setTranscript] = useState(
    'Generate a Phase 2 sprint plan for TaskForge using mock tasks, evaluation metrics, and a dark UI dashboard.'
  )
  const [questions, setQuestions] = useState<ClarificationQuestion[]>(clarificationMock)
  const [summary, setSummary] = useState<string>('')

  const allRequiredAnswered = useMemo(
    () => questions.filter((question) => question.required).every((question) => !!question.answer?.trim()),
    [questions]
  )

  const handleGenerate = () => {
    setStage('analyzing')
    setTimeout(() => {
      setStage('questions')
    }, 1400)
  }

  const handleAnswerChange = (id: string, answer: string) => {
    setQuestions((currentQuestions) =>
      currentQuestions.map((question) =>
        question.id === id ? { ...question, answer } : question
      )
    )
  }

  const handleSubmitAnswers = () => {
    if (!allRequiredAnswered) {
      return
    }

    setSummary(
      'TaskForge has reviewed your clarification answers and generated an aligned planning summary. The next step is sprint planning using the clarified timeline, technology preferences, and priority decisions.'
    )
    setStage('summary')
  }

  const handleContinue = () => {
    setStage('ready')
  }

  return (
    <div className="flex h-full min-h-0 flex-col overflow-y-auto scrollbar-hidden">
      <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5 mb-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Workspace</p>
            <h1 className="mt-2 text-2xl font-semibold text-slate-100">{workspaceMock.plan.project_name}</h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-400">Use the transcript input to simulate the clarification workflow before sprint planning.</p>
          </div>
          <div className="rounded-3xl bg-slate-950 px-4 py-3 text-sm text-slate-300 ring-1 ring-slate-700">
            Updated {workspaceMock.metadata.updated_at}
          </div>
        </div>
        <TranscriptInput
          transcript={transcript}
          onTranscriptChange={setTranscript}
          onGenerate={handleGenerate}
          disabled={stage === 'analyzing'}
        />
      </div>

      <div className="flex-1 min-h-0 pr-1 scrollbar-hidden space-y-6 pt-1">
        <ClarificationPanel
          stage={stage}
          isReady={stage === 'ready'}
          questions={questions}
          summary={summary}
          onAnswerChange={handleAnswerChange}
          onSubmitAnswers={handleSubmitAnswers}
          onContinue={handleContinue}
        />

        <AnimatePresence mode="wait">
          {stage === 'ready' && (
            <motion.div
              key="workspace-ready"
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.35, ease: 'easeOut' }}
              className="space-y-6"
            >
              <ReasoningTimeline events={reasoning} />
              <ConversationThread messages={conversation} />
              <SprintBoard sprints={workspaceMock.plan.sprints} />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
