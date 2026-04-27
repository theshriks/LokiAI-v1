from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from pydantic import BaseModel, ConfigDict

from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.services.projection_builder import ProjectionBuilder
from app.services.shrikdb_client import BaseShrikDBClient
from app.services.storage_service import StorageService


class CheckpointProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    project_id: str
    model_id: str | None = None
    training_job_id: str | None = None
    file_path: str
    size_bytes: int
    step: int | None = None
    loss: float | None = None
    created_at: str
    created_by: str


class CheckpointService:
    def __init__(
        self,
        *,
        checkpoint_dir: Path,
        shrikdb_client: BaseShrikDBClient,
        projection_builder: ProjectionBuilder,
        storage_service: StorageService,
    ) -> None:
        self._checkpoint_dir = checkpoint_dir
        self._shrikdb_client = shrikdb_client
        self._projection_builder = projection_builder
        self._storage_service = storage_service

    async def upload_checkpoint(
        self,
        *,
        project_id: str,
        created_by: str,
        upload: UploadFile,
        training_job_id: str | None = None,
        model_id: str | None = None,
        step: int | None = None,
        loss: float | None = None,
    ) -> CheckpointProjection:
        project = self._require_owned_project(project_id, created_by)
        if not (upload.filename or "").strip():
            await upload.close()
            raise ValidationError("Checkpoint filename must be provided.")
        if step is not None and step < 0:
            await upload.close()
            raise ValidationError("Checkpoint step must be non-negative.")

        if training_job_id is not None:
            job = self._projection_builder.state.training_jobs.get(training_job_id)
            if job is None:
                await upload.close()
                raise ResourceNotFoundError("Training job not found.")
            if job.project_id != project_id:
                await upload.close()
                raise ValidationError("Training job does not belong to the provided project.")

        if model_id is not None:
            model = self._projection_builder.state.models.get(model_id)
            if model is None:
                await upload.close()
                raise ResourceNotFoundError("Model not found.")
            if model.project_id != project_id:
                await upload.close()
                raise ValidationError("Model does not belong to the provided project.")

        checkpoint_id = str(uuid4())
        suffix = Path(upload.filename or "").suffix
        stored_name = f"{checkpoint_id}{suffix}"
        file_path, size_bytes = await self._storage_service.save_file(
            upload=upload,
            destination_dir=self._checkpoint_dir,
            stored_name=stored_name,
        )
        payload = {
            "id": checkpoint_id,
            "name": upload.filename or stored_name,
            "project_id": project.id,
            "model_id": model_id,
            "training_job_id": training_job_id,
            "file_path": str(file_path),
            "size_bytes": size_bytes,
            "step": step,
            "loss": loss,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "created_by": created_by,
        }
        event = self._shrikdb_client.append_event(
            stream_id=f"checkpoint-{checkpoint_id}",
            event_type="checkpoint.uploaded",
            payload=payload,
            metadata={"actor_user_id": created_by, "project_id": project.id},
        )
        self._projection_builder.apply_event(event)
        return CheckpointProjection.model_validate(payload)

    def list_checkpoints_for_user(self, *, actor_user_id: str, project_id: str | None = None) -> list[CheckpointProjection]:
        if project_id is not None:
            self._require_owned_project(project_id, actor_user_id)

        checkpoints: list[CheckpointProjection] = []
        for checkpoint in self._projection_builder.state.checkpoints.values():
            project = self._projection_builder.state.projects.get(checkpoint.project_id)
            if project is None or project.created_by != actor_user_id:
                continue
            if project_id is not None and checkpoint.project_id != project_id:
                continue
            checkpoints.append(checkpoint)
        return sorted(checkpoints, key=lambda checkpoint: checkpoint.created_at)

    def get_checkpoint_for_user(self, *, checkpoint_id: str, actor_user_id: str) -> CheckpointProjection:
        checkpoint = self._projection_builder.state.checkpoints.get(checkpoint_id)
        if checkpoint is None:
            raise ResourceNotFoundError("Checkpoint not found.")
        self._require_owned_project(checkpoint.project_id, actor_user_id)
        return checkpoint

    def delete_checkpoint_for_user(self, *, checkpoint_id: str, actor_user_id: str) -> None:
        checkpoint = self.get_checkpoint_for_user(checkpoint_id=checkpoint_id, actor_user_id=actor_user_id)
        self._storage_service.delete_file(checkpoint.file_path)
        event = self._shrikdb_client.append_event(
            stream_id=f"checkpoint-{checkpoint.id}",
            event_type="checkpoint.deleted",
            payload={"id": checkpoint.id, "project_id": checkpoint.project_id},
            metadata={"actor_user_id": actor_user_id, "project_id": checkpoint.project_id},
        )
        self._projection_builder.apply_event(event)

    def get_download_path_for_user(self, *, checkpoint_id: str, actor_user_id: str) -> Path:
        checkpoint = self.get_checkpoint_for_user(checkpoint_id=checkpoint_id, actor_user_id=actor_user_id)
        file_path = Path(checkpoint.file_path).resolve()
        if not self._storage_service.file_exists(file_path):
            raise ResourceNotFoundError("Checkpoint file not found on disk.")
        return file_path

    def _require_owned_project(self, project_id: str, actor_user_id: str):
        project = self._projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != actor_user_id:
            raise AuthorizationError("You do not have access to this project.")
        return project
