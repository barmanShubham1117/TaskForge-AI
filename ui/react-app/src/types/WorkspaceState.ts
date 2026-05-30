export interface WorkspaceState {
  workspace_id: string;
  plan: SprintPlan;
  evaluation: EvaluationSummary;
  warnings: Warning[];
  reasoning: ReasoningEvent[];
  operations_history: Operation[];
  metadata: WorkspaceMetadata;
  repair_actions: RepairAction[];
}