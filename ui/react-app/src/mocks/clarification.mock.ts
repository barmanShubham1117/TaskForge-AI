import type { ClarificationQuestion } from '../types/clarification'

const clarificationQuestions: ClarificationQuestion[] = [
  {
    id: 'clar-1',
    category: 'timeline',
    question: 'What is the expected project timeline and release cadence?',
    required: true,
  },
  {
    id: 'clar-2',
    category: 'tech_stack',
    question: 'Which technology stack should be preferred for backend, frontend, and integrations?',
    required: true,
  },
  {
    id: 'clar-3',
    category: 'priority',
    question: 'Which features are highest priority for the next sprint versus backlog?',
    required: true,
  },
]

export default clarificationQuestions
