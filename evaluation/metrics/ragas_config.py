"""RAGAS metric configuration.

This file keeps evaluation defaults in one place so future experiments can tune
thresholds, reporting targets, or metric selections without rewriting the
service layer.
"""

from dataclasses import dataclass


DEFAULT_RAGAS_METRICS = (
    "faithfulness",
    "context_precision",
    "context_recall",
    "answer_relevancy",
)


@dataclass(frozen=True)
class EvaluationThresholds:
    """Recommended baseline thresholds for interpreting report quality."""

    faithfulness: float = 0.8
    context_precision: float = 0.8
    context_recall: float = 0.8
    answer_relevancy: float = 0.8


@dataclass(frozen=True)
class ReportConfig:
    """Default report generation targets."""

    output_dir: str = "evaluation/reports"
    dataset_path: str = "evaluation/datasets/sample.json"
