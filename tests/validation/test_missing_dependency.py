from models.workspace.sprint import SprintPlan
from services.validation.rules.missing_dependency import MissingDependencyRule


def test_valid_dependencies_produce_no_warnings(clean_sprint_plan):
    warnings = MissingDependencyRule().validate(clean_sprint_plan)

    assert warnings == []


def test_single_missing_dependency_produces_warning(plan_with_missing_dependency):
    warnings = MissingDependencyRule().validate(plan_with_missing_dependency)

    assert len(warnings) == 1
    assert warnings[0].type == "MISSING_DEPENDENCY"
    assert "task-missing" in warnings[0].message


def test_multiple_missing_dependencies_on_same_task(clean_sprint_plan):
    task = clean_sprint_plan.sprints[0].tasks[0]
    task.dependencies = ["missing-1", "missing-2"]

    warnings = MissingDependencyRule().validate(clean_sprint_plan)

    assert len(warnings) == 2
    assert {warning.type for warning in warnings} == {"MISSING_DEPENDENCY"}


def test_task_with_no_dependencies_is_skipped(clean_sprint_plan):
    clean_sprint_plan.sprints[0].tasks[1].dependencies = []

    warnings = MissingDependencyRule().validate(clean_sprint_plan)

    assert warnings == []


def test_empty_sprint_plan_produces_no_warnings():
    warnings = MissingDependencyRule().validate(SprintPlan(project_name="Empty"))

    assert warnings == []
