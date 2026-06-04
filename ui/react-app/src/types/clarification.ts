export type ClarificationCategory = 'timeline' | 'tech_stack' | 'priority' | 'scope'

export interface ClarificationQuestion {
  id: string
  category: ClarificationCategory
  question: string
  answer?: string
  required: boolean
}

export interface ClarificationSession {
  transcript: string
  questions: ClarificationQuestion[]
  completed: boolean
  summary?: string
}
