import { AnimatePresence, motion } from 'framer-motion'
import { useEffect, useMemo, useState } from 'react'
import TranscriptInput from '../../components/workspace/TranscriptInput'
import ReasoningTimeline from '../../components/workspace/ReasoningTimeline'
import SprintBoard from '../../components/workspace/SprintBoard'
import WorkflowProgress from '../../components/workspace/WorkflowProgress'
import { useGenerateSprintPlan } from '../../hooks/useGenerateSprintPlan'
import { useWorkspace } from '../../hooks/useWorkspace'
import { analyzeClarification } from '../../services/clarificationApi'
import type { ClarificationQuestionResponse } from '../../types/api'

type ClarificationStatus = 'idle' | 'analyzing' | 'questions' | 'error'

interface AnswerableClarificationQuestion extends ClarificationQuestionResponse {
  answer: string
}

export default function WorkspacePanel() {
  const [transcript, setTranscript] = useState(
    'Generate a Phase 2 sprint plan for TaskForge AI. Include backend SSE integration, typed React state, workspace hydration, reasoning visibility, evaluation widgets, and cancellation support.',
  )
  const [clarificationStatus, setClarificationStatus] = useState<ClarificationStatus>('idle')
  const [clarificationQuestions, setClarificationQuestions] = useState<AnswerableClarificationQuestion[]>([])
  const [clarificationError, setClarificationError] = useState<string | null>(null)
  const { workspace, workflow } = useWorkspace()
  const { cancel, isGenerating, retry, start } = useGenerateSprintPlan()

  const projectName = workspace?.plan.project_name ?? 'Sprint Planning Workspace'
  const updatedAt = workspace?.metadata.updated_at ?? 'No generated workspace yet'
  const reasoningEvents = workspace?.reasoning ?? workflow.streamedReasoning
  const sprints = workspace?.plan.sprints ?? []
  const showWorkspace = workspace !== null || isGenerating || workflow.status === 'hydrating'

  const isClarifying = clarificationStatus === 'analyzing'
  const isBusy = isGenerating || workflow.status === 'hydrating' || isClarifying

  useEffect(() => {
    if (!workspace) {
      return
    }

    const persistedTranscript = workspace.transcript.text
    if (typeof persistedTranscript !== 'string') {
      return
    }

    setTranscript(persistedTranscript)
    setClarificationStatus('idle')
    setClarificationQuestions([])
    setClarificationError(null)
  }, [workspace?.workspace_id])

  const statusCopy = useMemo(() => {
    if (workflow.status === 'hydrating') {
      return 'Restoring the previous planning workspace.'
    }

    if (isClarifying) {
      return 'Checking whether a few answers would improve the sprint plan.'
    }

    if (isGenerating) {
      return 'Streaming backend planning progress in real time.'
    }

    if (workspace) {
      return 'Workspace is backed by the persisted backend state.'
    }

    return 'Paste a transcript to generate a real backend sprint plan.'
  }, [isClarifying, isGenerating, workflow.status, workspace])

  const updateTranscript = (value: string) => {
    setTranscript(value)
    setClarificationStatus('idle')
    setClarificationQuestions([])
    setClarificationError(null)
  }

  const startPlanning = (transcriptText: string) => {
    void start(transcriptText)
  }

  const buildClarifiedTranscript = () => {
    const answeredQuestions = clarificationQuestions.filter((question) => question.answer.trim())

    if (answeredQuestions.length === 0) {
      return transcript
    }

    const clarificationContext = answeredQuestions
      .map((question) => `- ${question.question}\n  Answer: ${question.answer.trim()}`)
      .join('\n')

    return `${transcript.trim()}\n\nUser clarification answers:\n${clarificationContext}`
  }

  const requestClarification = async () => {
    const trimmedTranscript = transcript.trim()

    if (!trimmedTranscript || isBusy) {
      return
    }

    setClarificationStatus('analyzing')
    setClarificationError(null)

    try {
      const response = await analyzeClarification({ transcript: trimmedTranscript })

      if (!response.has_gaps || response.questions.length === 0) {
        setClarificationStatus('idle')
        setClarificationQuestions([])
        startPlanning(trimmedTranscript)
        return
      }

      setClarificationQuestions(
        response.questions.map((question) => ({
          ...question,
          answer: '',
        })),
      )
      setClarificationStatus('questions')
    } catch (error) {
      setClarificationError(
        error instanceof Error
          ? error.message
          : 'Clarification check failed. You can still generate a sprint plan.',
      )
      setClarificationStatus('error')
    }
  }

  const updateClarificationAnswer = (field: string, answer: string) => {
    setClarificationQuestions((questions) =>
      questions.map((question) =>
        question.field === field ? { ...question, answer } : question,
      ),
    )
  }

  const continueWithAnswers = () => {
    setClarificationStatus('idle')
    startPlanning(buildClarifiedTranscript())
  }

  const skipClarification = () => {
    setClarificationStatus('idle')
    startPlanning(transcript.trim())
  }

  return (
    <div className="flex h-full min-h-0 flex-col overflow-y-auto scrollbar-hidden">
      <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5 mb-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Workspace</p>
            <h1 className="mt-2 text-2xl font-semibold text-slate-100">{projectName}</h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-400">{statusCopy}</p>
          </div>
          <div className="rounded-3xl bg-slate-950 px-4 py-3 text-sm text-slate-300 ring-1 ring-slate-700">
            Updated {updatedAt}
          </div>
        </div>
        <TranscriptInput
          transcript={transcript}
          onTranscriptChange={updateTranscript}
          onGenerate={() => void requestClarification()}
          onCancel={cancel}
          onRetry={() => void retry()}
          disabled={isBusy}
          canCancel={workflow.canCancel}
          canRetry={workflow.canRetry}
          status={workflow.status}
          error={workflow.error}
        />
      </div>

      <div className="flex-1 min-h-0 pr-1 scrollbar-hidden space-y-6 pt-1">
        {(clarificationStatus === 'analyzing' || clarificationStatus === 'questions' || clarificationStatus === 'error') && (
          <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Clarification</p>
                <h2 className="mt-2 text-lg font-semibold text-slate-100">Answer before planning</h2>
                <p className="mt-2 max-w-2xl text-sm text-slate-400">
                  These questions are optional. Add answers for sharper planning, or continue with the transcript as-is.
                </p>
              </div>
              <span className="rounded-full bg-slate-950 px-3 py-1 text-xs uppercase tracking-[0.24em] text-slate-400">
                Optional
              </span>
            </div>

            {clarificationStatus === 'analyzing' && (
              <div className="mt-4 rounded-2xl border border-slate-800 bg-slate-950/80 px-4 py-3 text-sm text-slate-300">
                Reviewing transcript for missing planning context...
              </div>
            )}

            {clarificationStatus === 'error' && (
              <div className="mt-4 space-y-4">
                <div className="rounded-2xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-100">
                  {clarificationError}
                </div>
                <button
                  type="button"
                  onClick={skipClarification}
                  className="rounded-2xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
                >
                  Continue planning
                </button>
              </div>
            )}

            {clarificationStatus === 'questions' && (
              <div className="mt-5 space-y-4">
                {clarificationQuestions.map((question) => (
                  <label key={question.field} className="block rounded-2xl border border-slate-800 bg-slate-950/80 p-4">
                    <span className="block text-sm font-semibold text-slate-100">{question.question}</span>
                    <textarea
                      value={question.answer}
                      onChange={(event) => updateClarificationAnswer(question.field, event.target.value)}
                      rows={3}
                      className="mt-3 w-full rounded-2xl border border-slate-800 bg-slate-900/90 px-4 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
                      placeholder="Optional answer..."
                    />
                  </label>
                ))}
                <div className="flex flex-wrap justify-end gap-2">
                  <button
                    type="button"
                    onClick={skipClarification}
                    className="rounded-2xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm font-semibold text-slate-200 transition hover:border-slate-500"
                  >
                    Skip questions
                  </button>
                  <button
                    type="button"
                    onClick={continueWithAnswers}
                    className="rounded-2xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
                  >
                    Continue with answers
                  </button>
                </div>
              </div>
            )}
          </section>
        )}

        <WorkflowProgress workflow={workflow} />

        <AnimatePresence mode="wait">
          {showWorkspace && (
            <motion.div
              key="workspace-live"
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.35, ease: 'easeOut' }}
              className="space-y-6"
            >
              <ReasoningTimeline events={reasoningEvents} isStreaming={isGenerating && !workspace} />
              <SprintBoard sprints={sprints} isPending={isGenerating || workflow.status === 'hydrating'} />
            </motion.div>
          )}
        </AnimatePresence>

        {!showWorkspace && (
          <div className="rounded-3xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
            The sprint canvas will populate after the backend returns a persisted workspace.
          </div>
        )}
      </div>
    </div>
  )
}
