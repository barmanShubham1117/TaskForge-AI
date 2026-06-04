import { Plus, Save, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Button } from '../ui/button'
import { Input } from '../ui/input'
import type { AvailabilityLevel, Employee, EmployeeExtractResult, EmployeePayload } from '../../types/employee'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'

export type EmployeeFormState = EmployeePayload & { id?: string }

interface EmployeeFormProps {
  mode: 'create' | 'edit'
  value: EmployeeFormState
  selectedEmployee: Employee | null
  isSaving: boolean
  error: string | null
  onChange: (value: EmployeeFormState) => void
  onSubmit: () => void
  onCancel: () => void
}

export const emptyEmployeeForm = (): EmployeeFormState => ({
  name: '',
  designation: '',
  experience_years: 0,
  availability: 'High',
  skills: [],
})

export const employeeToForm = (employee: Employee): EmployeeFormState => ({
  name: employee.name,
  designation: employee.designation,
  experience_years: employee.experience_years,
  availability: employee.availability,
  skills: employee.skills,
  id: employee.id,
})

export const mergeExtractionIntoForm = (
  current: EmployeeFormState,
  extracted: EmployeeExtractResult,
): EmployeeFormState => ({
  ...current,
  name: extracted.name ?? current.name,
  designation: extracted.designation ?? current.designation,
  experience_years: extracted.experience_years ?? current.experience_years,
  availability: extracted.availability ?? current.availability,
  skills: extracted.skills.length > 0 ? extracted.skills : current.skills,
})

const availabilityLevels: AvailabilityLevel[] = ['High', 'Medium', 'Low']
const secondaryButtonClass =
  'border-slate-700 bg-slate-900 text-slate-100 hover:border-slate-600 hover:bg-slate-800 hover:text-white disabled:text-slate-500'
const primaryButtonClass =
  'border-cyan-700 bg-cyan-900/70 text-cyan-50 hover:border-cyan-500 hover:bg-cyan-800 hover:text-white disabled:text-cyan-200/50'

export default function EmployeeForm({
  mode,
  value,
  selectedEmployee,
  isSaving,
  error,
  onChange,
  onSubmit,
  onCancel,
}: EmployeeFormProps) {
  const [skillDraft, setSkillDraft] = useState('')

  const validationError = useMemo(() => {
    if (!value.name.trim()) return 'Employee name is required.'
    if (!value.designation.trim()) return 'Designation is required.'
    if (value.experience_years < 0 || value.experience_years > 50) return 'Experience must be between 0 and 50.'
    if (!availabilityLevels.includes(value.availability)) return 'Availability must be High, Medium, or Low.'
    if (value.skills.length < 1) return 'Add at least one skill.'
    return null
  }, [value])

  const setField = <Key extends keyof EmployeeFormState>(key: Key, nextValue: EmployeeFormState[Key]) => {
    onChange({ ...value, [key]: nextValue })
  }

  const addSkill = () => {
    const skill = skillDraft.trim()
    if (!skill) return
    const exists = value.skills.some((item) => item.toLowerCase() === skill.toLowerCase())
    if (!exists) {
      onChange({ ...value, skills: [...value.skills, skill] })
    }
    setSkillDraft('')
  }

  const removeSkill = (skill: string) => {
    onChange({ ...value, skills: value.skills.filter((item) => item !== skill) })
  }

  return (
    <section className="space-y-4">
      <div className="grid gap-3 md:grid-cols-2">
        {mode === 'edit' ? (
          <label className="space-y-1 text-sm text-slate-300">
            <span>Employee ID</span>
            <Input
              disabled
              className="border-slate-700 bg-slate-950/80 font-mono text-slate-400"
              value={selectedEmployee?.id ?? value.id ?? ''}
            />
          </label>
        ) : null}
        <label className="space-y-1 text-sm text-slate-300">
          <span>Employee Name</span>
          <Input
            className="border-slate-700 bg-slate-900/80 text-slate-100"
            value={value.name}
            onChange={(event) => setField('name', event.target.value)}
          />
        </label>
        <label className="space-y-1 text-sm text-slate-300">
          <span>Designation</span>
          <Input
            className="border-slate-700 bg-slate-900/80 text-slate-100"
            value={value.designation}
            onChange={(event) => setField('designation', event.target.value)}
          />
        </label>
        <label className="space-y-1 text-sm text-slate-300">
          <span>Experience Years</span>
          <Input
            className="border-slate-700 bg-slate-900/80 text-slate-100"
            max={50}
            min={0}
            type="number"
            value={value.experience_years}
            onChange={(event) => setField('experience_years', Number(event.target.value))}
          />
        </label>
        <div className="space-y-1 text-sm text-slate-300">
          <span>Availability</span>
          <div className="grid grid-cols-3 gap-2">
          {availabilityLevels.map((level) => (
              <Button
                className={
                  value.availability === level
                    ? 'border-cyan-600 bg-cyan-900/70 text-cyan-50 hover:bg-cyan-800 hover:text-white'
                    : secondaryButtonClass
                }
                key={level}
                type="button"
                variant="outline"
                onClick={() => setField('availability', level)}
              >
                {level}
              </Button>
            ))}
          </div>
        </div>
      </div>

      <div className="space-y-2">
        <label className="text-sm text-slate-300" htmlFor="employee-skill-input">
          Skills
        </label>
        <div className="flex gap-2">
          <Input
            className="border-slate-700 bg-slate-900/80 text-slate-100"
            id="employee-skill-input"
            value={skillDraft}
            onChange={(event) => setSkillDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                addSkill()
              }
            }}
          />
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                aria-label="Add skill"
                className={secondaryButtonClass}
                size="icon"
                type="button"
                variant="outline"
                onClick={addSkill}
              >
                <Plus className="h-4 w-4" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Add this skill to the profile</TooltipContent>
          </Tooltip>
        </div>
        <div className="flex min-h-10 flex-wrap gap-2 rounded-xl border border-slate-800 bg-slate-950/60 p-2">
          {value.skills.map((skill) => (
            <span
              className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-200"
              key={skill}
            >
              {skill}
              <Tooltip>
                <TooltipTrigger asChild>
                  <button aria-label={`Remove ${skill}`} type="button" onClick={() => removeSkill(skill)}>
                    <X className="h-3 w-3" />
                  </button>
                </TooltipTrigger>
                <TooltipContent>Remove {skill}</TooltipContent>
              </Tooltip>
            </span>
          ))}
          {value.skills.length === 0 ? <span className="text-sm text-slate-500">No skills added</span> : null}
        </div>
      </div>

      {error ?? validationError ? <p className="text-sm text-red-300">{error ?? validationError}</p> : null}

      <div className="flex justify-end gap-2">
        <Button className={secondaryButtonClass} type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button
          className={primaryButtonClass}
          disabled={isSaving || validationError !== null}
          type="button"
          onClick={onSubmit}
        >
          <Save className="h-4 w-4" />
          {isSaving ? 'Saving...' : mode === 'create' ? 'Create Employee' : 'Save Changes'}
        </Button>
      </div>
    </section>
  )
}
