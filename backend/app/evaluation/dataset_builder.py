"""Evaluation dataset builder.

Loads and writes CSV/JSON datasets in a stable format that can be reused across
experiments involving different embeddings, retrievers, prompts, or models.
"""

import csv
import json
from pathlib import Path
from typing import Any

from app.evaluation.schemas import EvaluationDataset, EvaluationExample, as_path


class EvaluationDatasetBuilder:
    """Build, load, and save evaluation datasets."""

    CONTEXT_SEPARATOR = " ||| "

    def from_records(
        self,
        records: list[dict[str, Any]],
        metadata: dict[str, Any] | None = None,
    ) -> EvaluationDataset:
        """Create a typed dataset from dictionaries."""

        examples = [self._record_to_example(record) for record in records]
        return EvaluationDataset(examples=examples, metadata=metadata or {})

    def load(self, path: str | Path) -> EvaluationDataset:
        """Load a CSV or JSON evaluation dataset."""

        dataset_path = as_path(path)
        suffix = dataset_path.suffix.lower()

        if suffix == ".json":
            return self._load_json(dataset_path)
        if suffix == ".csv":
            return self._load_csv(dataset_path)

        raise ValueError(f"Unsupported evaluation dataset format: {suffix}")

    def save(self, dataset: EvaluationDataset, path: str | Path) -> Path:
        """Save a dataset as CSV or JSON based on file extension."""

        output_path = as_path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if output_path.suffix.lower() == ".json":
            payload = {
                "metadata": dataset.metadata,
                "examples": [example.model_dump() for example in dataset.examples],
            }
            output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return output_path

        if output_path.suffix.lower() == ".csv":
            with output_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "question",
                        "ground_truth",
                        "retrieved_context",
                        "generated_answer",
                        "metadata",
                    ],
                )
                writer.writeheader()
                for example in dataset.examples:
                    writer.writerow(
                        {
                            "question": example.question,
                            "ground_truth": example.ground_truth,
                            "retrieved_context": json.dumps(example.retrieved_context),
                            "generated_answer": example.generated_answer,
                            "metadata": json.dumps(example.metadata),
                        }
                    )
            return output_path

        raise ValueError(f"Unsupported evaluation dataset format: {output_path.suffix}")

    def _load_json(self, path: Path) -> EvaluationDataset:
        """Load a JSON dataset from list or object format."""

        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            return self.from_records(payload)
        return self.from_records(
            payload.get("examples", []),
            metadata=payload.get("metadata", {}),
        )

    def _load_csv(self, path: Path) -> EvaluationDataset:
        """Load a CSV dataset."""

        with path.open(newline="", encoding="utf-8") as file:
            records = list(csv.DictReader(file))
        return self.from_records(records)

    def _record_to_example(self, record: dict[str, Any]) -> EvaluationExample:
        """Normalize one CSV/JSON row into the canonical schema."""

        return EvaluationExample(
            question=record["question"],
            ground_truth=record["ground_truth"],
            retrieved_context=self._parse_contexts(
                record.get("retrieved_context")
                or record.get("contexts")
                or record.get("context")
                or []
            ),
            generated_answer=record.get("generated_answer")
            or record.get("answer")
            or "",
            metadata=self._parse_metadata(record.get("metadata", {})),
        )

    def _parse_contexts(self, value: Any) -> list[str]:
        """Parse contexts from JSON lists, strings, or CSV delimiters."""

        if isinstance(value, list):
            return [str(item) for item in value]
        if not value:
            return []
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed]
            except json.JSONDecodeError:
                pass
            return [
                part.strip()
                for part in value.split(self.CONTEXT_SEPARATOR)
                if part.strip()
            ]
        return [str(value)]

    @staticmethod
    def _parse_metadata(value: Any) -> dict[str, Any]:
        """Parse optional row metadata."""

        if isinstance(value, dict):
            return value
        if isinstance(value, str) and value.strip():
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, dict) else {}
            except json.JSONDecodeError:
                return {}
        return {}
