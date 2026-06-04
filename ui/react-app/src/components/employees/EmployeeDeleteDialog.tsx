import { AlertTriangle } from 'lucide-react'
import { Button } from '../ui/button'
import type { Employee } from '../../types/employee'

const secondaryButtonClass =
  'border-slate-700 bg-slate-900 text-slate-100 hover:border-slate-600 hover:bg-slate-800 hover:text-white'

interface EmployeeDeleteDialogProps {
  employee: Employee | null
  isDeleting: boolean
  error: string | null
  onCancel: () => void
  onConfirm: () => void
}

export default function EmployeeDeleteDialog({
  employee,
  isDeleting,
  error,
  onCancel,
  onConfirm,
}: EmployeeDeleteDialogProps) {
  if (!employee) return null

  return (
    <div className="fixed inset-0 z-[70] grid place-items-center bg-slate-950/80 px-4 backdrop-blur-sm">
      <section
        aria-modal="true"
        className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-5 shadow-2xl shadow-slate-950/60"
        role="alertdialog"
      >
        <div className="flex items-start gap-3">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-red-950/50 text-red-300 ring-1 ring-red-900/70">
            <AlertTriangle className="h-5 w-5" />
          </span>
          <div>
            <h2 className="text-base font-semibold text-slate-100">Delete Employee?</h2>
            <p className="mt-1 text-sm text-slate-400">This action cannot be undone.</p>
            <p className="mt-3 text-sm font-medium text-slate-200">{employee.name}</p>
          </div>
        </div>
        {error ? <p className="mt-4 text-sm text-red-300">{error}</p> : null}
        <div className="mt-5 flex justify-end gap-2">
          <Button className={secondaryButtonClass} type="button" variant="outline" onClick={onCancel}>
            Cancel
          </Button>
          <Button
            className="border-red-700 bg-red-900/70 text-red-50 hover:border-red-500 hover:bg-red-800 hover:text-white disabled:text-red-200/50"
            type="button"
            variant="destructive"
            disabled={isDeleting}
            onClick={onConfirm}
          >
            {isDeleting ? 'Deleting...' : 'Delete'}
          </Button>
        </div>
      </section>
    </div>
  )
}
