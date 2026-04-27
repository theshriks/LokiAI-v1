from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.services import get_checkpoint_service
from app.schemas.checkpoints import CheckpointResponse
from app.services.checkpoints import CheckpointService

router = APIRouter(prefix="/checkpoints", tags=["checkpoints"])


def _to_response(checkpoint) -> CheckpointResponse:
    return CheckpointResponse(
        id=checkpoint.id,
        name=checkpoint.name,
        model_id=checkpoint.model_id,
        training_job_id=checkpoint.training_job_id,
        file_path=checkpoint.file_path,
        size_bytes=checkpoint.size_bytes,
        step=checkpoint.step,
        loss=checkpoint.loss,
        created_at=checkpoint.created_at,
        created_by=checkpoint.created_by,
    )


@router.get("", response_model=list[CheckpointResponse])
async def list_checkpoints(
    project_id: str | None = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    checkpoint_service: CheckpointService = Depends(get_checkpoint_service),
) -> list[CheckpointResponse]:
    try:
        checkpoints = checkpoint_service.list_checkpoints_for_user(
            actor_user_id=current_user.user_id,
            project_id=project_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return [_to_response(checkpoint) for checkpoint in checkpoints]


@router.get("/{checkpoint_id}", response_model=CheckpointResponse)
async def get_checkpoint(
    checkpoint_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    checkpoint_service: CheckpointService = Depends(get_checkpoint_service),
) -> CheckpointResponse:
    try:
        checkpoint = checkpoint_service.get_checkpoint_for_user(
            checkpoint_id=checkpoint_id,
            actor_user_id=current_user.user_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return _to_response(checkpoint)


@router.get("/{checkpoint_id}/download")
async def download_checkpoint(
    checkpoint_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    checkpoint_service: CheckpointService = Depends(get_checkpoint_service),
 ) -> FileResponse:
    try:
        checkpoint = checkpoint_service.get_checkpoint_for_user(
            checkpoint_id=checkpoint_id,
            actor_user_id=current_user.user_id,
        )
        file_path = checkpoint_service.get_download_path_for_user(
            checkpoint_id=checkpoint_id,
            actor_user_id=current_user.user_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return FileResponse(
        path=file_path,
        media_type="application/octet-stream",
        filename=checkpoint.name,
    )


@router.post("/upload", response_model=CheckpointResponse, status_code=status.HTTP_201_CREATED)
async def upload_checkpoint(
    project_id: str = Form(..., min_length=1),
    training_job_id: str | None = Form(default=None),
    model_id: str | None = Form(default=None),
    step: int | None = Form(default=None),
    loss: float | None = Form(default=None),
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    checkpoint_service: CheckpointService = Depends(get_checkpoint_service),
) -> CheckpointResponse:
    try:
        checkpoint = await checkpoint_service.upload_checkpoint(
            project_id=project_id,
            created_by=current_user.user_id,
            upload=file,
            training_job_id=training_job_id,
            model_id=model_id,
            step=step,
            loss=loss,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _to_response(checkpoint)


@router.delete("/{checkpoint_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_checkpoint(
    checkpoint_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    checkpoint_service: CheckpointService = Depends(get_checkpoint_service),
) -> None:
    try:
        checkpoint_service.delete_checkpoint_for_user(
            checkpoint_id=checkpoint_id,
            actor_user_id=current_user.user_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
