from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.core.exceptions import AuthorizationError, ResourceNotFoundError
from app.services.container import ServiceContainer
from app.services.projection_builder import ProjectProjection


class ProjectService:
    def __init__(self, services: ServiceContainer) -> None:
        self._services = services

    def create_project(self, *, name: str, description: str | None, created_by: str) -> ProjectProjection:
        created_at = datetime.now(timezone.utc).isoformat()
        project = ProjectProjection(
            id=str(uuid4()),
            name=name,
            description=description,
            created_at=created_at,
            created_by=created_by,
        )
        event = self._services.shrikdb_client.append_event(
            stream_id=f"project-{project.id}",
            event_type="project.created",
            payload=project.model_dump(),
            metadata={"actor_user_id": created_by},
        )
        self._services.projection_builder.apply_event(event)
        return project

    def list_projects_for_user(self, user_id: str) -> list[ProjectProjection]:
        projects = [
            project for project in self._services.projection_builder.state.projects.values() if project.created_by == user_id
        ]
        return sorted(projects, key=lambda project: project.created_at)

    def get_project_for_user(self, project_id: str, user_id: str) -> ProjectProjection:
        project = self._services.projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != user_id:
            raise AuthorizationError("You do not have access to this project.")
        return project

    def delete_project_for_user(self, project_id: str, user_id: str) -> None:
        project = self._services.projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != user_id:
            raise AuthorizationError("You do not have access to this project.")
        self._delete_project_files(project_id)
        event = self._services.shrikdb_client.append_event(
            stream_id=f"project-{project.id}",
            event_type="project.deleted",
            payload={"id": project.id},
            metadata={"actor_user_id": user_id},
        )
        self._services.projection_builder.apply_event(event)

    def _delete_project_files(self, project_id: str) -> None:
        state = self._services.projection_builder.state
        file_paths: set[Path] = set()

        for dataset in state.datasets.values():
            if dataset.project_id == project_id:
                file_paths.add(Path(dataset.file_path).resolve())

        for checkpoint in state.checkpoints.values():
            if checkpoint.project_id == project_id:
                file_paths.add(Path(checkpoint.file_path).resolve())

        for file_path in sorted(file_paths, key=str):
            self._services.storage_service.delete_file(file_path)

    def get_dataset_count(self, project_id: str) -> int:
        return sum(
            1 for dataset in self._services.projection_builder.state.datasets.values() if dataset.project_id == project_id
        )

    def get_training_job_count(self, project_id: str) -> int:
        return sum(
            1 for job in self._services.projection_builder.state.training_jobs.values() if job.project_id == project_id
        )
