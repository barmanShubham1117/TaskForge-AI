from models.workspace.workspace_state_schema import (
    EvaluationSummarySchema,
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WarningSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from services.repair.candidate_detector import RepairCandidateDetector


def test_detects_assignment_dependency_and_rebalance_candidates():
    state = WorkspaceStateSchema(
        workspace_id="ws-repair",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-repair"),
        plan=SprintPlanSchema(
            project_name="Repair Project",
            sprints=[
                SprintSchema(
                    sprint_id="sprint-1",
                    title="Sprint 1",
                    tasks=[
                        TaskSchema(
                            task_id="task-1",
                            title="Build API",
                            description="Backend API",
                            assignee="UNASSIGNED",
                            story_points=8,
                            confidence_score=0.2,
                            dependencies=["missing-task"],
                        )
                    ],
                ),
                SprintSchema(sprint_id="sprint-2", title="Sprint 2", tasks=[]),
            ],
        ),
        evaluation=EvaluationSummarySchema(sprint_balance=20),
        warnings=[
            WarningSchema(
                warning_id="w-1",
                code="UNASSIGNED_TASK",
                severity="warning",
                message="Task has no assignee.",
            ),
            WarningSchema(
                warning_id="w-2",
                code="MISSING_DEPENDENCY",
                severity="critical",
                message="Dependency missing.",
            ),
            WarningSchema(
                warning_id="w-3",
                code="SPRINT_OVERLOAD",
                severity="critical",
                message="Overloaded.",
            ),
        ],
    )

    repairs = RepairCandidateDetector().detect(state)

    assert {repair.repair_type.value for repair in repairs} == {
        "RERANK_ASSIGNMENT",
        "REPAIR_DEPENDENCIES",
        "REBALANCE_SPRINT",
    }
    assert repairs[0].severity == "critical"


def test_detect_returns_empty_without_repairable_warnings():
    state = WorkspaceStateSchema(
        workspace_id="ws-clean",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-clean"),
        plan=SprintPlanSchema(project_name="Clean"),
        evaluation=EvaluationSummarySchema(sprint_balance=100),
        warnings=[],
    )

    assert RepairCandidateDetector().detect(state) == []


def test_missing_qa_candidate_targets_sprint_without_existing_qa_task():
    state = WorkspaceStateSchema(
        workspace_id="ws-qa",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-qa"),
        plan=SprintPlanSchema(
            project_name="QA Project",
            sprints=[
                SprintSchema(
                    sprint_id="sprint-1",
                    title="Sprint 1",
                    tasks=[
                        TaskSchema(task_id="task-1", title="Build API"),
                        TaskSchema(task_id="task-2", title="Build UI"),
                    ],
                ),
                SprintSchema(
                    sprint_id="sprint-2",
                    title="Sprint 2",
                    tasks=[
                        TaskSchema(task_id="task-3", title="QA validation"),
                        TaskSchema(task_id="task-4", title="Fix bugs"),
                    ],
                ),
            ],
        ),
        warnings=[
            WarningSchema(
                warning_id="w-qa",
                code="MISSING_QA_OWNERSHIP",
                severity="warning",
                message="Sprint has no QA task.",
            )
        ],
    )

    repairs = RepairCandidateDetector().detect(state)

    assert len(repairs) == 1
    assert repairs[0].repair_type.value == "ADD_QA_OWNERSHIP"
    assert repairs[0].target.sprint_id == "sprint-1"
    assert repairs[0].target.task_id is None
