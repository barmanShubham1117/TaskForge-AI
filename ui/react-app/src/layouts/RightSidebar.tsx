import ConfidenceWidget from '../components/metrics/ConfidenceWidget'
import EvaluationWidget from '../components/metrics/EvaluationWidget'
import RepairActionsPanel from '../components/warnings/RepairActionsPanel'
import WarningsWidget from '../components/warnings/WarningsWidget'
import WorkspaceStatsWidget from '../components/metrics/WorkspaceStatsWidget'

export default function RightSidebar() {
  return (
    <aside className="hidden h-[calc(100vh-4rem)] min-h-[720px] rounded-3xl border border-slate-800 bg-slate-950/85 p-4 shadow-xl xl:flex xl:w-[320px] xl:flex-col overflow-hidden">
      <div className="sticky top-24 h-[calc(100vh-6rem)] overflow-hidden">
        <div className="flex h-full flex-col gap-4 overflow-y-auto pr-2 scrollbar-hidden">
          <ConfidenceWidget />
          <EvaluationWidget />
          <RepairActionsPanel />
          <WarningsWidget />
          <WorkspaceStatsWidget />
        </div>
      </div>
    </aside>
  )
}
