"""Evaluation endpoint.

This endpoint exposes the reusable RAGAS evaluation framework through FastAPI.
It either runs an evaluation for a provided dataset path or returns the latest
saved metrics when no dataset is supplied.
"""

import logging

from fastapi import APIRouter, HTTPException

from app.api.deps import EvaluationServiceDep, SettingsDep
from app.evaluation.schemas import EvaluationRequest, EvaluationResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["evaluation"])


@router.post("/evaluate", response_model=EvaluationResponse)
def evaluate_rag(
    request: EvaluationRequest,
    evaluation_service: EvaluationServiceDep,
    settings: SettingsDep,
) -> EvaluationResponse:
    """Run RAGAS evaluation or return the latest evaluation report."""

    output_dir = request.output_dir or settings.evaluation_report_dir

    try:
        if request.dataset_path:
            dataset = evaluation_service.load_dataset(request.dataset_path)
            report = evaluation_service.run_evaluation(
                dataset,
                dataset_path=request.dataset_path,
                run_id=request.run_id,
            )
            paths = evaluation_service.save_report(report, output_dir)
            return EvaluationResponse(
                report=report,
                report_paths={name: str(path) for name, path in paths.items()},
            )

        latest = evaluation_service.latest_report(output_dir)
        return EvaluationResponse(report=latest)
    except FileNotFoundError as exc:
        logger.warning("Evaluation report or dataset not found: %s", exc)
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        logger.warning("Invalid evaluation request: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Evaluation failed", exc_info=True)
        raise HTTPException(status_code=500, detail="Evaluation failed") from exc
