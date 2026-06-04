from __future__ import annotations

import pytest

from app.streaming.stage_progress import STAGE_PROGRESS, get_stage_progress


def test_all_supported_stages_have_progress_values():
    assert set(STAGE_PROGRESS) == {
        "clarification",
        "planner",
        "retrieval",
        "assignment",
        "evaluation",
        "validation",
        "assembly",
        "persistence",
    }


def test_progress_values_are_monotonic():
    values = []
    for stage in STAGE_PROGRESS:
        started = get_stage_progress(stage, "started")
        completed = get_stage_progress(stage, "completed")
        assert started < completed
        values.extend([started, completed])

    assert values == sorted(values)


def test_workflow_completed_progress_is_one():
    assert get_stage_progress("", "workflow.completed") == 1.0


def test_unknown_stage_raises_controlled_error():
    with pytest.raises(ValueError, match="Unknown pipeline stage"):
        get_stage_progress("missing", "started")
