import type { EvaluationSummary } from './EvaluationSummary'
import type { Operation } from './Operation'
import type { ReasoningEvent } from './ReasoningEvent'
import type { RepairAction } from './RepairAction'
import type { SprintPlan } from './SprintPlan'
import type { Warning } from './Warning'
import type { WorkspaceMetadata } from './WorkspaceMetadata'

export interface WorkspaceState {
  workspace_id: string;
  transcript: Record<string, unknown>;
  plan: SprintPlan;
  evaluation: EvaluationSummary;
  warnings: Warning[];
  reasoning: ReasoningEvent[];
  operations_history: Operation[];
  metadata: WorkspaceMetadata;
  repair_actions: RepairAction[];
}
