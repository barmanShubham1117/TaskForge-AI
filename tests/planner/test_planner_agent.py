from agents.planner_agent import PLANNER_SYSTEM_PROMPT, PlannerAgent
from models.workspace.clarification import ClarificationArtifact, ClarificationQuestion


class FakePlannerService:
    def __init__(self):
        self.prompt = None

    def generate(self, prompt):
        self.prompt = prompt
        return "planner-output"


def test_agent_assembles_prompt_from_transcript_and_clarification_artifacts():
    service = FakePlannerService()
    agent = PlannerAgent(planner_service=service)
    artifact = ClarificationArtifact(
        missing_fields=["timeline"],
        questions=[ClarificationQuestion(field="timeline", question="What is the timeline?")],
        has_gaps=True,
    )

    result = agent.generate_plan("Build the planning workspace.", artifact)

    assert result == "planner-output"
    assert "Build the planning workspace." in service.prompt
    assert '"missing_fields": ["timeline"]' in service.prompt
    assert '"has_gaps": true' in service.prompt


def test_prompt_contract_prohibits_assignment_and_retrieval():
    prompt = PlannerAgent(planner_service=FakePlannerService()).build_prompt(
        "Build sprint planning.",
        {"missing_fields": []},
    )

    assert "Never assign employees." in PLANNER_SYSTEM_PROMPT
    assert "Never perform employee retrieval." in PLANNER_SYSTEM_PROMPT
    assert "Do not invent employees, names, assignees, owners, or assignment details." in prompt


def test_agent_rejects_empty_transcript():
    agent = PlannerAgent(planner_service=FakePlannerService())

    try:
        agent.generate_plan("   ", {})
    except ValueError as exc:
        assert "Transcript must not be empty" in str(exc)
    else:
        raise AssertionError("Expected empty transcript to fail")
