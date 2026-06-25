"""Tests for the DocuLens RAGAS evaluation framework."""

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.deps import get_evaluation_service
from app.evaluation.dataset_builder import EvaluationDatasetBuilder
from app.evaluation.schemas import EvaluationReport
from app.evaluation.service import EvaluationService
from app.main import create_app


class FakeRunner:
    """Deterministic metric runner for tests."""

    def evaluate(self, dataset):
        return {
            "faithfulness": 0.94,
            "context_precision": 0.91,
            "context_recall": 0.88,
            "answer_relevancy": 0.95,
        }


def sample_records():
    """Return a small evaluation dataset."""

    return [
        {
            "question": "What is machine learning?",
            "ground_truth": "Machine learning learns from data.",
            "retrieved_context": ["Machine learning learns from data."],
            "generated_answer": "Machine learning learns from data.",
            "metadata": {"source": "AI_Book.pdf", "page": 12},
        }
    ]


def test_dataset_builder_json_round_trip(tmp_path: Path):
    builder = EvaluationDatasetBuilder()
    dataset = builder.from_records(sample_records(), metadata={"run_id": "json-run"})
    path = tmp_path / "dataset.json"

    builder.save(dataset, path)
    loaded = builder.load(path)

    assert loaded.size == 1
    assert loaded.metadata["run_id"] == "json-run"
    assert loaded.examples[0].retrieved_context == [
        "Machine learning learns from data."
    ]


def test_dataset_builder_csv_round_trip(tmp_path: Path):
    builder = EvaluationDatasetBuilder()
    dataset = builder.from_records(sample_records())
    path = tmp_path / "dataset.csv"

    builder.save(dataset, path)
    loaded = builder.load(path)

    assert loaded.size == 1
    assert loaded.examples[0].metadata["source"] == "AI_Book.pdf"


def test_evaluation_service_runs_and_saves_reports(tmp_path: Path):
    service = EvaluationService(runner=FakeRunner())
    dataset = service.dataset_builder.from_records(sample_records())

    report = service.run_evaluation(
        dataset, dataset_path="dataset.json", run_id="run-a"
    )
    paths = service.save_report(report, tmp_path)

    assert report.metrics["faithfulness"] == 0.94
    assert report.average_score == 0.92
    assert paths["json"].exists()
    assert paths["csv"].exists()
    assert paths["markdown"].exists()
    assert "DocuLens RAG Evaluation Report" in paths["markdown"].read_text()


def test_compare_runs(tmp_path: Path):
    service = EvaluationService(runner=FakeRunner())
    writer = service.report_writer
    report_a = EvaluationReport(
        run_id="a",
        dataset_size=1,
        metrics={"faithfulness": 0.5, "context_precision": 0.6},
        average_score=0.55,
    )
    report_b = EvaluationReport(
        run_id="b",
        dataset_size=1,
        metrics={"faithfulness": 0.7, "context_precision": 0.8},
        average_score=0.75,
    )
    path_a = writer.save(report_a, tmp_path)["json"]
    path_b = writer.save(report_b, tmp_path)["json"]

    comparison = service.compare_runs([path_a, path_b])

    assert comparison.best_run_id == "b"
    assert comparison.metric_deltas["faithfulness"] == 0.2


def test_evaluation_endpoint_uses_dependency_override(tmp_path: Path):
    app = create_app()
    service = EvaluationService(runner=FakeRunner())
    dataset_path = tmp_path / "dataset.json"
    service.dataset_builder.save(
        service.dataset_builder.from_records(sample_records()),
        dataset_path,
    )
    app.dependency_overrides[get_evaluation_service] = lambda: service

    client = TestClient(app)
    response = client.post(
        "/api/v1/evaluate",
        json={
            "dataset_path": str(dataset_path),
            "output_dir": str(tmp_path / "reports"),
            "run_id": "api-run",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["report"]["metrics"]["answer_relevancy"] == 0.95
    assert Path(data["report_paths"]["json"]).exists()


def test_cli_compare(tmp_path: Path):
    service = EvaluationService(runner=FakeRunner())
    report = EvaluationReport(
        run_id="cli-a",
        dataset_size=1,
        metrics={"faithfulness": 0.9},
        average_score=0.9,
    )
    path = service.report_writer.save(report, tmp_path)["json"]

    result = subprocess.run(
        [sys.executable, "evaluate.py", "--compare", str(path), str(path)],
        cwd=Path(__file__).resolve().parents[2],
        text=True,
        capture_output=True,
        check=True,
    )

    payload = json.loads(result.stdout)
    assert payload["best_run_id"] == "cli-a"
