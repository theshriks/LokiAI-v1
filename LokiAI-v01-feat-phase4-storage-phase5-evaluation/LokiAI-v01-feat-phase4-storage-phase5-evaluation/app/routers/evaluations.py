from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.exceptions import (
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    InferenceBackendDisabledError,
    InferenceBackendResponseError,
    InferenceBackendUnavailableError,
    ResourceNotFoundError,
    UnsupportedEvaluationExecutionError,
    ValidationError,
)
from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.services import get_evaluation_service
from app.schemas.evaluations import EvaluationCreateRequest, EvaluationResponse
from app.services.evaluations import EvaluationService

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


def _to_response(evaluation) -> EvaluationResponse:
    return EvaluationResponse.model_validate(evaluation.model_dump())


@router.post("", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
async def create_evaluation(
    request: EvaluationCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> EvaluationResponse:
    try:
        evaluation = evaluation_service.create_evaluation(
            project_id=request.project_id,
            created_by=current_user.user_id,
            evaluation_type=request.evaluation_type,
            metadata=request.metadata,
            dataset_id=request.dataset_id,
            model_id=request.model_id,
            checkpoint_id=request.checkpoint_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _to_response(evaluation)


@router.get("", response_model=list[EvaluationResponse])
async def list_evaluations(
    project_id: str | None = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> list[EvaluationResponse]:
    try:
        evaluations = evaluation_service.list_evaluations_for_user(
            actor_user_id=current_user.user_id,
            project_id=project_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return [_to_response(evaluation) for evaluation in evaluations]


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(
    evaluation_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> EvaluationResponse:
    try:
        evaluation = evaluation_service.get_evaluation_for_user(evaluation_id, current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return _to_response(evaluation)


@router.post("/{evaluation_id}/start", response_model=EvaluationResponse)
async def start_evaluation(
    evaluation_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> EvaluationResponse:
    try:
        evaluation = await evaluation_service.start_evaluation(
            evaluation_id=evaluation_id,
            actor_user_id=current_user.user_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except (ConfigurationError, InferenceBackendDisabledError, UnsupportedEvaluationExecutionError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except (InferenceBackendUnavailableError, InferenceBackendResponseError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return _to_response(evaluation)
