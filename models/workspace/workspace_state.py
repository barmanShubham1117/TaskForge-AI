from dataclasses import dataclass, field
from typing import List
from .sprint import SprintPlan
from .evaluation import EvaluationSummary
from .warning import Warning
from .reasoning import ReasoningEvent
from .operation import Operation
from .metadata import WorkspaceMetadata
from .repair_action import RepairAction


@dataclass
class WorkspaceState:
    workspace_id: str
    plan: SprintPlan
    evaluation: EvaluationSummary = field(default_factory=EvaluationSummary)
    warnings: List[Warning] = field(default_factory=list)
    reasoning: List[ReasoningEvent] = field(default_factory=list)
    operations_history: List[Operation] = field(default_factory=list)
    metadata: WorkspaceMetadata = field(default_factory=lambda: WorkspaceMetadata(workspace_id=""))
    repair_actions: List[RepairAction] = field(default_factory=list)
