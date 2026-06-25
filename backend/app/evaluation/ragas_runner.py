"""RAGAS metric runner.

The default runner uses RAGAS to compute faithfulness, context precision,
context recall, and answer relevancy. Imports are lazy so the rest of the app
can start even when evaluation dependencies are not installed in lightweight
runtime images.
"""

from typing import Protocol

from app.evaluation.schemas import EvaluationDataset, MetricScores


class EvaluationRunner(Protocol):
    """Protocol for pluggable evaluation runners."""

    def evaluate(self, dataset: EvaluationDataset) -> MetricScores:
        """Return aggregate metric scores for a dataset."""


class RagasEvaluationRunner:
    """Run RAGAS metrics over an EvaluationDataset."""

    metric_names = (
        "faithfulness",
        "context_precision",
        "context_recall",
        "answer_relevancy",
    )

    def evaluate(self, dataset: EvaluationDataset) -> MetricScores:
        """Run RAGAS and return aggregate scores."""

        try:
            from datasets import Dataset
            from ragas import evaluate
            from ragas.metrics import (
                answer_relevancy,
                context_precision,
                context_recall,
                faithfulness,
            )
        except ImportError as exc:
            raise RuntimeError(
                "RAGAS evaluation dependencies are not installed. "
                "Install ragas, datasets, and pandas."
            ) from exc

        ragas_dataset = Dataset.from_list(
            [example.to_ragas_record() for example in dataset.examples]
        )
        result = evaluate(
            ragas_dataset,
            metrics=[
                faithfulness,
                context_precision,
                context_recall,
                answer_relevancy,
            ],
        )
        raw_scores = self._result_to_dict(result)
        return {
            metric_name: float(raw_scores.get(metric_name, 0.0))
            for metric_name in self.metric_names
        }

    @staticmethod
    def _result_to_dict(result) -> dict[str, float]:
        """Normalize RAGAS result objects across supported versions."""

        if hasattr(result, "scores"):
            scores = result.scores
            if isinstance(scores, dict):
                return scores
        if hasattr(result, "to_pandas"):
            frame = result.to_pandas()
            return {
                column: float(frame[column].mean())
                for column in frame.columns
                if column not in {"question", "answer", "contexts", "ground_truth"}
            }
        if isinstance(result, dict):
            return result
        return dict(result)
