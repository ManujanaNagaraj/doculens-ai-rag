"""Evaluation schemas.

These models describe dataset rows, metric results, reports, and API contracts
for RAG evaluation.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


MetricScores = dict[str, float]


class EvaluationExample(BaseModel):
    """One evaluation row compatible with RAGAS inputs."""

    question: str = Field(min_length=1)
    ground_truth: str = Field(min_length=1)
    retrieved_context: list[str] = Field(default_factory=list)
    generated_answer: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_ragas_record(self) -> dict[str, Any]:
        """Convert to the column names expected by RAGAS."""

        return {
            "question": self.question,
            "answer": self.generated_answer,
            "contexts": self.retrieved_context,
            "ground_truth": self.ground_truth,
        }


class EvaluationDataset(BaseModel):
    """Collection of examples plus optional experiment metadata."""

    examples: list[EvaluationExample]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def size(self) -> int:
        """Return dataset row count."""

        return len(self.examples)


class EvaluationReport(BaseModel):
    """Persisted evaluation report."""

    run_id: str = Field(default_factory=lambda: str(uuid4()))
    evaluation_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    dataset_path: str | None = None
    dataset_size: int
    metrics: MetricScores
    average_score: float
    best_metric: str | None = None
    lowest_metric: str | None = None
    recommendations: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    """Request body for the evaluation endpoint."""

    dataset_path: str | None = Field(
        default=None,
        description="Dataset to evaluate. If omitted, returns the latest report.",
    )
    output_dir: str | None = Field(
        default=None,
        description="Directory where reports should be written.",
    )
    run_id: str | None = Field(default=None, description="Optional experiment run id.")


class EvaluationResponse(BaseModel):
    """Response returned by the evaluation endpoint."""

    report: EvaluationReport
    report_paths: dict[str, str] = Field(default_factory=dict)


class EvaluationComparison(BaseModel):
    """Comparison across multiple saved evaluation reports."""

    reports: list[EvaluationReport]
    metric_deltas: dict[str, float]
    best_run_id: str | None


def as_path(value: str | Path) -> Path:
    """Normalize path-like values."""

    return value if isinstance(value, Path) else Path(value)
