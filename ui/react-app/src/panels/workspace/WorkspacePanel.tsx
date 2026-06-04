import { AnimatePresence, motion } from 'framer-motion'
import { useMemo, useState } from 'react'
import TranscriptInput from '../../components/workspace/TranscriptInput'
import ReasoningTimeline from '../../components/workspace/ReasoningTimeline'
import SprintBoard from '../../components/workspace/SprintBoard'
import WorkflowProgress from '../../components/workspace/WorkflowProgress'
import { useGenerateSprintPlan } from '../../hooks/useGenerateSprintPlan'
import { useWorkspace } from '../../hooks/useWorkspace'

export default function WorkspacePanel() {
  const [transcript, setTranscript] = useState(
    'Generate a Phase 2 sprint plan for TaskForge AI. Include backend SSE integration, typed React state, workspace hydration, reasoning visibility, evaluation widgets, and cancellation support.',
  )
  const { workspace, workflow } = useWorkspace()
  const { cancel, isGenerating, retry, start } = useGenerateSprintPlan()

  const projectName = workspace?.plan.project_name ?? 'Sprint Planning Workspace'
  const updatedAt = workspace?.metadata.updated_at ?? 'No generated workspace yet'
  const reasoningEvents = workspace?.reasoning ?? workflow.streamedReasoning
  const sprints = workspace?.plan.sprints ?? []
  const showWorkspace = workspace !== null || isGenerating || workflow.status === 'hydrating'

  const statusCopy = useMemo(() => {
    if (workflow.status === 'hydrating') {
      return 'Restoring the previous planning workspace.'
    }

    if (isGenerating) {
      return 'Streaming backend planning progress in real time.'
    }

    if (workspace) {
      return 'Workspace is backed by the persisted backend state.'
    }

    return 'Paste a transcript to generate a real backend sprint plan.'
  }, [isGenerating, workflow.status, workspace])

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
          onTranscriptChange={setTranscript}
          onGenerate={() => void start(transcript)}
          onCancel={cancel}
          onRetry={() => void retry()}
          disabled={isGenerating || workflow.status === 'hydrating'}
          canCancel={workflow.canCancel}
          canRetry={workflow.canRetry}
          status={workflow.status}
          error={workflow.error}
        />
      </div>

      <div className="flex-1 min-h-0 pr-1 scrollbar-hidden space-y-6 pt-1">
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
