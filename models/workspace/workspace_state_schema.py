from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class WorkspaceMetadataSchema(BaseModel):
    workspace_id: str
    workspace_name: str | None = None
    owner: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    clarification: dict[str, Any] | None = None
    exports: list[dict[str, Any]] = Field(default_factory=list)


class TaskSchema(BaseModel):
    task_id: str
    title: str
    description: str = ""
    assignee: str | None = None
    priority: str = "medium"
    story_points: int = 0
    dependencies: list[str] = Field(default_factory=list)
    reasoning_summary: str = ""
    confidence_score: float = 0.0


class SprintSchema(BaseModel):
    sprint_id: str
    title: str
    goal: str = ""
    start_date: str | None = None
    end_date: str | None = None
    tasks: list[TaskSchema] = Field(default_factory=list)


class SprintPlanSchema(BaseModel):
    project_name: str
    sprints: list[SprintSchema] = Field(default_factory=list)


class AssignmentSchema(BaseModel):
    task_id: str
    employee_id: str
    reasoning: str = ""


class EvaluationSummarySchema(BaseModel):
    context_relevance: float = 0.0
    assignment_confidence: float = 0.0
    retrieval_precision: float = 0.0
    sprint_balance: float = 0.0
    workload_distribution: float = 0.0


class WarningSchema(BaseModel):
    warning_id: str
    code: str
    severity: str
    message: str
    affected_entities: list[str] = Field(default_factory=list)


class ReasoningEventSchema(BaseModel):
    timestamp: str
    event_type: str
    title: str
    summary: str


class OperationSchema(BaseModel):
    operation_id: str
    operation_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: str


class RepairActionSchema(BaseModel):
    repair_id: str
    action_type: str
    reason: str
    affected_entities: list[str] = Field(default_factory=list)


class WorkspaceStatusSchema(BaseModel):
    phase: str = "idle"
    last_updated: str = ""
    error_message: str | None = None


class WorkspaceSummarySchema(BaseModel):
    workspace_id: str
    workspace_name: str | None = None
    project_name: str
    created_at: str | None = None
    updated_at: str | None = None
    status_phase: str
    sprint_count: int = 0
    task_count: int = 0
    warning_count: int = 0


class WorkspaceStateSchema(BaseModel):
    workspace_id: str
    metadata: WorkspaceMetadataSchema
    transcript: dict[str, Any] = Field(default_factory=dict)
    plan: SprintPlanSchema
    assignments: list[AssignmentSchema] = Field(default_factory=list)
    evaluation: EvaluationSummarySchema = Field(default_factory=EvaluationSummarySchema)
    warnings: list[WarningSchema] = Field(default_factory=list)
    reasoning: list[ReasoningEventSchema] = Field(default_factory=list)
    operations_history: list[OperationSchema] = Field(default_factory=list)
    repair_actions: list[RepairActionSchema] = Field(default_factory=list)
    status: WorkspaceStatusSchema = Field(default_factory=WorkspaceStatusSchema)
