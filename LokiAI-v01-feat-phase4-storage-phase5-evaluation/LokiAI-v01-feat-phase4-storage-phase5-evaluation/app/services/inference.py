from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.services.inference_backends import (
    BaseInferenceBackend,
    InferenceBackendRequest,
    InferenceBackendResult,
)
from app.services.projection_builder import CheckpointProjection, ModelProjection, ProjectionBuilder, ProjectProjection


class InferenceExecutionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    backend: str
    backend_model: str | None = None
    project_id: str
    model_id: str | None = None
    checkpoint_id: str | None = None
    output_text: str
    finish_reason: str | None = None
    usage: dict[str, int | None] = Field(default_factory=dict)
    timestamp: str


class InferenceService:
    def __init__(
        self,
        *,
        projection_builder: ProjectionBuilder,
        inference_backend: BaseInferenceBackend,
    ) -> None:
        self._projection_builder = projection_builder
        self._inference_backend = inference_backend

    async def generate(
        self,
        *,
        actor_user_id: str,
        project_id: str,
        prompt: str,
        max_tokens: int,
        temperature: float,
        top_p: float,
        stream: bool,
        metadata: dict[str, Any] | None = None,
        model_id: str | None = None,
        checkpoint_id: str | None = None,
    ) -> InferenceExecutionResponse:
        project = self._require_owned_project(project_id, actor_user_id)
        target_model_id, target_checkpoint_id = self._validate_target(
            project=project,
            model_id=model_id,
            checkpoint_id=checkpoint_id,
        )

        if stream:
            raise ValidationError("Streaming inference is not implemented in Day 3.")
        if not prompt.strip():
            raise ValidationError("Prompt must be a non-empty string.")

        backend_result = await self._inference_backend.generate(
            InferenceBackendRequest(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                metadata=metadata or {},
            )
        )
        return self._build_response(
            backend_result=backend_result,
            project_id=project.id,
            model_id=target_model_id,
            checkpoint_id=target_checkpoint_id,
        )

    def describe_backend(self) -> dict[str, Any]:
        return self._inference_backend.describe()

    def _validate_target(
        self,
        *,
        project: ProjectProjection,
        model_id: str | None,
        checkpoint_id: str | None,
    ) -> tuple[str | None, str | None]:
        if bool(model_id) == bool(checkpoint_id):
            raise ValidationError("Exactly one of model_id or checkpoint_id must be provided.")

        if checkpoint_id is not None:
            checkpoint = self._get_checkpoint(checkpoint_id)
            if checkpoint.project_id != project.id:
                raise ValidationError("Checkpoint does not belong to the provided project.")
            return None, checkpoint.id

        if model_id is None:
            raise ValidationError("An inference target must be provided.")
        model = self._get_model(model_id)
        if model.project_id != project.id:
            raise ValidationError("Model does not belong to the provided project.")
        return model.id, None

    def _require_owned_project(self, project_id: str, actor_user_id: str) -> ProjectProjection:
        project = self._projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != actor_user_id:
            raise AuthorizationError("You do not have access to this project.")
        return project

    def _get_checkpoint(self, checkpoint_id: str) -> CheckpointProjection:
        checkpoint = self._projection_builder.state.checkpoints.get(checkpoint_id)
        if checkpoint is None:
            raise ResourceNotFoundError("Checkpoint not found.")
        return checkpoint

    def _get_model(self, model_id: str) -> ModelProjection:
        model = self._projection_builder.state.models.get(model_id)
        if model is None:
            raise ResourceNotFoundError("Model not found.")
        return model

    def _build_response(
        self,
        *,
        backend_result: InferenceBackendResult,
        project_id: str,
        model_id: str | None,
        checkpoint_id: str | None,
    ) -> InferenceExecutionResponse:
        return InferenceExecutionResponse(
            request_id=str(uuid4()),
            backend=backend_result.backend,
            backend_model=backend_result.backend_model,
            project_id=project_id,
            model_id=model_id,
            checkpoint_id=checkpoint_id,
            output_text=backend_result.output_text,
            finish_reason=backend_result.finish_reason,
            usage=backend_result.usage.model_dump(),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
