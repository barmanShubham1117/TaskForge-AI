import TranscriptInput from '../../components/workspace/TranscriptInput'
import ReasoningTimeline from '../../components/workspace/ReasoningTimeline'
import ConversationThread from '../../components/workspace/ConversationThread'
import SprintBoard from '../../components/workspace/SprintBoard'
import workspaceMock from '../../mocks/workspace.mock'
import conversation from '../../mocks/conversation.mock'
import reasoning from '../../mocks/reasoning.mock'

export default function WorkspacePanel() {
  return (
    <>
    <div className="flex h-full min-h-0 flex-col overflow-y-auto scrollbar-hidden">
      <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5 mb-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Workspace</p>
            <h1 className="mt-2 text-2xl font-semibold text-slate-100">{workspaceMock.plan.project_name}</h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-400">Use the transcript input to simulate plan generation and review the resulting workspace experience.</p>
          </div>
          <div className="rounded-3xl bg-slate-950 px-4 py-3 text-sm text-slate-300 ring-1 ring-slate-700">
            Updated {workspaceMock.metadata.updated_at}
          </div>
        </div>
        <TranscriptInput />
      </div>

      <div className="flex-1 min-h-0 pr-1 scrollbar-hidden space-y-6 pt-1">
        <ReasoningTimeline events={reasoning} />
        <ConversationThread messages={conversation} />
        <SprintBoard sprints={workspaceMock.plan.sprints} />
      </div>

    </div>
    </>
  )
}
