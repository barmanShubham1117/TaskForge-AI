from agents.clarification import run_clarification
from agents.clarification.question_selector import QUESTION_TEMPLATES
from models.workspace.clarification import (
    ClarificationArtifact,
    ClarificationQuestion,
    TranscriptAnalysis,
)
from models.workspace.metadata import WorkspaceMetadata


def test_transcript_analysis_defaults_to_all_fields_missing():
    analysis = TranscriptAnalysis()

    assert analysis.timeline is False
    assert analysis.tech_stack is False
    assert analysis.priorities is False
    assert analysis.scope is False


def test_workspace_metadata_can_store_clarification_artifact():
    artifact = ClarificationArtifact(
        missing_fields=["timeline"],
        questions=[
            ClarificationQuestion(
                field="timeline",
                question=QUESTION_TEMPLATES["timeline"],
            )
        ],
        has_gaps=True,
    )

    metadata = WorkspaceMetadata(workspace_id="workspace-1", clarification=artifact)

    assert metadata.clarification == artifact
    assert metadata.clarification.has_gaps is True


def test_public_run_clarification_entry_point_is_callable():
    assert callable(run_clarification)
