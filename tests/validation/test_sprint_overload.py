from services.validation.rules.sprint_overload import SprintOverloadRule


def test_balance_above_threshold_produces_no_warning(clean_sprint_plan, evaluation_good):
    warnings = SprintOverloadRule().validate(clean_sprint_plan, evaluation_good)

    assert warnings == []


def test_balance_below_threshold_produces_warning(clean_sprint_plan, evaluation_poor):
    warnings = SprintOverloadRule().validate(clean_sprint_plan, evaluation_poor)

    assert len(warnings) == 1
    assert warnings[0].type == "SPRINT_OVERLOAD"


def test_balance_at_exact_threshold_produces_no_warning(clean_sprint_plan, evaluation_good):
    evaluation_good.sprint_balance = 50.0

    warnings = SprintOverloadRule().validate(clean_sprint_plan, evaluation_good)

    assert warnings == []


def test_warning_message_includes_score(clean_sprint_plan, evaluation_poor):
    warnings = SprintOverloadRule().validate(clean_sprint_plan, evaluation_poor)

    assert "30/100" in warnings[0].message
