import WorkspacePanel from '../panels/workspace/WorkspacePanel'

export default function WorkspaceContainer() {
  return (
    <main className="flex h-[calc(100vh-4rem)] min-h-0 flex-col rounded-3xl border border-slate-800 bg-slate-950/85 p-4 shadow-xl overflow-hidden">
      <WorkspacePanel />
    </main>
  )
}
