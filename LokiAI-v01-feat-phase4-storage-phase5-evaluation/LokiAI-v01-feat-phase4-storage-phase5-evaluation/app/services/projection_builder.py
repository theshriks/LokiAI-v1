from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict, Field

from app.core.exceptions import UnknownEventTypeError
from app.services.shrikdb_client import EventRecord


class ProjectProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    description: str | None = None
    created_at: str
    created_by: str


class DatasetProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    file_path: str
    size_bytes: int
    format: str
    project_id: str
    uploaded_by: str
    uploaded_at: str
    status: str


class TrainingJobProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    project_id: str
    status: str
    started_at: str
    started_by: str
    completed_at: str | None = None
    failed_at: str | None = None
    current_step: str | None = None
    error_message: str | None = None
    step_count: int = 0
    details: dict[str, Any] = Field(default_factory=dict)


class ModelProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    project_id: str
    created_at: str
    created_by: str
    status: str
    name: str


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


class EvaluationProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    project_id: str
    evaluation_type: str
    status: str
    created_at: str
    created_by: str
    dataset_id: str | None = None
    model_id: str | None = None
    checkpoint_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    started_at: str | None = None
    completed_at: str | None = None
    failed_at: str | None = None
    error_message: str | None = None
    result_summary: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)


class UserSettingsProjection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    default_inference_max_tokens: int = 256
    default_inference_temperature: float = 0.7
    default_inference_top_p: float = 1.0
    default_evaluation_type: str | None = None
    updated_at: str | None = None


class ProjectionState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    projects: dict[str, ProjectProjection] = Field(default_factory=dict)
    datasets: dict[str, DatasetProjection] = Field(default_factory=dict)
    training_jobs: dict[str, TrainingJobProjection] = Field(default_factory=dict)
    models: dict[str, ModelProjection] = Field(default_factory=dict)
    checkpoints: dict[str, CheckpointProjection] = Field(default_factory=dict)
    evaluations: dict[str, EvaluationProjection] = Field(default_factory=dict)
    user_settings: dict[str, UserSettingsProjection] = Field(default_factory=dict)


class ProjectionBuilder:
    def __init__(self) -> None:
        self._state = ProjectionState()
        self._handlers: dict[str, Callable[[EventRecord], None]] = {
            "project.created": self._handle_project_created,
            "project.deleted": self._handle_project_deleted,
            "dataset.uploaded": self._handle_dataset_uploaded,
            "dataset.deleted": self._handle_dataset_deleted,
            "training.started": self._handle_training_started,
            "training.step": self._handle_training_step,
            "training.completed": self._handle_training_completed,
            "training.failed": self._handle_training_failed,
            "model.created": self._handle_model_created,
            "model.deleted": self._handle_model_deleted,
            "checkpoint.uploaded": self._handle_checkpoint_uploaded,
            "checkpoint.deleted": self._handle_checkpoint_deleted,
            "evaluation.created": self._handle_evaluation_created,
            "evaluation.started": self._handle_evaluation_started,
            "evaluation.completed": self._handle_evaluation_completed,
            "evaluation.failed": self._handle_evaluation_failed,
            "settings.updated": self._handle_settings_updated,
        }

    @property
    def state(self) -> ProjectionState:
        return ProjectionState.model_validate(self._state.model_dump())

    def apply_event(self, event: EventRecord) -> None:
        handler = self._handlers.get(event.event_type)
        if handler is None:
            raise UnknownEventTypeError(f"Unsupported event type: {event.event_type}")
        handler(event)

    def rebuild_from_events(self, events: list[EventRecord]) -> ProjectionState:
        self._state = ProjectionState()
        for event in events:
            self.apply_event(event)
        return self.state

    def _handle_project_created(self, event: EventRecord) -> None:
        project = ProjectProjection.model_validate(event.payload)
        self._state.projects[project.id] = project

    def _handle_project_deleted(self, event: EventRecord) -> None:
        project_id = event.payload["id"]
        self._state.projects.pop(project_id, None)
        self._state.datasets = {
            dataset_id: dataset
            for dataset_id, dataset in self._state.datasets.items()
            if dataset.project_id != project_id
        }
        self._state.training_jobs = {
            job_id: job
            for job_id, job in self._state.training_jobs.items()
            if job.project_id != project_id
        }
        self._state.models = {
            model_id: model
            for model_id, model in self._state.models.items()
            if model.project_id != project_id
        }
        self._state.checkpoints = {
            checkpoint_id: checkpoint
            for checkpoint_id, checkpoint in self._state.checkpoints.items()
            if checkpoint.project_id != project_id
        }
        self._state.evaluations = {
            evaluation_id: evaluation
            for evaluation_id, evaluation in self._state.evaluations.items()
            if evaluation.project_id != project_id
        }

    def _handle_dataset_uploaded(self, event: EventRecord) -> None:
        dataset = DatasetProjection.model_validate(event.payload)
        self._state.datasets[dataset.id] = dataset

    def _handle_dataset_deleted(self, event: EventRecord) -> None:
        dataset_id = event.payload["id"]
        self._state.datasets.pop(dataset_id, None)

    def _handle_training_started(self, event: EventRecord) -> None:
        training_job = TrainingJobProjection.model_validate(
            {
                **event.payload,
                "status": "running",
                "completed_at": None,
                "failed_at": None,
                "current_step": None,
                "error_message": None,
                "step_count": 0,
                "details": {},
            }
        )
        self._state.training_jobs[training_job.id] = training_job

    def _handle_training_step(self, event: EventRecord) -> None:
        job_id = event.payload["id"]
        existing_job = self._state.training_jobs.get(job_id)
        if existing_job is None:
            raise UnknownEventTypeError(f"Training job does not exist for step event: {job_id}")
        updated = existing_job.model_copy(
            update={
                "current_step": event.payload["step"],
                "step_count": existing_job.step_count + 1,
                "details": event.payload.get("details", {}),
            }
        )
        self._state.training_jobs[job_id] = updated

    def _handle_training_completed(self, event: EventRecord) -> None:
        job_id = event.payload["id"]
        existing_job = self._state.training_jobs.get(job_id)
        if existing_job is None:
            raise UnknownEventTypeError(f"Training job does not exist for completion event: {job_id}")
        self._state.training_jobs[job_id] = existing_job.model_copy(
            update={
                "status": "completed",
                "completed_at": event.payload["completed_at"],
            }
        )

    def _handle_training_failed(self, event: EventRecord) -> None:
        job_id = event.payload["id"]
        existing_job = self._state.training_jobs.get(job_id)
        if existing_job is None:
            raise UnknownEventTypeError(f"Training job does not exist for failure event: {job_id}")
        self._state.training_jobs[job_id] = existing_job.model_copy(
            update={
                "status": "failed",
                "failed_at": event.payload["failed_at"],
                "error_message": event.payload["error_message"],
            }
        )

    def _handle_model_created(self, event: EventRecord) -> None:
        model = ModelProjection.model_validate(event.payload)
        self._state.models[model.id] = model

    def _handle_model_deleted(self, event: EventRecord) -> None:
        model_id = event.payload["id"]
        self._state.models.pop(model_id, None)

    def _handle_checkpoint_uploaded(self, event: EventRecord) -> None:
        checkpoint = CheckpointProjection.model_validate(event.payload)
        self._state.checkpoints[checkpoint.id] = checkpoint

    def _handle_checkpoint_deleted(self, event: EventRecord) -> None:
        checkpoint_id = event.payload["id"]
        self._state.checkpoints.pop(checkpoint_id, None)

    def _handle_evaluation_created(self, event: EventRecord) -> None:
        evaluation = EvaluationProjection.model_validate(event.payload)
        self._state.evaluations[evaluation.id] = evaluation

    def _handle_evaluation_started(self, event: EventRecord) -> None:
        evaluation_id = event.payload["id"]
        existing_evaluation = self._state.evaluations.get(evaluation_id)
        if existing_evaluation is None:
            raise UnknownEventTypeError(f"Evaluation does not exist for start event: {evaluation_id}")
        self._state.evaluations[evaluation_id] = existing_evaluation.model_copy(
            update={
                "status": "running",
                "started_at": event.payload["started_at"],
                "completed_at": None,
                "failed_at": None,
                "error_message": None,
                "result_summary": None,
                "metrics": {},
            }
        )

    def _handle_evaluation_completed(self, event: EventRecord) -> None:
        evaluation_id = event.payload["id"]
        existing_evaluation = self._state.evaluations.get(evaluation_id)
        if existing_evaluation is None:
            raise UnknownEventTypeError(f"Evaluation does not exist for completion event: {evaluation_id}")
        self._state.evaluations[evaluation_id] = existing_evaluation.model_copy(
            update={
                "status": "completed",
                "completed_at": event.payload["completed_at"],
                "result_summary": event.payload.get("result_summary"),
                "metrics": event.payload.get("metrics", {}),
                "error_message": None,
            }
        )

    def _handle_evaluation_failed(self, event: EventRecord) -> None:
        evaluation_id = event.payload["id"]
        existing_evaluation = self._state.evaluations.get(evaluation_id)
        if existing_evaluation is None:
            raise UnknownEventTypeError(f"Evaluation does not exist for failure event: {evaluation_id}")
        self._state.evaluations[evaluation_id] = existing_evaluation.model_copy(
            update={
                "status": "failed",
                "completed_at": None,
                "failed_at": event.payload["failed_at"],
                "error_message": event.payload["error_message"],
                "result_summary": event.payload.get("result_summary"),
                "metrics": event.payload.get("metrics", existing_evaluation.metrics),
            }
        )

    def _handle_settings_updated(self, event: EventRecord) -> None:
        user_settings = UserSettingsProjection.model_validate(event.payload)
        self._state.user_settings[user_settings.user_id] = user_settings

    def snapshot(self) -> dict[str, Any]:
        return deepcopy(self._state.model_dump())
