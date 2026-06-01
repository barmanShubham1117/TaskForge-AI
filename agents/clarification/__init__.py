from models.workspace.clarification import ClarificationArtifact


def run_clarification(transcript: str) -> ClarificationArtifact:
    from .artifact_generator import generate

    return generate(transcript)

__all__ = ["run_clarification"]
