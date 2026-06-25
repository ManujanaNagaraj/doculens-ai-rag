"""DocuLens evaluation CLI.

Usage:
    python evaluate.py --dataset evaluation/datasets/sample.json --output evaluation/reports/
    python evaluate.py --compare evaluation/reports/run_a.json evaluation/reports/run_b.json
"""

import argparse
import json
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.evaluation.service import EvaluationService  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""

    parser = argparse.ArgumentParser(description="Run DocuLens RAGAS evaluation.")
    parser.add_argument("--dataset", help="CSV or JSON evaluation dataset path.")
    parser.add_argument(
        "--output",
        default="evaluation/reports",
        help="Directory where JSON, CSV, and Markdown reports are written.",
    )
    parser.add_argument(
        "--compare",
        nargs="+",
        help="Compare two or more saved JSON evaluation reports.",
    )
    parser.add_argument("--run-id", help="Optional experiment run id.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run evaluation or compare reports."""

    args = build_parser().parse_args(argv)
    service = EvaluationService()

    if args.compare:
        comparison = service.compare_runs(args.compare)
        print(comparison.model_dump_json(indent=2))
        return 0

    if not args.dataset:
        raise SystemExit("--dataset is required unless --compare is provided")

    dataset = service.load_dataset(args.dataset)
    report = service.run_evaluation(
        dataset, dataset_path=args.dataset, run_id=args.run_id
    )
    paths = service.save_report(report, args.output)
    print(
        json.dumps(
            {
                "metrics": report.metrics,
                "average_score": report.average_score,
                "reports": {name: str(path) for name, path in paths.items()},
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
