from services.validation.rules.unassigned_task import UnassignedTaskRule


def test_assigned_tasks_produce_no_warnings(clean_sprint_plan):
    warnings = UnassignedTaskRule().validate(clean_sprint_plan)

    assert warnings == []


def test_none_assignee_produces_warning(plan_with_unassigned_task):
    warnings = UnassignedTaskRule().validate(plan_with_unassigned_task)

    assert len(warnings) == 1
    assert warnings[0].type == "UNASSIGNED_TASK"
    assert "has no assignee" in warnings[0].message


def test_empty_string_assignee_produces_warning(clean_sprint_plan):
    clean_sprint_plan.sprints[0].tasks[0].assignee = " "

    warnings = UnassignedTaskRule().validate(clean_sprint_plan)

    assert len(warnings) == 1
    assert warnings[0].type == "UNASSIGNED_TASK"


def test_unassigned_literal_produces_warning(clean_sprint_plan):
    clean_sprint_plan.sprints[0].tasks[0].assignee = "UNASSIGNED"

    warnings = UnassignedTaskRule().validate(clean_sprint_plan)

    assert len(warnings) == 1
    assert warnings[0].type == "UNASSIGNED_TASK"


def test_multiple_unassigned_tasks_produce_multiple_warnings(clean_sprint_plan):
    clean_sprint_plan.sprints[0].tasks[0].assignee = None
    clean_sprint_plan.sprints[1].tasks[0].assignee = ""

    warnings = UnassignedTaskRule().validate(clean_sprint_plan)

    assert len(warnings) == 2
