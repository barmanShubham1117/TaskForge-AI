import { BriefcaseBusiness, Clock, Sparkles } from 'lucide-react'
import type { Employee } from '../../types/employee'

interface EmployeeDetailsCardProps {
  employee: Employee | null
}

export default function EmployeeDetailsCard({ employee }: EmployeeDetailsCardProps) {
  if (!employee) {
    return (
      <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 text-sm text-slate-400">
        Select an employee or create a new profile.
      </section>
    )
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm text-slate-400">Selected Profile</p>
          <h3 className="text-base font-semibold text-slate-100">{employee.name}</h3>
        </div>
        <span className="rounded-md border border-slate-700 px-2 py-1 font-mono text-xs text-slate-300">
          {employee.id}
        </span>
      </div>
      <div className="mt-4 grid gap-2 text-sm text-slate-300 md:grid-cols-3">
        <span className="inline-flex items-center gap-2">
          <BriefcaseBusiness className="h-4 w-4 text-cyan-300" />
          {employee.designation}
        </span>
        <span className="inline-flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-violet-300" />
          {employee.experience_years} yrs
        </span>
        <span className="inline-flex items-center gap-2">
          <Clock className="h-4 w-4 text-emerald-300" />
          {employee.availability}
        </span>
      </div>
    </section>
  )
}
