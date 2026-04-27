from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings
from app.services.checkpoints import CheckpointService
from app.services.inference import InferenceService
from app.services.inference_backends import BaseInferenceBackend, build_inference_backend
from app.services.job_manager import JobManager
from app.services.projection_builder import ProjectionBuilder
from app.services.shrikdb_client import BaseShrikDBClient, build_shrikdb_client
from app.services.storage_service import StorageService
from app.services.websocket_manager import WebSocketManager


@dataclass
class ServiceContainer:
    settings: Settings
    shrikdb_client: BaseShrikDBClient
    projection_builder: ProjectionBuilder
    storage_service: StorageService
    websocket_manager: WebSocketManager
    job_manager: JobManager
    checkpoint_service: CheckpointService
    inference_backend: BaseInferenceBackend
    inference_service: InferenceService


def build_service_container(settings: Settings) -> ServiceContainer:
    settings.ensure_runtime_directories()
    projection_builder = ProjectionBuilder()
    shrikdb_client = build_shrikdb_client(settings)
    storage_service = StorageService()
    websocket_manager = WebSocketManager()
    job_manager = JobManager(
        shrikdb_client=shrikdb_client,
        projection_builder=projection_builder,
        websocket_manager=websocket_manager,
    )
    checkpoint_service = CheckpointService(
        checkpoint_dir=settings.checkpoint_dir,
        shrikdb_client=shrikdb_client,
        projection_builder=projection_builder,
        storage_service=storage_service,
    )
    inference_backend = build_inference_backend(settings)
    inference_service = InferenceService(
        projection_builder=projection_builder,
        inference_backend=inference_backend,
    )
    return ServiceContainer(
        settings=settings,
        shrikdb_client=shrikdb_client,
        projection_builder=projection_builder,
        storage_service=storage_service,
        websocket_manager=websocket_manager,
        job_manager=job_manager,
        checkpoint_service=checkpoint_service,
        inference_backend=inference_backend,
        inference_service=inference_service,
    )
