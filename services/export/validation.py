from __future__ import annotations

from models.export import ExportError, ExportValidationCheck, ExportValidationResult
from models.workspace.workspace_state_schema import WorkspaceStateSchema


class ExportValidationService:
    max_sprints = 25
    max_tasks = 500

    def validate(self, state: WorkspaceStateSchema) -> ExportValidationResult:
        checks: list[ExportValidationCheck] = []
        warnings: list[ExportError] = []
        errors: list[ExportError] = []

        sprints = state.plan.sprints if state.plan else []
        tasks = [task for sprint in sprints for task in sprint.tasks]

        self._check(bool(state.plan), checks, errors, "WORKSPACE_HAS_PLAN", "Workspace has a plan.")
        self._check(bool(sprints), checks, errors, "WORKSPACE_HAS_SPRINTS", "Workspace contains sprints.")
        self._check(bool(tasks), checks, errors, "WORKSPACE_HAS_TASKS", "Workspace contains exportable tasks.")

        if len(sprints) > self.max_sprints:
            errors.append(
                ExportError(
                    code="WORKSPACE_EXPORT_VALIDATION_FAILED",
                    message=f"Workspace has more than {self.max_sprints} sprints.",
                    target={"sprint_count": len(sprints)},
                )
            )
            checks.append(
                ExportValidationCheck(
                    code="WORKSPACE_SPRINT_LIMIT",
                    status="failed",
                    message="Workspace exceeds the sprint export limit.",
                )
            )

        if len(tasks) > self.max_tasks:
            errors.append(
                ExportError(
                    code="WORKSPACE_EXPORT_VALIDATION_FAILED",
                    message=f"Workspace has more than {self.max_tasks} tasks.",
                    target={"task_count": len(tasks)},
                )
            )
            checks.append(
                ExportValidationCheck(
                    code="WORKSPACE_TASK_LIMIT",
                    status="failed",
                    message="Workspace exceeds the task export limit.",
                )
            )

        task_ids = [task.task_id for task in tasks]
        duplicate_ids = sorted({task_id for task_id in task_ids if task_ids.count(task_id) > 1})
        if duplicate_ids:
            errors.append(
                ExportError(
                    code="WORKSPACE_EXPORT_VALIDATION_FAILED",
                    message="Task IDs must be unique before export.",
                    target={"task_ids": duplicate_ids},
                )
            )
            checks.append(
                ExportValidationCheck(
                    code="WORKSPACE_TASK_IDS_UNIQUE",
                    status="failed",
                    message="Duplicate task IDs were found.",
                    target={"task_ids": duplicate_ids},
                )
            )
        elif tasks:
            checks.append(
                ExportValidationCheck(
                    code="WORKSPACE_TASK_IDS_UNIQUE",
                    status="passed",
                    message="Task IDs are unique.",
                )
            )

        existing_ids = set(task_ids)
        invalid_dependencies: dict[str, list[str]] = {}
        for task in tasks:
            missing = [dependency for dependency in task.dependencies if dependency not in existing_ids]
            if missing:
                invalid_dependencies[task.task_id] = missing

            if not task.assignee:
                warnings.append(
                    ExportError(
                        code="EXPORT_TASK_UNASSIGNED",
                        message="Task has no assignee and will export as Unassigned.",
                        target={"task_id": task.task_id},
                    )
                )
            if not task.reasoning_summary:
                warnings.append(
                    ExportError(
                        code="EXPORT_TASK_REASONING_MISSING",
                        message="Task has no reasoning summary.",
                        target={"task_id": task.task_id},
                    )
                )

        if invalid_dependencies:
            warnings.append(
                ExportError(
                    code="EXPORT_INVALID_DEPENDENCIES",
                    message="Some dependencies do not reference existing task IDs.",
                    target={"dependencies": invalid_dependencies},
                )
            )
            checks.append(
                ExportValidationCheck(
                    code="WORKSPACE_DEPENDENCIES_REFERENCE_TASKS",
                    status="warning",
                    message="Some dependency references will be exported as text only.",
                    target={"dependencies": invalid_dependencies},
                )
            )
        elif tasks:
            checks.append(
                ExportValidationCheck(
                    code="WORKSPACE_DEPENDENCIES_REFERENCE_TASKS",
                    status="passed",
                    message="Dependency references are export-ready.",
                )
            )

        board_name = state.plan.project_name or state.metadata.workspace_name or state.workspace_id
        preview = {
            "workspace_id": state.workspace_id,
            "board_name": f"{board_name} - TaskForge Plan",
            "sprint_count": len(sprints),
            "task_count": len(tasks),
            "estimated_cards": len(tasks),
        }

        return ExportValidationResult(
            ready=not errors,
            checks=checks,
            warnings=warnings,
            errors=errors,
            preview=preview,
        )

    def _check(
        self,
        condition: bool,
        checks: list[ExportValidationCheck],
        errors: list[ExportError],
        code: str,
        passed_message: str,
    ) -> None:
        if condition:
            checks.append(ExportValidationCheck(code=code, status="passed", message=passed_message))
            return
        errors.append(
            ExportError(
                code="WORKSPACE_EXPORT_VALIDATION_FAILED",
                message=passed_message.replace("has", "must have").replace("contains", "must contain"),
            )
        )
        checks.append(
            ExportValidationCheck(
                code=code,
                status="failed",
                message=passed_message.replace("has", "must have").replace("contains", "must contain"),
            )
        )
