import type { EvaluationSummary } from '../types/EvaluationSummary'

export const ratioToPercent = (value: number) => Math.round(Math.max(0, Math.min(1, value)) * 100)

export const scoreToPercent = (value: number) => Math.round(Math.max(0, Math.min(100, value)))

export const workloadStdDevToHealthPercent = (value: number) => {
  const safeValue = Math.max(0, value)
  return Math.round((1 / (1 + safeValue)) * 100)
}

export interface EvaluationMetricDisplay {
  key: keyof EvaluationSummary
  label: string
  valueLabel: string
  barPercent: number
  tooltip: string
}

export const buildEvaluationMetricDisplays = (evaluation: EvaluationSummary): EvaluationMetricDisplay[] => [
  {
    key: 'context_relevance',
    label: 'Context relevance',
    valueLabel: `${ratioToPercent(evaluation.context_relevance)}%`,
    barPercent: ratioToPercent(evaluation.context_relevance),
    tooltip: 'How well retrieved employee context matches the planned work.',
  },
  {
    key: 'assignment_confidence',
    label: 'Assignment confidence',
    valueLabel: `${ratioToPercent(evaluation.assignment_confidence)}%`,
    barPercent: ratioToPercent(evaluation.assignment_confidence),
    tooltip: 'Estimated fit between assigned employees, task skills, workload, and retrieval signals.',
  },
  {
    key: 'retrieval_precision',
    label: 'Retrieval precision',
    valueLabel: `${ratioToPercent(evaluation.retrieval_precision)}%`,
    barPercent: ratioToPercent(evaluation.retrieval_precision),
    tooltip: 'Share of retrieved employee profiles that were useful for task assignment.',
  },
  {
    key: 'sprint_balance',
    label: 'Sprint balance',
    valueLabel: `${scoreToPercent(evaluation.sprint_balance)}%`,
    barPercent: scoreToPercent(evaluation.sprint_balance),
    tooltip: 'How evenly story-point load is distributed across generated sprints.',
  },
  {
    key: 'workload_distribution',
    label: 'Workload variance',
    valueLabel: `${evaluation.workload_distribution.toFixed(1)} pts`,
    barPercent: workloadStdDevToHealthPercent(evaluation.workload_distribution),
    tooltip: 'Story-point variance across assigned employees. Lower variance means healthier distribution.',
  },
]

