from agents.clarification.artifact_generator import generate
from agents.clarification.question_selector import QUESTION_TEMPLATES
from models.workspace.clarification import (
    ClarificationArtifact,
    ClarificationQuestion,
    TranscriptAnalysis,
)


def test_artifact_generator_assembles_artifact(monkeypatch):
    def fake_analyze(transcript):
        assert transcript == "planning transcript"
        return TranscriptAnalysis(
            timeline=False,
            tech_stack=True,
            priorities=False,
            scope=True,
        )

    monkeypatch.setattr("agents.clarification.artifact_generator.analyze", fake_analyze)

    artifact = generate("planning transcript")

    assert artifact == ClarificationArtifact(
        missing_fields=["timeline", "priorities"],
        questions=[
            ClarificationQuestion(
                field="timeline",
                question=QUESTION_TEMPLATES["timeline"],
            ),
            ClarificationQuestion(
                field="priorities",
                question=QUESTION_TEMPLATES["priorities"],
            ),
        ],
        has_gaps=True,
    )


def test_artifact_generator_does_not_propagate_exceptions(monkeypatch):
    def failing_analyze(transcript):
        raise RuntimeError("unexpected failure")

    monkeypatch.setattr("agents.clarification.artifact_generator.analyze", failing_analyze)

    assert generate("planning transcript") == ClarificationArtifact()
