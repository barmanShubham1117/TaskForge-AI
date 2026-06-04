# Retriever Layer Unit Tests

This test suite covers the Phase 2 Retriever Layer backend artifacts without
integrating them with assignment, evaluation, workspace orchestration, API
endpoints, or frontend flows.

## Test Files

- `tests/retrieval/test_query_builder.py`
- `tests/retrieval/test_chroma_retrieval_service.py`
- `tests/retrieval/test_candidate_ranker.py`
- `tests/retrieval/test_result_formatter.py`
- `tests/retrieval/test_retrieval_pipeline.py`

## Covered Scenarios

- `TaskQueryBuilder` builds deterministic queries from task title,
  description, and epic ID
- empty task fields raise a deterministic query-building error
- skill terms are extracted as lowercase tokens from task text
- `ChromaRetrievalService` delegates employee search to the existing
  `RetrievalPipeline.retrieve_employees`
- availability filters are forwarded as Chroma metadata filters
- retrieval service exceptions are propagated to the batch pipeline
- `CandidateRanker` computes semantic, skill overlap, and combined scores
- candidate skills stored as comma-separated strings are parsed correctly
- ranked candidates are sorted by combined score descending
- `RetrievalResultFormatter` always returns valid metadata, including empty
  candidate results
- `TaskRetrieverPipeline` processes batches, forwards `top_k`, records failed
  task IDs, and continues after per-task failures

## Validation Boundary

The retriever layer validates and formats retrieval artifacts only:

- task-to-query construction
- Chroma employee retrieval delegation
- optional availability metadata filtering
- deterministic skill overlap ranking
- retrieval metadata formatting
- per-task failure isolation

The tests intentionally do not cover employee assignment decisions, assignment
confidence, evaluation scoring, warning generation, workspace mutation,
or orchestration behavior. Those responsibilities belong to later Phase 2
workflow units.

## External Service Isolation

Tests do not call ChromaDB, sentence-transformers, Groq, Ollama, or any network
service. Chroma access is mocked at the existing `RetrievalPipeline` boundary,
and pipeline tests inject a fake retrieval service. This keeps the suite
deterministic and local.

## Run Commands

Install test dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the retriever test package:

```bash
python -m pytest tests/retrieval
```

Run the full backend test suite:

```bash
python -m pytest tests
```
