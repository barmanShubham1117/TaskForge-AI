from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field

from models.workspace.workspace_state_schema import RepairActionSchema, WorkspaceStateSchema


class RepairType(str, Enum):
    RERANK_ASSIGNMENT = "RERANK_ASSIGNMENT"
    REBALANCE_SPRINT = "REBALANCE_SPRINT"
    REPAIR_DEPENDENCIES = "REPAIR_DEPENDENCIES"
    ADD_QA_OWNERSHIP = "ADD_QA_OWNERSHIP"
    MARK_REVIEW_REQUIRED = "MARK_REVIEW_REQUIRED"


class RepairError(BaseModel):
    code: str
    message: str


class RepairTarget(BaseModel):
    task_id: str | None = None
    sprint_id: str | None = None
    source_sprint_id: str | None = None
    target_sprint_id: str | None = None
    task_ids: list[str] = Field(default_factory=list)
    reason: str | None = None


class RepairCandidate(BaseModel):
    repair_id: str
    repair_type: RepairType
    severity: Literal["info", "warning", "critical"] = "warning"
    target: RepairTarget
    triggered_by: list[str] = Field(default_factory=list)
    title: str
    summary: str
    estimated_impact: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False


class ListRepairCandidatesResponse(BaseModel):
    success: bool
    workspace_id: str
    repairs: list[RepairCandidate] = Field(default_factory=list)
    warnings: list[Any] = Field(default_factory=list)
    errors: list[RepairError] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ApplyRepairRequest(BaseModel):
    repair_type: RepairType
    target: RepairTarget
    repair_id: str | None = None


class ApplyRepairResponse(BaseModel):
    success: bool
    workspace: WorkspaceStateSchema | None = None
    repair_action: RepairActionSchema | None = None
    warnings: list[Any] = Field(default_factory=list)
    errors: list[RepairError] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
