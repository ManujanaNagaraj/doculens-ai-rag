"""Evaluation service orchestration.

EvaluationService is the primary API used by CLI commands, FastAPI endpoints,
and future experiment runners. It keeps dataset loading, metric execution,
reporting, and comparison independent from the production RAG pipeline.
"""

import logging
import time
from pathlib import Path

from app.evaluation.dataset_builder import EvaluationDatasetBuilder
from app.evaluation.ragas_runner import EvaluationRunner, RagasEvaluationRunner
from app.evaluation.reporting import EvaluationReportWriter
from app.evaluation.schemas import (
    EvaluationComparison,
    EvaluationDataset,
    EvaluationReport,
    MetricScores,
)

logger = logging.getLogger(__name__)


class EvaluationService:
    """Load datasets, run RAGAS metrics, save reports, and compare runs."""

    def __init__(
        self,
        dataset_builder: EvaluationDatasetBuilder | None = None,
        runner: EvaluationRunner | None = None,
        report_writer: EvaluationReportWriter | None = None,
    ) -> None:
        self.dataset_builder = dataset_builder or EvaluationDatasetBuilder()
        self.runner = runner or RagasEvaluationRunner()
        self.report_writer = report_writer or EvaluationReportWriter()

    def load_dataset(self, dataset_path: str | Path) -> EvaluationDataset:
        """Load a CSV or JSON evaluation dataset."""

        dataset = self.dataset_builder.load(dataset_path)
        logger.info("evaluation_dataset_loaded", extra={"dataset_size": dataset.size})
        return dataset

    def run_evaluation(
        self,
        dataset: EvaluationDataset,
        dataset_path: str | Path | None = None,
        run_id: str | None = None,
    ) -> EvaluationReport:
        """Run RAGAS metrics and return a report object."""

        start = time.perf_counter()
        try:
            scores = self.runner.evaluate(dataset)
            duration = time.perf_counter() - start
            report = self._build_report(dataset, scores, dataset_path, run_id)
            logger.info(
                "evaluation_completed",
                extra={
                    "dataset_size": dataset.size,
                    "duration_seconds": duration,
                    "metric_scores": scores,
                },
            )
            return report
        except Exception:
            logger.error(
                "evaluation_failed",
                extra={"dataset_size": dataset.size},
                exc_info=True,
            )
            raise

    def save_report(
        self,
        report: EvaluationReport,
        output_dir: str | Path,
    ) -> dict[str, Path]:
        """Persist a report in JSON, CSV, and Markdown formats."""

        paths = self.report_writer.save(report, output_dir)
        logger.info(
            "evaluation_report_saved", extra={k: str(v) for k, v in paths.items()}
        )
        return paths

    def compare_runs(self, report_paths: list[str | Path]) -> EvaluationComparison:
        """Compare multiple saved JSON reports."""

        reports = [self.report_writer.load_report(path) for path in report_paths]
        if not reports:
            return EvaluationComparison(reports=[], metric_deltas={}, best_run_id=None)

        baseline = reports[0]
        latest = reports[-1]
        metric_deltas = {
            metric: round(
                latest.metrics.get(metric, 0.0) - baseline.metrics.get(metric, 0.0),
                6,
            )
            for metric in sorted(set(baseline.metrics) | set(latest.metrics))
        }
        best = max(reports, key=lambda report: report.average_score)
        return EvaluationComparison(
            reports=reports,
            metric_deltas=metric_deltas,
            best_run_id=best.run_id,
        )

    def latest_report(self, report_dir: str | Path) -> EvaluationReport:
        """Return the latest saved report from a directory."""

        return self.report_writer.latest_report(report_dir)

    def _build_report(
        self,
        dataset: EvaluationDataset,
        scores: MetricScores,
        dataset_path: str | Path | None,
        run_id: str | None,
    ) -> EvaluationReport:
        """Create report metadata and recommendations from metric scores."""

        average_score = round(sum(scores.values()) / len(scores), 6) if scores else 0.0
        best_metric = max(scores, key=scores.get) if scores else None
        lowest_metric = min(scores, key=scores.get) if scores else None
        report_kwargs = {}
        if run_id or dataset.metadata.get("run_id"):
            report_kwargs["run_id"] = run_id or dataset.metadata["run_id"]

        report = EvaluationReport(
            dataset_path=str(dataset_path) if dataset_path else None,
            dataset_size=dataset.size,
            metrics=scores,
            average_score=average_score,
            best_metric=best_metric,
            lowest_metric=lowest_metric,
            recommendations=self._recommend(scores),
            metadata=dataset.metadata,
            **report_kwargs,
        )
        return report

    @staticmethod
    def _recommend(scores: MetricScores) -> list[str]:
        """Generate lightweight guidance based on low metrics."""

        recommendations: list[str] = []
        if scores.get("faithfulness", 1.0) < 0.8:
            recommendations.append(
                "Improve prompt grounding and citation discipline; answers may include unsupported claims."
            )
        if scores.get("context_precision", 1.0) < 0.8:
            recommendations.append(
                "Tune retrieval ranking, RRF settings, or filters; retrieved contexts may include noise."
            )
        if scores.get("context_recall", 1.0) < 0.8:
            recommendations.append(
                "Improve chunking, embedding coverage, or top_k; relevant evidence may be missing."
            )
        if scores.get("answer_relevancy", 1.0) < 0.8:
            recommendations.append(
                "Review prompts and generation settings; answers may not directly address questions."
            )
        return recommendations
