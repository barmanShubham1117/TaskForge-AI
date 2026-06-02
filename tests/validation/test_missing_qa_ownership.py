from models.workspace.sprint import Sprint, SprintPlan
from services.validation.rules.missing_qa_ownership import MissingQAOwnershipRule
from tests.validation.conftest import make_task


def test_sprint_with_qa_task_produces_no_warning(clean_sprint_plan):
    warnings = MissingQAOwnershipRule().validate(clean_sprint_plan)

    assert warnings == []


def test_sprint_without_qa_task_produces_warning(plan_with_no_qa_sprint):
    warnings = MissingQAOwnershipRule().validate(plan_with_no_qa_sprint)

    assert len(warnings) == 1
    assert warnings[0].type == "MISSING_QA_OWNERSHIP"
    assert "Sprint 1" in warnings[0].message


def test_single_task_sprint_is_skipped():
    plan = SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[make_task("task-1", "Build API")],
            )
        ],
    )

    warnings = MissingQAOwnershipRule().validate(plan)

    assert warnings == []


def test_qa_keyword_in_title_is_detected():
    plan = SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    make_task("task-1", "Build API"),
                    make_task("task-2", "Validation workflow"),
                ],
            )
        ],
    )

    warnings = MissingQAOwnershipRule().validate(plan)

    assert warnings == []


def test_multiple_sprints_each_evaluated_independently(clean_sprint_plan):
    clean_sprint_plan.sprints.append(
        Sprint(
            sprint_id="sprint-3",
            title="Sprint 3",
            tasks=[
                make_task("task-5", "Build export"),
                make_task("task-6", "Create board"),
            ],
        )
    )

    warnings = MissingQAOwnershipRule().validate(clean_sprint_plan)

    assert len(warnings) == 1
    assert "Sprint 3" in warnings[0].message
