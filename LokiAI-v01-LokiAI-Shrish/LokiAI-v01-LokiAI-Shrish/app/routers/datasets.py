from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.services import get_dataset_service
from app.schemas.datasets import DatasetResponse
from app.services.datasets import DatasetService

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    project_id: str = Form(..., min_length=1),
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetResponse:
    try:
        dataset = await dataset_service.upload_dataset(
            upload=file,
            project_id=project_id,
            uploaded_by=current_user.user_id,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return DatasetResponse.model_validate(dataset.model_dump())


@router.get("", response_model=list[DatasetResponse])
async def list_datasets(
    project_id: str | None = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> list[DatasetResponse]:
    try:
        datasets = dataset_service.list_datasets_for_user(user_id=current_user.user_id, project_id=project_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return [DatasetResponse.model_validate(dataset.model_dump()) for dataset in datasets]


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
    dataset_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetResponse:
    try:
        dataset = dataset_service.get_dataset_for_user(dataset_id, current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return DatasetResponse.model_validate(dataset.model_dump())


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> None:
    try:
        dataset_service.delete_dataset_for_user(dataset_id, current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
