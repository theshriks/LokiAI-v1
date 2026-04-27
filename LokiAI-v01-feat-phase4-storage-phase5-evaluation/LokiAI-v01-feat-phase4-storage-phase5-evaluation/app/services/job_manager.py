from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.core.exceptions import AuthorizationError, ConflictError, ResourceNotFoundError, ValidationError
from app.services.projection_builder import ProjectionBuilder, TrainingJobProjection
from app.services.shrikdb_client import BaseShrikDBClient, EventRecord
from app.services.websocket_manager import WebSocketManager


class JobManager:
    def __init__(
        self,
        shrikdb_client: BaseShrikDBClient,
        projection_builder: ProjectionBuilder,
        websocket_manager: WebSocketManager,
    ) -> None:
        self._shrikdb_client = shrikdb_client
        self._projection_builder = projection_builder
        self._websocket_manager = websocket_manager
        self._active_job_ids: set[str] = set()

    async def create_job(self, *, project_id: str, created_by: str) -> TrainingJobProjection:
        self._require_owned_project(project_id, created_by)
        payload = {
            "id": str(uuid4()),
            "project_id": project_id,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "started_by": created_by,
        }
        event = self._append_and_apply(
            stream_id=f"training-{payload['id']}",
            event_type="training.started",
            payload=payload,
            metadata={"actor_user_id": created_by, "project_id": project_id},
        )
        self._active_job_ids.add(payload["id"])
        await self._broadcast_event(event)
        return self._projection_builder.state.training_jobs[payload["id"]]

    async def update_job_progress(
        self,
        *,
        job_id: str,
        actor_user_id: str,
        step: str,
        details: dict[str, Any] | None = None,
    ) -> TrainingJobProjection:
        if not step.strip():
            raise ValidationError("Training step must be a non-empty string.")
        job = self._require_owned_job(job_id, actor_user_id)
        if job.status != "running" or job_id not in self._active_job_ids:
            raise ConflictError("Only running jobs can receive progress updates.")

        payload = {"id": job_id, "step": step, "details": details or {}}
        event = self._append_and_apply(
            stream_id=f"training-{job_id}",
            event_type="training.step",
            payload=payload,
            metadata={"actor_user_id": actor_user_id, "project_id": job.project_id},
        )
        await self._broadcast_event(event)
        return self._projection_builder.state.training_jobs[job_id]

    async def complete_job(self, *, job_id: str, actor_user_id: str) -> TrainingJobProjection:
        job = self._require_owned_job(job_id, actor_user_id)
        if job.status != "running" or job_id not in self._active_job_ids:
            raise ConflictError("Only running jobs can be completed.")

        payload = {"id": job_id, "completed_at": datetime.now(timezone.utc).isoformat()}
        event = self._append_and_apply(
            stream_id=f"training-{job_id}",
            event_type="training.completed",
            payload=payload,
            metadata={"actor_user_id": actor_user_id, "project_id": job.project_id},
        )
        self._active_job_ids.discard(job_id)
        await self._broadcast_event(event)
        return self._projection_builder.state.training_jobs[job_id]

    async def fail_job(self, *, job_id: str, actor_user_id: str, error_message: str) -> TrainingJobProjection:
        if not error_message.strip():
            raise ValidationError("Failure reason must be provided.")
        job = self._require_owned_job(job_id, actor_user_id)
        if job.status != "running" or job_id not in self._active_job_ids:
            raise ConflictError("Only running jobs can fail.")

        payload = {
            "id": job_id,
            "failed_at": datetime.now(timezone.utc).isoformat(),
            "error_message": error_message,
        }
        event = self._append_and_apply(
            stream_id=f"training-{job_id}",
            event_type="training.failed",
            payload=payload,
            metadata={"actor_user_id": actor_user_id, "project_id": job.project_id},
        )
        self._active_job_ids.discard(job_id)
        await self._broadcast_event(event)
        return self._projection_builder.state.training_jobs[job_id]

    def get_job_status(self, *, job_id: str, actor_user_id: str) -> TrainingJobProjection:
        return self._require_owned_job(job_id, actor_user_id)

    def list_jobs(self, *, actor_user_id: str, project_id: str | None = None) -> list[TrainingJobProjection]:
        state = self._projection_builder.state
        if project_id is not None:
            self._require_owned_project(project_id, actor_user_id)

        jobs = []
        for job in state.training_jobs.values():
            project = state.projects.get(job.project_id)
            if project is None or project.created_by != actor_user_id:
                continue
            if project_id is not None and job.project_id != project_id:
                continue
            jobs.append(job)
        return sorted(jobs, key=lambda job: job.started_at)

    def _append_and_apply(
        self,
        *,
        stream_id: str,
        event_type: str,
        payload: dict[str, Any],
        metadata: dict[str, Any],
    ) -> EventRecord:
        event = self._shrikdb_client.append_event(
            stream_id=stream_id,
            event_type=event_type,
            payload=payload,
            metadata=metadata,
        )
        self._projection_builder.apply_event(event)
        return event

    async def _broadcast_event(self, event: EventRecord) -> None:
        await self._websocket_manager.broadcast_job_update(
            job_id=event.payload["id"],
            message_type=event.event_type,
            data=event.payload,
        )

    def _require_owned_job(self, job_id: str, actor_user_id: str) -> TrainingJobProjection:
        state = self._projection_builder.state
        job = state.training_jobs.get(job_id)
        if job is None:
            raise ResourceNotFoundError("Training job not found.")
        self._require_owned_project(job.project_id, actor_user_id)
        return job

    def _require_owned_project(self, project_id: str, actor_user_id: str) -> None:
        project = self._projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != actor_user_id:
            raise AuthorizationError("You do not have access to this project.")
