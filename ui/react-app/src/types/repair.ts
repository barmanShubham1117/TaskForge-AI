import type { ApiErrorResponse } from './api'
import type { RepairAction } from './RepairAction'
import type { WorkspaceState } from './WorkspaceState'

export type RepairType =
  | 'RERANK_ASSIGNMENT'
  | 'REBALANCE_SPRINT'
  | 'REPAIR_DEPENDENCIES'
  | 'ADD_QA_OWNERSHIP'
  | 'MARK_REVIEW_REQUIRED'

export type RepairStatus =
  | 'candidate'
  | 'applied'
  | 'no_safe_change'
  | 'needs_confirmation'
  | 'unsupported'
  | 'failed'

export interface RepairTarget {
  task_id?: string | null
  sprint_id?: string | null
  source_sprint_id?: string | null
  target_sprint_id?: string | null
  task_ids?: string[]
  reason?: string | null
}

export interface RepairCandidate {
  repair_id: string
  repair_type: RepairType
  severity: 'info' | 'warning' | 'critical'
  target: RepairTarget
  triggered_by: string[]
  title: string
  summary: string
  estimated_impact: Record<string, unknown>
  requires_confirmation: boolean
}

export interface ListRepairCandidatesResponse {
  success: boolean
  workspace_id: string
  repairs: RepairCandidate[]
  warnings: unknown[]
  errors: ApiErrorResponse[]
  metadata: {
    evaluation_refreshed?: boolean
    validation_refreshed?: boolean
    repair_count?: number
  }
}

export interface ApplyRepairRequest {
  repair_type: RepairType
  repair_id?: string
  target: RepairTarget
}

export interface ApplyRepairResponse {
  success: boolean
  workspace: WorkspaceState | null
  repair_action: RepairAction | null
  warnings: unknown[]
  errors: ApiErrorResponse[]
  metadata: {
    repair_status?: RepairStatus
    evaluation_refreshed?: boolean
    validation_refreshed?: boolean
    warnings_resolved?: string[]
    candidates?: unknown[]
  }
}
