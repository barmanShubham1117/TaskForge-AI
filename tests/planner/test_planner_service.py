import pytest

from models.sprint_model import PlannerOutput
from services.planner_service import PlannerSchemaError, PlannerService


def valid_output():
    return {
        "epics": [
            {
                "id": "epic-1",
                "title": "Planning Workspace",
                "description": "Workspace planning foundations.",
            }
        ],
        "tasks": [
            {
                "id": "task-1",
                "epic_id": "epic-1",
                "title": "Define state model",
                "description": "Create the workspace state contract.",
                "priority": "high",
                "dependencies": [],
                "story_points": 3,
                "sprint_id": "sprint-1",
            },
            {
                "id": "task-2",
                "epic_id": "epic-1",
                "title": "Create planner models",
                "description": "Create planner output models.",
                "priority": "medium",
                "dependencies": ["task-1"],
                "story_points": 2,
                "sprint_id": "sprint-1",
            },
        ],
        "sprints": [
            {
                "id": "sprint-1",
                "title": "Sprint 1",
                "goal": "Create planning foundations.",
                "start_date": "2026-06-01",
                "end_date": "2026-06-14",
            }
        ],
    }


class FakeLLMService:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def generate_sprint_plan(self, prompt, schema):
        self.calls += 1
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_validate_output_accepts_valid_json():
    output = PlannerService(llm_service=FakeLLMService([])).validate_output(valid_output())

    assert isinstance(output, PlannerOutput)
    assert output.tasks[1].dependencies == ["task-1"]


def test_validate_output_rejects_extra_fields():
    payload = valid_output()
    payload["tasks"][0]["assignee"] = "Ava"

    with pytest.raises(PlannerSchemaError, match="unsupported fields"):
        PlannerService(llm_service=FakeLLMService([])).validate_output(payload)


def test_validate_output_rejects_invalid_references():
    payload = valid_output()
    payload["tasks"][0]["epic_id"] = "missing-epic"

    with pytest.raises(PlannerSchemaError, match="unknown epic_id"):
        PlannerService(llm_service=FakeLLMService([])).validate_output(payload)


def test_validate_output_rejects_unknown_dependencies():
    payload = valid_output()
    payload["tasks"][0]["dependencies"] = ["missing-task"]

    with pytest.raises(PlannerSchemaError, match="unknown dependency"):
        PlannerService(llm_service=FakeLLMService([])).validate_output(payload)


def test_validate_output_rejects_non_positive_story_points():
    payload = valid_output()
    payload["tasks"][0]["story_points"] = 0

    with pytest.raises(PlannerSchemaError, match="positive integer"):
        PlannerService(llm_service=FakeLLMService([])).validate_output(payload)


def test_generate_retries_once_after_invalid_json():
    fake_llm = FakeLLMService(["not json", valid_output()])
    output = PlannerService(llm_service=fake_llm).generate("prompt")

    assert isinstance(output, PlannerOutput)
    assert fake_llm.calls == 2


def test_generate_retries_once_after_llm_json_parse_error():
    fake_llm = FakeLLMService([ValueError("LLM output was not valid JSON"), valid_output()])
    output = PlannerService(llm_service=fake_llm).generate("prompt")

    assert isinstance(output, PlannerOutput)
    assert fake_llm.calls == 2


def test_generate_fails_deterministically_after_one_retry():
    fake_llm = FakeLLMService(["not json", {"epics": [], "tasks": [], "sprints": [], "extra": True}])

    with pytest.raises(PlannerSchemaError, match="after retry"):
        PlannerService(llm_service=fake_llm).generate("prompt")

    assert fake_llm.calls == 2
