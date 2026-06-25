"""Evaluation report generation.

Reports are written as JSON, CSV, and Markdown so they can be consumed by
humans, CI jobs, dashboards, and future experiment tracking tools.
"""

import csv
import json
from pathlib import Path

from app.evaluation.schemas import EvaluationReport


class EvaluationReportWriter:
    """Persist reports in JSON, CSV, and Markdown formats."""

    def save(self, report: EvaluationReport, output_dir: str | Path) -> dict[str, Path]:
        """Write all report formats and return their paths."""

        report_dir = Path(output_dir)
        report_dir.mkdir(parents=True, exist_ok=True)
        stem = f"evaluation_{report.run_id}"

        paths = {
            "json": report_dir / f"{stem}.json",
            "csv": report_dir / f"{stem}.csv",
            "markdown": report_dir / f"{stem}.md",
        }
        self._write_json(report, paths["json"])
        self._write_csv(report, paths["csv"])
        self._write_markdown(report, paths["markdown"])
        return paths

    def load_report(self, path: str | Path) -> EvaluationReport:
        """Load a JSON report."""

        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return EvaluationReport.model_validate(payload)

    def latest_report(self, report_dir: str | Path) -> EvaluationReport:
        """Load the latest JSON report from a directory."""

        reports = sorted(Path(report_dir).glob("evaluation_*.json"), reverse=True)
        if not reports:
            raise FileNotFoundError(f"No evaluation reports found in {report_dir}")
        return self.load_report(reports[0])

    def _write_json(self, report: EvaluationReport, path: Path) -> None:
        path.write_text(report.model_dump_json(indent=2), encoding="utf-8")

    def _write_csv(self, report: EvaluationReport, path: Path) -> None:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["metric", "score"])
            for metric, score in report.metrics.items():
                writer.writerow([metric, score])
            writer.writerow(["average_score", report.average_score])

    def _write_markdown(self, report: EvaluationReport, path: Path) -> None:
        path.write_text(self.to_markdown(report), encoding="utf-8")

    def to_markdown(self, report: EvaluationReport) -> str:
        """Render a human-readable report summary."""

        metric_lines = [
            f"| {metric} | {score:.4f} |" for metric, score in report.metrics.items()
        ]
        recommendation_lines = [
            f"- {recommendation}" for recommendation in report.recommendations
        ] or ["- No recommendations. Scores are within the target range."]

        return "\n".join(
            [
                "# DocuLens RAG Evaluation Report",
                "",
                f"- Evaluation Date: {report.evaluation_date.isoformat()}",
                f"- Dataset Size: {report.dataset_size}",
                f"- Average Score: {report.average_score:.4f}",
                f"- Best Performing Metric: {report.best_metric or 'n/a'}",
                f"- Lowest Performing Metric: {report.lowest_metric or 'n/a'}",
                "",
                "## Metric Scores",
                "",
                "| Metric | Score |",
                "| --- | ---: |",
                *metric_lines,
                "",
                "## Recommendations",
                "",
                *recommendation_lines,
                "",
            ]
        )
