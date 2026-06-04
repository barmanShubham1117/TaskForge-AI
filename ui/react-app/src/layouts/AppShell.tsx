import LeftSidebar from './LeftSidebar'
import WorkspaceContainer from './WorkspaceContainer'
import RightSidebar from './RightSidebar'
import TopBar from './TopBar'
import { useWorkspaceHydration } from '../hooks/useWorkspaceHydration'

export default function AppShell() {
  useWorkspaceHydration()

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <TopBar />
      <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-[1700px] flex-col gap-4 px-4 pb-4 pt-3 xl:px-8">
        <div className="flex h-[calc(100vh-4rem)] min-h-0 gap-4">
          <div className="hidden xl:block xl:flex-[0_0_280px] xl:max-w-[280px] xl:min-w-[280px]">
            <LeftSidebar />
          </div>
          <div className="flex min-w-0 flex-1 min-h-0">
            <WorkspaceContainer />
          </div>
          <div className="hidden xl:block xl:flex-[0_0_320px] xl:max-w-[320px] xl:min-w-[320px]">
            <RightSidebar />
          </div>
        </div>
      </div>
    </div>
  )
}
