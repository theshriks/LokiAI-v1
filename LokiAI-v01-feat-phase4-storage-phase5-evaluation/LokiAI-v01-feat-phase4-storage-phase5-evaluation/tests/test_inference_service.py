from __future__ import annotations

import io

import httpx
import pytest
from fastapi import UploadFile

from app.config import Settings
from app.core.exceptions import (
    AuthorizationError,
    InferenceBackendDisabledError,
    ValidationError,
)
from app.services.checkpoints import CheckpointService
from app.services.container import build_service_container
from app.services.inference import InferenceService
from app.services.inference_backends import DisabledInferenceBackend, VLLMInferenceBackend
from app.services.projects import ProjectService


pytestmark = pytest.mark.anyio


async def test_inference_service_rejects_disabled_backend(tmp_path) -> None:
    services = build_service_container(
        Settings(upload_dir=tmp_path / "uploads", checkpoint_dir=tmp_path / "checkpoints")
    )
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    checkpoint = await CheckpointService(
        checkpoint_dir=services.settings.checkpoint_dir,
        shrikdb_client=services.shrikdb_client,
        projection_builder=services.projection_builder,
        storage_service=services.storage_service,
    ).upload_checkpoint(
        project_id=project.id,
        created_by="user-1",
        upload=UploadFile(filename="model.ckpt", file=io.BytesIO(b"checkpoint-bytes")),
    )
    inference_service = InferenceService(
        projection_builder=services.projection_builder,
        inference_backend=DisabledInferenceBackend(),
    )

    with pytest.raises(InferenceBackendDisabledError):
        await inference_service.generate(
            actor_user_id="user-1",
            project_id=project.id,
            checkpoint_id=checkpoint.id,
            model_id=None,
            prompt="hello",
            max_tokens=16,
            temperature=0.7,
            top_p=1.0,
            stream=False,
        )


async def test_inference_service_enforces_project_ownership(tmp_path) -> None:
    services = build_service_container(
        Settings(upload_dir=tmp_path / "uploads", checkpoint_dir=tmp_path / "checkpoints")
    )
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    checkpoint = await services.checkpoint_service.upload_checkpoint(
        project_id=project.id,
        created_by="user-1",
        upload=UploadFile(filename="model.ckpt", file=io.BytesIO(b"checkpoint-bytes")),
    )
    inference_service = InferenceService(
        projection_builder=services.projection_builder,
        inference_backend=DisabledInferenceBackend(),
    )

    with pytest.raises(AuthorizationError):
        await inference_service.generate(
            actor_user_id="user-2",
            project_id=project.id,
            checkpoint_id=checkpoint.id,
            model_id=None,
            prompt="hello",
            max_tokens=16,
            temperature=0.7,
            top_p=1.0,
            stream=False,
        )


async def test_inference_service_validates_target_selection(tmp_path) -> None:
    services = build_service_container(
        Settings(upload_dir=tmp_path / "uploads", checkpoint_dir=tmp_path / "checkpoints")
    )
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    inference_service = InferenceService(
        projection_builder=services.projection_builder,
        inference_backend=DisabledInferenceBackend(),
    )

    with pytest.raises(ValidationError, match="Exactly one"):
        await inference_service.generate(
            actor_user_id="user-1",
            project_id=project.id,
            checkpoint_id=None,
            model_id=None,
            prompt="hello",
            max_tokens=16,
            temperature=0.7,
            top_p=1.0,
            stream=False,
        )


async def test_inference_service_calls_vllm_backend_successfully(tmp_path) -> None:
    services = build_service_container(
        Settings(upload_dir=tmp_path / "uploads", checkpoint_dir=tmp_path / "checkpoints")
    )
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    checkpoint = await services.checkpoint_service.upload_checkpoint(
        project_id=project.id,
        created_by="user-1",
        upload=UploadFile(filename="model.ckpt", file=io.BytesIO(b"checkpoint-bytes")),
    )

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "inference output", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
            },
        )

    backend = VLLMInferenceBackend(
        base_url="http://vllm.test",
        model_name="served-model",
        timeout_seconds=5.0,
        client_factory=lambda: httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            base_url="http://vllm.test",
        ),
    )
    inference_service = InferenceService(
        projection_builder=services.projection_builder,
        inference_backend=backend,
    )

    response = await inference_service.generate(
        actor_user_id="user-1",
        project_id=project.id,
        checkpoint_id=checkpoint.id,
        model_id=None,
        prompt="hello",
        max_tokens=32,
        temperature=0.2,
        top_p=0.95,
        stream=False,
        metadata={"request_source": "test"},
    )

    assert response.backend == "vllm"
    assert response.backend_model == "served-model"
    assert response.project_id == project.id
    assert response.checkpoint_id == checkpoint.id
    assert response.output_text == "inference output"
    assert response.usage["total_tokens"] == 5
