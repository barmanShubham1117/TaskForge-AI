interface ClarificationProgressProps {
  currentStep: number
  totalSteps: number
}

const stepLabels = ['Analysis', 'Questions', 'Summary']

export default function ClarificationProgress({ currentStep, totalSteps }: ClarificationProgressProps) {
  return (
    <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-4">
      <div className="mb-3 flex items-center justify-between gap-4 text-sm text-slate-400">
        <span>Clarification progress</span>
        <span>{currentStep}/{totalSteps}</span>
      </div>
      <div className="space-y-3">
        {stepLabels.slice(0, totalSteps).map((label, index) => (
          <div key={label} className="flex items-center gap-3">
            <div
              className={`flex h-9 w-9 items-center justify-center rounded-full text-xs font-semibold ${
                index + 1 <= currentStep
                  ? 'bg-cyan-500 text-slate-950'
                  : 'border border-slate-800 bg-slate-950 text-slate-500'
              }`}
            >
              {index + 1}
            </div>
            <div>
              <p className="text-sm text-slate-100">{label}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
