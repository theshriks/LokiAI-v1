from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    ResourceNotFoundError,
    UnsupportedEvaluationExecutionError,
    ValidationError,
)
from app.services.container import ServiceContainer
from app.services.projection_builder import EvaluationProjection


class EvaluationService:
    def __init__(self, services: ServiceContainer) -> None:
        self._services = services

    def create_evaluation(
        self,
        *,
        project_id: str,
        created_by: str,
        evaluation_type: str,
        metadata: dict[str, Any] | None = None,
        dataset_id: str | None = None,
        model_id: str | None = None,
        checkpoint_id: str | None = None,
    ) -> EvaluationProjection:
        project = self._require_owned_project(project_id, created_by)
        resolved_model_id, resolved_checkpoint_id = self._validate_target(
            project_id=project.id,
            model_id=model_id,
            checkpoint_id=checkpoint_id,
        )
        resolved_dataset_id = self._validate_dataset(project_id=project.id, dataset_id=dataset_id)

        evaluation = EvaluationProjection(
            id=str(uuid4()),
            project_id=project.id,
            evaluation_type=evaluation_type,
            status="pending",
            created_at=datetime.now(timezone.utc).isoformat(),
            created_by=created_by,
            dataset_id=resolved_dataset_id,
            model_id=resolved_model_id,
            checkpoint_id=resolved_checkpoint_id,
            metadata=metadata or {},
        )
        event = self._services.shrikdb_client.append_event(
            stream_id=f"evaluation-{evaluation.id}",
            event_type="evaluation.created",
            payload=evaluation.model_dump(),
            metadata={"actor_user_id": created_by, "project_id": project.id},
        )
        self._services.projection_builder.apply_event(event)
        return evaluation

    def list_evaluations_for_user(self, *, actor_user_id: str, project_id: str | None = None) -> list[EvaluationProjection]:
        if project_id is not None:
            self._require_owned_project(project_id, actor_user_id)

        evaluations: list[EvaluationProjection] = []
        state = self._services.projection_builder.state
        for evaluation in state.evaluations.values():
            project = state.projects.get(evaluation.project_id)
            if project is None or project.created_by != actor_user_id:
                continue
            if project_id is not None and evaluation.project_id != project_id:
                continue
            evaluations.append(evaluation)
        return sorted(evaluations, key=lambda evaluation: evaluation.created_at)

    def get_evaluation_for_user(self, evaluation_id: str, actor_user_id: str) -> EvaluationProjection:
        evaluation = self._services.projection_builder.state.evaluations.get(evaluation_id)
        if evaluation is None:
            raise ResourceNotFoundError("Evaluation not found.")
        self._require_owned_project(evaluation.project_id, actor_user_id)
        return evaluation

    def start_evaluation(self, *, evaluation_id: str, actor_user_id: str) -> EvaluationProjection:
        evaluation = self.get_evaluation_for_user(evaluation_id, actor_user_id)
        if evaluation.status != "pending":
            raise ConflictError("Only pending evaluations can be started.")
        if self._services.settings.evaluation_backend == "disabled":
            error_message = (
                "Evaluation execution backend is disabled. Configure a real evaluation backend to run evaluations."
            )
            event = self._services.shrikdb_client.append_event(
                stream_id=f"evaluation-{evaluation.id}",
                event_type="evaluation.failed",
                payload={
                    "id": evaluation.id,
                    "failed_at": datetime.now(timezone.utc).isoformat(),
                    "error_message": error_message,
                },
                metadata={"actor_user_id": actor_user_id, "project_id": evaluation.project_id},
            )
            self._services.projection_builder.apply_event(event)
            raise UnsupportedEvaluationExecutionError(error_message)
        raise UnsupportedEvaluationExecutionError("Unsupported evaluation backend configuration.")

    def _require_owned_project(self, project_id: str, actor_user_id: str):
        project = self._services.projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != actor_user_id:
            raise AuthorizationError("You do not have access to this project.")
        return project

    def _validate_dataset(self, *, project_id: str, dataset_id: str | None) -> str | None:
        if dataset_id is None:
            return None
        dataset = self._services.projection_builder.state.datasets.get(dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset not found.")
        if dataset.project_id != project_id:
            raise ValidationError("Dataset does not belong to the provided project.")
        return dataset.id

    def _validate_target(
        self,
        *,
        project_id: str,
        model_id: str | None,
        checkpoint_id: str | None,
    ) -> tuple[str | None, str | None]:
        if bool(model_id) == bool(checkpoint_id):
            raise ValidationError("Exactly one of model_id or checkpoint_id must be provided.")

        if checkpoint_id is not None:
            checkpoint = self._services.projection_builder.state.checkpoints.get(checkpoint_id)
            if checkpoint is None:
                raise ResourceNotFoundError("Checkpoint not found.")
            if checkpoint.project_id != project_id:
                raise ValidationError("Checkpoint does not belong to the provided project.")
            return None, checkpoint.id

        if model_id is None:
            raise ValidationError("An evaluation target must be provided.")
        model = self._services.projection_builder.state.models.get(model_id)
        if model is None:
            raise ResourceNotFoundError("Model not found.")
        if model.project_id != project_id:
            raise ValidationError("Model does not belong to the provided project.")
        return model.id, None
