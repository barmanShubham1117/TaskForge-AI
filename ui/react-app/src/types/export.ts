export type ExportProvider = 'trello'

export type ExportMode =
  | 'CREATE_NEW_BOARD'
  | 'APPEND_TO_EXISTING_BOARD'
  | 'DRY_RUN'

export type ExportStatus =
  | 'pending'
  | 'validating'
  | 'in_progress'
  | 'completed'
  | 'partial_success'
  | 'failed'
  | 'cancelled'
  | 'validation_failed'

export interface TrelloCredentialsInput {
  api_key: string
  token: string
}

export interface TrelloExportOptions {
  board_name?: string | null
  include_reasoning_summary: boolean
  include_dependencies: boolean
  include_story_points: boolean
  include_priority: boolean
  include_assignee: boolean
  card_label_strategy: 'none' | 'priority'
  failure_policy: 'fail_fast' | 'continue_cards'
  idempotency_key?: string | null
}

export interface TrelloExportRequest {
  provider: 'trello'
  mode: ExportMode
  credentials: TrelloCredentialsInput
  options: TrelloExportOptions
}

export interface ExportError {
  code: string
  message: string
  target: Record<string, unknown>
  recoverable: boolean
}

export interface ExportSummary {
  sprints_total?: number
  sprints_exported?: number
  tasks_total?: number
  cards_created: number
  cards_failed: number
}

export interface ExportBoardRef {
  id: string
  name: string
  url: string | null
}

export interface ExportHistoryRecord {
  export_id: string
  provider: ExportProvider
  status: ExportStatus
  mode: ExportMode
  started_at: string
  completed_at: string | null
  board?: ExportBoardRef | null
  summary: ExportSummary
  errors: ExportError[]
}

export interface ExportResult extends ExportHistoryRecord {
  lists?: unknown[]
  cards?: unknown[]
}

export interface ExportApiResponse {
  success: boolean
  data: ExportResult | null
  warnings: unknown[]
  errors: ExportError[]
  metadata: Record<string, unknown>
}

export interface ExportValidationResponse {
  success: boolean
  data: {
    workspace_id: string
    provider: ExportProvider
    ready: boolean
    preview: {
      board_name: string
      sprint_count: number
      task_count: number
      estimated_cards: number
    }
    checks: Array<{
      code: string
      status: 'passed' | 'warning' | 'failed'
      message: string
      target: Record<string, unknown>
    }>
  } | null
  warnings: unknown[]
  errors: ExportError[]
  metadata: Record<string, unknown>
}

export interface ExportProgressPayload {
  export_id?: string | null
  provider?: ExportProvider
  status?: ExportStatus
  stage?: string
  message?: string
  completed_units?: number
  total_units?: number
  percent?: number
  board?: ExportBoardRef | null
  summary?: ExportSummary
  errors?: ExportError[]
}
