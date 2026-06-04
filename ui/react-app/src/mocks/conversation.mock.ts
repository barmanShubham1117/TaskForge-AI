export type ConversationMessage = {
  id: string
  type: 'user' | 'ai' | 'operation'
  title?: string
  content: string
}

const conversation: ConversationMessage[] = [
  {
    id: 'msg-1',
    type: 'ai',
    title: 'AI Summary',
    content: 'The workspace is ready and mock data is rendering from the Phase 2 contract model.',
  },
  {
    id: 'msg-2',
    type: 'user',
    content: 'Move API tasks to Sprint 2.',
  },
  {
    id: 'msg-3',
    type: 'operation',
    content: 'Task T-7 moved to Sprint 2',
  },
  {
    id: 'msg-4',
    type: 'ai',
    title: 'Plan update',
    content: 'Sprint 2 now contains the frontend and board delivery tasks, keeping the backlog aligned.',
  },
]

export default conversation
