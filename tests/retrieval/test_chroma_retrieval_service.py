from unittest.mock import Mock, patch

import pytest

from rag.retrieval.chroma_retrieval_service import ChromaRetrievalService


def test_retrieve_for_query_calls_existing_retrieval_pipeline() -> None:
    with patch("rag.retrieval.chroma_retrieval_service.RetrievalPipeline") as pipeline_cls:
        pipeline = Mock()
        pipeline.retrieve_employees.return_value = [{"id": "emp-1"}]
        pipeline_cls.return_value = pipeline

        results = ChromaRetrievalService().retrieve_for_query("python api", top_k=3)

    assert results == [{"id": "emp-1"}]
    pipeline.retrieve_employees.assert_called_once_with(
        query="python api",
        n_results=3,
        filters=None,
    )


def test_retrieve_for_query_passes_availability_filter() -> None:
    with patch("rag.retrieval.chroma_retrieval_service.RetrievalPipeline") as pipeline_cls:
        pipeline = Mock()
        pipeline.retrieve_employees.return_value = []
        pipeline_cls.return_value = pipeline

        ChromaRetrievalService().retrieve_for_query(
            "frontend",
            top_k=5,
            availability_filter="High",
        )

    pipeline.retrieve_employees.assert_called_once_with(
        query="frontend",
        n_results=5,
        filters={"availability": "High"},
    )


def test_retrieve_for_query_returns_empty_list() -> None:
    with patch("rag.retrieval.chroma_retrieval_service.RetrievalPipeline") as pipeline_cls:
        pipeline = Mock()
        pipeline.retrieve_employees.return_value = []
        pipeline_cls.return_value = pipeline

        results = ChromaRetrievalService().retrieve_for_query("unknown")

    assert results == []


def test_retrieve_for_query_propagates_pipeline_exceptions() -> None:
    with patch("rag.retrieval.chroma_retrieval_service.RetrievalPipeline") as pipeline_cls:
        pipeline = Mock()
        pipeline.retrieve_employees.side_effect = RuntimeError("chroma unavailable")
        pipeline_cls.return_value = pipeline

        with pytest.raises(RuntimeError, match="chroma unavailable"):
            ChromaRetrievalService().retrieve_for_query("python")
