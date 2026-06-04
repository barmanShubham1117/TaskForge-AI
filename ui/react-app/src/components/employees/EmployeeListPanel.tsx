import { Edit3, Eye, Search, Trash2, UserPlus } from 'lucide-react'
import { Button } from '../ui/button'
import { Input } from '../ui/input'
import type { Employee } from '../../types/employee'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

interface EmployeeListPanelProps {
  employees: Employee[]
  selectedEmployeeId: string | null
  search: string
  isLoading: boolean
  onSearchChange: (value: string) => void
  onNewEmployee: () => void
  onSelectEmployee: (employee: Employee) => void
  onEditEmployee: (employee: Employee) => void
  onDeleteEmployee: (employee: Employee) => void
}

export default function EmployeeListPanel({
  employees,
  selectedEmployeeId,
  search,
  isLoading,
  onSearchChange,
  onNewEmployee,
  onSelectEmployee,
  onEditEmployee,
  onDeleteEmployee,
}: EmployeeListPanelProps) {
  return (
    <aside className="flex min-h-0 flex-col border-b border-slate-800 bg-slate-950/50 lg:w-[30%] lg:border-b-0 lg:border-r">
      <div className="space-y-3 p-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2 h-4 w-4 text-slate-500" />
          <Input
            aria-label="Search employees"
            className="border-slate-700 bg-slate-900/80 pl-8 text-slate-100"
            placeholder="Search employees"
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </div>
        <Button className="w-full" type="button" onClick={onNewEmployee}>
          <UserPlus className="h-4 w-4" />
          New Employee
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-3 pb-4">
        {isLoading ? (
          <p className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-sm text-slate-400">
            Loading employees...
          </p>
        ) : null}
        {!isLoading && employees.length === 0 ? (
          <p className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-sm text-slate-400">
            No employees found.
          </p>
        ) : null}
        <div className="space-y-2">
          {employees.map((employee) => (
            <article
              className={`rounded-xl border p-3 transition ${
                selectedEmployeeId === employee.id
                  ? 'border-cyan-700 bg-cyan-950/20'
                  : 'border-slate-800 bg-slate-900/60 hover:border-slate-700'
              }`}
              key={employee.id}
            >
              <div className="flex items-start justify-between gap-2">
                <button className="min-w-0 text-left" type="button" onClick={() => onSelectEmployee(employee)}>
                  <p className="truncate text-sm font-semibold text-slate-100">{employee.name}</p>
                  <p className="truncate text-xs text-slate-400">{employee.designation}</p>
                  <p className="mt-1 text-xs text-slate-500">{employee.experience_years} years experience</p>
                </button>
                <div className="flex shrink-0 gap-1">
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        aria-label={`View ${employee.name}`}
                        size="icon-xs"
                        type="button"
                        variant="ghost"
                        onClick={() => onSelectEmployee(employee)}
                      >
                        <Eye className="h-3.5 w-3.5" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>View {employee.name}</TooltipContent>
                  </Tooltip>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        aria-label={`Edit ${employee.name}`}
                        size="icon-xs"
                        type="button"
                        variant="ghost"
                        onClick={() => onEditEmployee(employee)}
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>Edit {employee.name}</TooltipContent>
                  </Tooltip>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        aria-label={`Delete ${employee.name}`}
                        size="icon-xs"
                        type="button"
                        variant="ghost"
                        onClick={() => onDeleteEmployee(employee)}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>Delete {employee.name}</TooltipContent>
                  </Tooltip>
                </div>
              </div>
            </article>
          ))}
        </div>
      </div>
    </aside>
  )
}
