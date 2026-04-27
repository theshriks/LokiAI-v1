from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.exceptions import (
    AuthorizationError,
    ConfigurationError,
    InferenceBackendDisabledError,
    InferenceBackendResponseError,
    InferenceBackendUnavailableError,
    ResourceNotFoundError,
    ValidationError,
)
from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.services import get_inference_service
from app.schemas.inference import (
    InferenceGenerateRequest,
    InferenceGenerateResponse,
    InferenceHealthResponse,
)
from app.services.inference import InferenceService

router = APIRouter(prefix="/inference", tags=["inference"])


@router.get("/health", response_model=InferenceHealthResponse)
async def inference_health(
    inference_service: InferenceService = Depends(get_inference_service),
) -> InferenceHealthResponse:
    return InferenceHealthResponse.model_validate(inference_service.describe_backend())


@router.post("/generate", response_model=InferenceGenerateResponse)
async def generate_inference(
    request: InferenceGenerateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    inference_service: InferenceService = Depends(get_inference_service),
) -> InferenceGenerateResponse:
    try:
        response = await inference_service.generate(
            actor_user_id=current_user.user_id,
            project_id=request.project_id,
            model_id=request.model_id,
            checkpoint_id=request.checkpoint_id,
            prompt=request.prompt,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            stream=request.stream,
            metadata=request.metadata,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except InferenceBackendDisabledError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except (InferenceBackendUnavailableError, InferenceBackendResponseError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return InferenceGenerateResponse.model_validate(response.model_dump())
