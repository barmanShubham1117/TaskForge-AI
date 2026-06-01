import pytest

from agents.clarification.gap_detector import detect_gaps
from models.workspace.clarification import TranscriptAnalysis


@pytest.mark.parametrize(
    ("analysis", "expected_missing_fields"),
    [
        (
            TranscriptAnalysis(
                timeline=True,
                tech_stack=True,
                priorities=True,
                scope=True,
            ),
            [],
        ),
        (
            TranscriptAnalysis(
                timeline=True,
                tech_stack=False,
                priorities=True,
                scope=False,
            ),
            ["tech_stack", "scope"],
        ),
        (
            TranscriptAnalysis(),
            ["timeline", "tech_stack", "priorities", "scope"],
        ),
    ],
)
def test_gap_detector_returns_missing_fields_deterministically(
    analysis,
    expected_missing_fields,
):
    assert detect_gaps(analysis) == expected_missing_fields
