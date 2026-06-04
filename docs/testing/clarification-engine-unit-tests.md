# Clarification Engine Unit Tests

This test suite covers the Phase 2 clarification backend artifacts without
integrating them with any API endpoint.

## Test Files

- `tests/clarification/test_models.py`
- `tests/clarification/test_gap_detector.py`
- `tests/clarification/test_question_selector.py`
- `tests/clarification/test_transcript_analyzer.py`
- `tests/clarification/test_artifact_generator.py`

## Covered Scenarios

- `TranscriptAnalysis` defaults all analyzed fields to `False`
- `WorkspaceMetadata` can store a `ClarificationArtifact`
- `run_clarification` remains the public callable entry point
- `GapDetector` returns missing fields deterministically for complete, partial,
  and empty analysis results
- `QuestionSelector` uses static templates, preserves field order, caps output
  at three questions, and ignores unknown fields
- `TranscriptAnalyzer` maps valid LLM JSON into `TranscriptAnalysis`
- `TranscriptAnalyzer` returns an empty analysis for malformed or non-boolean
  LLM output
- `TranscriptAnalyzer` returns an empty analysis when the LLM call fails
- `ArtifactGenerator` assembles a complete `ClarificationArtifact`
- `ArtifactGenerator` catches unexpected failures and returns an empty artifact

## LLM Isolation

Tests do not call Groq, Ollama, or any external service. The LLM dependency is
stubbed with pytest `monkeypatch` so the tests remain deterministic and local.

## Run Commands

Install test dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the full clarification test package:

```bash
python -m pytest tests/clarification
```

Run a single module:

```bash
python -m pytest tests/clarification/test_gap_detector.py
```
