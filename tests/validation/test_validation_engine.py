from models.validation.results import ValidationResult
from services.validation.validation_engine import ValidationEngine


class FailingRule:
    def validate(self, *args, **kwargs):
        raise RuntimeError("boom")


def test_clean_plan_returns_empty_warnings(validation_input_clean):
    result = ValidationEngine().validate(validation_input_clean)

    assert result.warnings == []
    assert result.summary.total_warnings == 0


def test_all_rules_applied_in_single_call(validation_input_all_failing):
    result = ValidationEngine().validate(validation_input_all_failing)

    assert {
        "MISSING_DEPENDENCY",
        "UNASSIGNED_TASK",
        "MISSING_QA_OWNERSHIP",
        "SPRINT_OVERLOAD",
        "LOW_CONFIDENCE_ASSIGNMENT",
    } == {warning.type for warning in result.warnings}


def test_rule_failure_does_not_crash_engine(validation_input_all_failing):
    engine = ValidationEngine()
    engine._missing_dependency = FailingRule()

    result = engine.validate(validation_input_all_failing)

    assert isinstance(result, ValidationResult)
    assert "MissingDependencyRule" in result.summary.rules_passed
    assert all(warning.type != "MISSING_DEPENDENCY" for warning in result.warnings)


def test_summary_total_matches_warning_count(validation_input_all_failing):
    result = ValidationEngine().validate(validation_input_all_failing)

    assert result.summary.total_warnings == len(result.warnings)


def test_has_critical_true_when_sprint_overload_present(
    validation_input_clean,
    evaluation_poor,
):
    validation_input_clean.evaluation = evaluation_poor

    result = ValidationEngine().validate(validation_input_clean)

    assert result.summary.has_critical is True


def test_has_critical_true_when_missing_dependency_present(
    plan_with_missing_dependency,
    evaluation_good,
    per_task_confidence_high,
):
    from models.validation.inputs import ValidationInput

    result = ValidationEngine().validate(
        ValidationInput(
            sprint_plan=plan_with_missing_dependency,
            evaluation=evaluation_good,
            per_task_confidence=per_task_confidence_high,
        )
    )

    assert result.summary.has_critical is True


def test_has_critical_false_when_only_low_severity_warnings(
    plan_with_no_qa_sprint,
    evaluation_good,
):
    from models.validation.inputs import ValidationInput

    result = ValidationEngine().validate(
        ValidationInput(
            sprint_plan=plan_with_no_qa_sprint,
            evaluation=evaluation_good,
            per_task_confidence={"task-1": 0.4},
        )
    )

    assert result.summary.has_critical is False
    assert {warning.type for warning in result.warnings} == {
        "MISSING_QA_OWNERSHIP",
        "LOW_CONFIDENCE_ASSIGNMENT",
    }


def test_rules_passed_and_failed_correctly_categorized(validation_input_all_failing):
    result = ValidationEngine().validate(validation_input_all_failing)

    assert result.summary.rules_passed == []
    assert result.summary.rules_failed == [
        "MissingDependencyRule",
        "UnassignedTaskRule",
        "MissingQAOwnershipRule",
        "SprintOverloadRule",
        "LowConfidenceAssignmentRule",
    ]
