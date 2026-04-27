from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.services.container import ServiceContainer
from app.services.projection_builder import DatasetProjection


_ALLOWED_EXTENSIONS = {".jsonl", ".json", ".txt", ".csv"}


class DatasetService:
    def __init__(self, services: ServiceContainer) -> None:
        self._services = services

    async def upload_dataset(self, *, upload: UploadFile, project_id: str, uploaded_by: str) -> DatasetProjection:
        project = self._services.projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != uploaded_by:
            raise AuthorizationError("You do not have access to this project.")

        if not (upload.filename or "").strip():
            await upload.close()
            raise ValidationError("Dataset filename must be provided.")
        suffix = Path(upload.filename or "").suffix.lower()
        if suffix not in _ALLOWED_EXTENSIONS:
            await upload.close()
            raise ValidationError("Unsupported dataset file type.")

        dataset_id = str(uuid4())
        storage_name = f"{dataset_id}{suffix}"
        file_path, size_bytes = await self._services.storage_service.save_file(
            upload=upload,
            destination_dir=self._services.settings.upload_dir,
            stored_name=storage_name,
        )

        uploaded_at = datetime.now(timezone.utc).isoformat()
        dataset = DatasetProjection(
            id=dataset_id,
            name=upload.filename or storage_name,
            file_path=str(file_path),
            size_bytes=size_bytes,
            format=suffix.lstrip("."),
            project_id=project_id,
            uploaded_by=uploaded_by,
            uploaded_at=uploaded_at,
            status="available",
        )
        event = self._services.shrikdb_client.append_event(
            stream_id=f"dataset-{dataset.id}",
            event_type="dataset.uploaded",
            payload=dataset.model_dump(),
            metadata={"actor_user_id": uploaded_by, "project_id": project_id},
        )
        self._services.projection_builder.apply_event(event)
        return dataset

    def list_datasets_for_user(self, *, user_id: str, project_id: str | None = None) -> list[DatasetProjection]:
        state = self._services.projection_builder.state
        if project_id is not None:
            project = state.projects.get(project_id)
            if project is None:
                raise ResourceNotFoundError("Project not found.")
            if project.created_by != user_id:
                raise AuthorizationError("You do not have access to this project.")

        datasets = [dataset for dataset in state.datasets.values() if dataset.uploaded_by == user_id]
        if project_id is not None:
            datasets = [dataset for dataset in datasets if dataset.project_id == project_id]
        return sorted(datasets, key=lambda dataset: dataset.uploaded_at)

    def get_dataset_for_user(self, dataset_id: str, user_id: str) -> DatasetProjection:
        dataset = self._services.projection_builder.state.datasets.get(dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset not found.")
        if dataset.uploaded_by != user_id:
            raise AuthorizationError("You do not have access to this dataset.")
        return dataset

    def delete_dataset_for_user(self, dataset_id: str, user_id: str) -> None:
        dataset = self._services.projection_builder.state.datasets.get(dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset not found.")
        if dataset.uploaded_by != user_id:
            raise AuthorizationError("You do not have access to this dataset.")

        self._services.storage_service.delete_file(dataset.file_path)
        event = self._services.shrikdb_client.append_event(
            stream_id=f"dataset-{dataset.id}",
            event_type="dataset.deleted",
            payload={"id": dataset.id, "project_id": dataset.project_id},
            metadata={"actor_user_id": user_id},
        )
        self._services.projection_builder.apply_event(event)
