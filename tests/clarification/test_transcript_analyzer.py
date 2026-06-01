import sys
import types

import pytest

from agents.clarification.transcript_analyzer import analyze
from models.workspace.clarification import TranscriptAnalysis


def test_transcript_analyzer_maps_valid_llm_json_to_analysis(monkeypatch):
    class FakeLLMService:
        def generate_sprint_plan(self, prompt, schema):
            assert "Return exactly one JSON object" in prompt
            assert schema["required"] == [
                "timeline",
                "tech_stack",
                "priorities",
                "scope",
            ]
            return {
                "timeline": True,
                "tech_stack": False,
                "priorities": True,
                "scope": False,
            }

    fake_llm_module = types.SimpleNamespace(LLMService=FakeLLMService)
    monkeypatch.setitem(sys.modules, "services.llm_service", fake_llm_module)

    analysis = analyze("We have a two-week sprint focused on the MVP.")

    assert analysis == TranscriptAnalysis(
        timeline=True,
        tech_stack=False,
        priorities=True,
        scope=False,
    )


@pytest.mark.parametrize(
    "llm_response",
    [
        ["not", "an", "object"],
        {
            "timeline": "true",
            "tech_stack": False,
            "priorities": True,
            "scope": False,
        },
    ],
)
def test_transcript_analyzer_returns_empty_analysis_for_invalid_llm_output(
    monkeypatch,
    llm_response,
):
    class FakeLLMService:
        def generate_sprint_plan(self, prompt, schema):
            return llm_response

    fake_llm_module = types.SimpleNamespace(LLMService=FakeLLMService)
    monkeypatch.setitem(sys.modules, "services.llm_service", fake_llm_module)

    assert analyze("ambiguous transcript") == TranscriptAnalysis()


def test_transcript_analyzer_returns_empty_analysis_when_llm_call_fails(monkeypatch):
    class FakeLLMService:
        def generate_sprint_plan(self, prompt, schema):
            raise RuntimeError("LLM unavailable")

    fake_llm_module = types.SimpleNamespace(LLMService=FakeLLMService)
    monkeypatch.setitem(sys.modules, "services.llm_service", fake_llm_module)

    assert analyze("ambiguous transcript") == TranscriptAnalysis()
