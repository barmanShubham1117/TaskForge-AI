import { X } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Button } from '../ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'
import EmployeeDeleteDialog from './EmployeeDeleteDialog'
import EmployeeDetailsCard from './EmployeeDetailsCard'
import EmployeeForm, {
  emptyEmployeeForm,
  employeeToForm,
  mergeExtractionIntoForm,
  type EmployeeFormState,
} from './EmployeeForm'
import EmployeeListPanel from './EmployeeListPanel'
import EmployeeVoiceInput from './EmployeeVoiceInput'
import {
  createEmployee,
  deleteEmployee,
  listEmployees,
  updateEmployee,
} from '../../services/employees/employeeApi'
import type { Employee } from '../../types/employee'

interface EmployeeManagementModalProps {
  open: boolean
  onClose: () => void
}

export default function EmployeeManagementModal({ open, onClose }: EmployeeManagementModalProps) {
  const [employees, setEmployees] = useState<Employee[]>([])
  const [selectedEmployee, setSelectedEmployee] = useState<Employee | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<Employee | null>(null)
  const [form, setForm] = useState<EmployeeFormState>(emptyEmployeeForm)
  const [mode, setMode] = useState<'create' | 'edit'>('create')
  const [search, setSearch] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [voiceAdditionalInfo, setVoiceAdditionalInfo] = useState<string | null>(null)

  const filteredEmployees = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return employees
    return employees.filter((employee) =>
      [employee.name, employee.designation, employee.skills.join(' ')].join(' ').toLowerCase().includes(query),
    )
  }, [employees, search])

  const refreshEmployees = async (signal?: AbortSignal) => {
    setIsLoading(true)
    setError(null)
    try {
      const nextEmployees = await listEmployees(signal)
      setEmployees(nextEmployees)
      if (selectedEmployee) {
        setSelectedEmployee(nextEmployees.find((employee) => employee.id === selectedEmployee.id) ?? null)
      }
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : 'Failed to load employees.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    if (!open) return undefined
    const controller = new AbortController()
    void refreshEmployees(controller.signal)
    return () => controller.abort()
  }, [open])

  useEffect(() => {
    if (!open) return undefined
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose, open])

  if (!open) return null

  const startCreate = () => {
    setMode('create')
    setSelectedEmployee(null)
    setForm(emptyEmployeeForm())
    setVoiceAdditionalInfo(null)
    setError(null)
  }

  const startEdit = (employee: Employee) => {
    setMode('edit')
    setSelectedEmployee(employee)
    setForm(employeeToForm(employee))
    setVoiceAdditionalInfo(null)
    setError(null)
  }

  const submit = async () => {
    try {
      setIsSaving(true)
      setError(null)
      const employeePayload =
        voiceAdditionalInfo !== null
          ? { ...form, additional_info: voiceAdditionalInfo }
          : form
      const saved =
        mode === 'create'
          ? await createEmployee(employeePayload)
          : await updateEmployee(selectedEmployee?.id ?? form.id ?? '', employeePayload)
      await refreshEmployees()
      setMode('edit')
      setSelectedEmployee(saved)
      setForm(employeeToForm(saved))
      setVoiceAdditionalInfo(null)
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : 'Failed to save employee.')
    } finally {
      setIsSaving(false)
    }
  }

  const confirmDelete = async () => {
    if (!deleteTarget) return
    try {
      setIsDeleting(true)
      setDeleteError(null)
      await deleteEmployee(deleteTarget.id)
      await refreshEmployees()
      if (selectedEmployee?.id === deleteTarget.id) startCreate()
      setDeleteTarget(null)
    } catch (caughtError) {
      setDeleteError(caughtError instanceof Error ? caughtError.message : 'Failed to delete employee.')
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/85 p-3 backdrop-blur-md md:p-6">
      <section
        aria-label="Employee Management"
        aria-modal="true"
        className="mx-auto flex h-full max-h-[900px] max-w-6xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl shadow-slate-950/70"
        role="dialog"
      >
        <header className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-100">Employee Management</h2>
            <p className="text-sm text-slate-400">Manage planning profiles and assignment retrieval data.</p>
          </div>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button aria-label="Close employee management" size="icon" type="button" variant="ghost" onClick={onClose}>
                <X className="h-5 w-5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Close employee management</TooltipContent>
          </Tooltip>
        </header>

        <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
          <EmployeeListPanel
            employees={filteredEmployees}
            isLoading={isLoading}
            search={search}
            selectedEmployeeId={selectedEmployee?.id ?? null}
            onDeleteEmployee={setDeleteTarget}
            onEditEmployee={startEdit}
            onNewEmployee={startCreate}
            onSearchChange={setSearch}
            onSelectEmployee={(employee) => {
              setSelectedEmployee(employee)
              startEdit(employee)
            }}
          />

          <main className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 lg:w-[70%]">
            <EmployeeDetailsCard employee={selectedEmployee} />
            <EmployeeVoiceInput
              existingEmployee={selectedEmployee}
              onExtracted={(result) => {
                setForm((current) => mergeExtractionIntoForm(current, result))
                setVoiceAdditionalInfo(result.additional_info.trim() ? result.additional_info : null)
                setError(null)
              }}
            />
            <EmployeeForm
              error={error}
              isSaving={isSaving}
              mode={mode}
              selectedEmployee={selectedEmployee}
              value={form}
              onCancel={startCreate}
              onChange={setForm}
              onSubmit={submit}
            />
          </main>
        </div>
      </section>
      <EmployeeDeleteDialog
        employee={deleteTarget}
        error={deleteError}
        isDeleting={isDeleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
      />
    </div>
  )
}
