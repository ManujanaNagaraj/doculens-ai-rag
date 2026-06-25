"""Reusable RAG evaluation package.

The evaluation package measures retrieval and answer quality with RAGAS while
keeping dataset loading, metric execution, and report generation independently
testable.
"""

from app.evaluation.dataset_builder import EvaluationDatasetBuilder
from app.evaluation.service import EvaluationService

__all__ = ["EvaluationDatasetBuilder", "EvaluationService"]
