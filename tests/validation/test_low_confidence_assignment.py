from services.validation.rules.low_confidence_assignment import LowConfidenceAssignmentRule


def test_high_confidence_scores_produce_no_warnings(
    clean_sprint_plan,
    evaluation_good,
    per_task_confidence_high,
):
    warnings = LowConfidenceAssignmentRule().validate(
        clean_sprint_plan,
        evaluation_good,
        per_task_confidence_high,
    )

    assert warnings == []


def test_score_below_threshold_produces_warning(clean_sprint_plan, evaluation_good):
    warnings = LowConfidenceAssignmentRule().validate(
        clean_sprint_plan,
        evaluation_good,
        {"task-1": 0.59},
    )

    assert len(warnings) == 1
    assert warnings[0].type == "LOW_CONFIDENCE_ASSIGNMENT"
    assert "59%" in warnings[0].message


def test_retrieval_precision_below_threshold_produces_warning(
    clean_sprint_plan,
    evaluation_poor,
    per_task_confidence_high,
):
    warnings = LowConfidenceAssignmentRule().validate(
        clean_sprint_plan,
        evaluation_poor,
        per_task_confidence_high,
    )

    assert len(warnings) == 1
    assert "Retrieval precision is low" in warnings[0].message


def test_both_task_and_retrieval_warnings_can_coexist(clean_sprint_plan, evaluation_poor):
    warnings = LowConfidenceAssignmentRule().validate(
        clean_sprint_plan,
        evaluation_poor,
        {"task-1": 0.4},
    )

    assert len(warnings) == 2
    assert all(warning.type == "LOW_CONFIDENCE_ASSIGNMENT" for warning in warnings)


def test_missing_task_id_in_plan_is_handled_safely(clean_sprint_plan, evaluation_good):
    warnings = LowConfidenceAssignmentRule().validate(
        clean_sprint_plan,
        evaluation_good,
        {"missing-task": 0.4},
    )

    assert warnings == []
