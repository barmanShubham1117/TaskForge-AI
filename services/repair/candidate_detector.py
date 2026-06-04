from __future__ import annotations

from models.repair import RepairCandidate, RepairTarget, RepairType
from models.workspace.workspace_state_schema import SprintSchema, TaskSchema, WorkspaceStateSchema
from services.validation.thresholds import ASSIGNMENT_CONFIDENCE_LOW, SPRINT_BALANCE_POOR


class RepairCandidateDetector:
    def detect(self, state: WorkspaceStateSchema) -> list[RepairCandidate]:
        candidates: list[RepairCandidate] = []
        warning_codes = {warning.code for warning in state.warnings}

        if "UNASSIGNED_TASK" in warning_codes or "LOW_CONFIDENCE_ASSIGNMENT" in warning_codes:
            candidates.extend(_assignment_candidates(state))

        if "SPRINT_OVERLOAD" in warning_codes or state.evaluation.sprint_balance < SPRINT_BALANCE_POOR:
            rebalance = _rebalance_candidate(state)
            if rebalance is not None:
                candidates.append(rebalance)

        if "MISSING_DEPENDENCY" in warning_codes:
            candidates.extend(_dependency_candidates(state))

        if "MISSING_QA_OWNERSHIP" in warning_codes:
            candidates.extend(_qa_candidates(state))

        return _dedupe_candidates(candidates)


def _assignment_candidates(state: WorkspaceStateSchema) -> list[RepairCandidate]:
    candidates = []
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            if _is_unassigned(task) or task.confidence_score < ASSIGNMENT_CONFIDENCE_LOW:
                trigger = "UNASSIGNED_TASK" if _is_unassigned(task) else "LOW_CONFIDENCE_ASSIGNMENT"
                candidates.append(
                    RepairCandidate(
                        repair_id=f"repair-{task.task_id}-assignment",
                        repair_type=RepairType.RERANK_ASSIGNMENT,
                        severity="warning",
                        target=RepairTarget(task_id=task.task_id, sprint_id=sprint.sprint_id),
                        triggered_by=[trigger],
                        title=f"Improve assignment for {task.title}",
                        summary="Rerank this task against employee profiles using deterministic profile matching.",
                        estimated_impact={"warnings_may_resolve": [trigger]},
                    )
                )
    return candidates


def _rebalance_candidate(state: WorkspaceStateSchema) -> RepairCandidate | None:
    if len(state.plan.sprints) < 2:
        return None
    source = max(state.plan.sprints, key=_sprint_points)
    target = min(state.plan.sprints, key=_sprint_points)
    movable = _lowest_risk_task(source)
    if source.sprint_id == target.sprint_id or movable is None:
        return None
    return RepairCandidate(
        repair_id=f"repair-{source.sprint_id}-rebalance",
        repair_type=RepairType.REBALANCE_SPRINT,
        severity="critical",
        target=RepairTarget(
            source_sprint_id=source.sprint_id,
            target_sprint_id=target.sprint_id,
            task_ids=[movable.task_id],
        ),
        triggered_by=["SPRINT_OVERLOAD"],
        title=f"Rebalance {source.title}",
        summary=f"Move '{movable.title}' to the lowest-load sprint to reduce uneven workload.",
        estimated_impact={"warnings_may_resolve": ["SPRINT_OVERLOAD"]},
    )


def _dependency_candidates(state: WorkspaceStateSchema) -> list[RepairCandidate]:
    task_ids = {
        task.task_id
        for sprint in state.plan.sprints
        for task in sprint.tasks
    }
    candidates = []
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            if any(dependency not in task_ids for dependency in task.dependencies):
                candidates.append(
                    RepairCandidate(
                        repair_id=f"repair-{task.task_id}-dependencies",
                        repair_type=RepairType.REPAIR_DEPENDENCIES,
                        severity="critical",
                        target=RepairTarget(task_id=task.task_id, sprint_id=sprint.sprint_id),
                        triggered_by=["MISSING_DEPENDENCY"],
                        title=f"Repair dependencies for {task.title}",
                        summary="Remove invalid dependency references from this task.",
                        estimated_impact={"warnings_may_resolve": ["MISSING_DEPENDENCY"]},
                    )
                )
    return candidates


def _qa_candidates(state: WorkspaceStateSchema) -> list[RepairCandidate]:
    candidates = []
    for sprint in state.plan.sprints:
        qa_task = _first_qa_task(sprint)
        if qa_task is not None or len(sprint.tasks) <= 1:
            continue
        candidates.append(
            RepairCandidate(
                repair_id=f"repair-{sprint.sprint_id}-qa-ownership",
                repair_type=RepairType.ADD_QA_OWNERSHIP,
                severity="warning",
                target=RepairTarget(
                    task_id=None,
                    sprint_id=sprint.sprint_id,
                ),
                triggered_by=["MISSING_QA_OWNERSHIP"],
                title=f"Add QA ownership for {sprint.title}",
                summary="Create validation work if needed and assign a QA-capable profile.",
                estimated_impact={"warnings_may_resolve": ["MISSING_QA_OWNERSHIP"]},
            )
        )
    return candidates


def _is_unassigned(task: TaskSchema) -> bool:
    return task.assignee is None or task.assignee.strip() in {"", "UNASSIGNED"}


def _sprint_points(sprint: SprintSchema) -> int:
    return sum(int(task.story_points or 0) for task in sprint.tasks)


def _lowest_risk_task(sprint: SprintSchema) -> TaskSchema | None:
    movable = [task for task in sprint.tasks if not task.dependencies]
    if not movable:
        movable = list(sprint.tasks)
    if not movable:
        return None
    return min(movable, key=lambda task: (int(task.story_points or 0), task.task_id))


def _first_qa_task(sprint: SprintSchema) -> TaskSchema | None:
    qa_terms = ("qa", "test", "testing", "validation", "review")
    for task in sprint.tasks:
        text = f"{task.title} {task.description}".lower()
        if any(term in text for term in qa_terms):
            return task
    return None


def _dedupe_candidates(candidates: list[RepairCandidate]) -> list[RepairCandidate]:
    seen: set[str] = set()
    deduped: list[RepairCandidate] = []
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    for candidate in sorted(candidates, key=lambda item: (severity_order[item.severity], item.repair_id)):
        if candidate.repair_id in seen:
            continue
        seen.add(candidate.repair_id)
        deduped.append(candidate)
    return deduped
