from __future__ import annotations

import io

import httpx
import pytest
from fastapi import UploadFile

from app.config import Settings
from app.main import create_app
from app.services.container import build_service_container
from app.services.inference import InferenceService
from app.services.inference_backends import VLLMInferenceBackend
from app.services.projects import ProjectService


pytestmark = pytest.mark.anyio


async def _create_project(client: httpx.AsyncClient, headers: dict[str, str], name: str = "Alpha") -> str:
    response = await client.post("/projects", headers=headers, json={"name": name, "description": None})
    assert response.status_code == 201
    return response.json()["id"]


async def _upload_checkpoint(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    project_id: str,
    filename: str = "model.ckpt",
) -> str:
    response = await client.post(
        "/checkpoints/upload",
        headers=headers,
        data={"project_id": project_id},
        files={"file": (filename, b"checkpoint-data", "application/octet-stream")},
    )
    assert response.status_code == 201
    return response.json()["id"]


async def test_inference_generate_returns_503_when_backend_disabled(client, auth_headers_user_1) -> None:
    project_id = await _create_project(client, auth_headers_user_1)
    checkpoint_id = await _upload_checkpoint(client, auth_headers_user_1, project_id)

    response = await client.post(
        "/inference/generate",
        headers=auth_headers_user_1,
        json={
            "project_id": project_id,
            "checkpoint_id": checkpoint_id,
            "prompt": "hello",
            "max_tokens": 32,
            "temperature": 0.2,
            "top_p": 0.9,
        },
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()


async def test_inference_generate_success_with_vllm_adapter_contract(tmp_path, auth_headers_user_1) -> None:
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["json"] = await request.aread()
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "adapter output", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 4, "completion_tokens": 3, "total_tokens": 7},
            },
        )

    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
        inference_backend="vllm",
        vllm_base_url="http://vllm.test",
        vllm_model_name="served-model",
    )
    services = build_service_container(settings)
    backend = VLLMInferenceBackend(
        base_url=settings.vllm_base_url,
        model_name=settings.vllm_model_name,
        timeout_seconds=settings.vllm_timeout_seconds,
        client_factory=lambda: httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            base_url="http://vllm.test",
        ),
    )
    services.inference_backend = backend
    services.inference_service = InferenceService(
        projection_builder=services.projection_builder,
        inference_backend=backend,
    )
    app = create_app(settings=settings, services=services)
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as local_client:
        project_id = await _create_project(local_client, auth_headers_user_1)
        checkpoint_id = await _upload_checkpoint(local_client, auth_headers_user_1, project_id)
        response = await local_client.post(
            "/inference/generate",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "checkpoint_id": checkpoint_id,
                "prompt": "hello",
                "max_tokens": 24,
                "temperature": 0.3,
                "top_p": 0.8,
                "metadata": {"request_source": "api-test"},
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["backend"] == "vllm"
    assert body["backend_model"] == "served-model"
    assert body["checkpoint_id"] == checkpoint_id
    assert body["output_text"] == "adapter output"
    assert body["usage"]["total_tokens"] == 7
    assert b'"prompt":"hello"' in captured["json"]
    assert b'"metadata":{"request_source":"api-test"}' in captured["json"]


async def test_inference_generate_requires_auth(client) -> None:
    response = await client.post(
        "/inference/generate",
        json={
            "project_id": "project-1",
            "checkpoint_id": "checkpoint-1",
            "prompt": "hello",
        },
    )

    assert response.status_code == 401


async def test_inference_generate_forbidden_for_other_user(client, auth_headers_user_1, auth_headers_user_2) -> None:
    project_id = await _create_project(client, auth_headers_user_1)
    checkpoint_id = await _upload_checkpoint(client, auth_headers_user_1, project_id)

    response = await client.post(
        "/inference/generate",
        headers=auth_headers_user_2,
        json={
            "project_id": project_id,
            "checkpoint_id": checkpoint_id,
            "prompt": "hello",
        },
    )

    assert response.status_code == 403


async def test_inference_generate_handles_invalid_inputs(client, auth_headers_user_1) -> None:
    project_id = await _create_project(client, auth_headers_user_1)

    response = await client.post(
        "/inference/generate",
        headers=auth_headers_user_1,
        json={
            "project_id": project_id,
            "prompt": "hello",
            "max_tokens": 0,
        },
    )

    assert response.status_code == 422


async def test_inference_generate_returns_404_for_missing_checkpoint(client, auth_headers_user_1) -> None:
    project_id = await _create_project(client, auth_headers_user_1)

    response = await client.post(
        "/inference/generate",
        headers=auth_headers_user_1,
        json={
            "project_id": project_id,
            "checkpoint_id": "missing-checkpoint",
            "prompt": "hello",
        },
    )

    assert response.status_code == 404


async def test_inference_health_reports_backend_state(client) -> None:
    response = await client.get("/inference/health")

    assert response.status_code == 200
    assert response.json() == {
        "backend": "disabled",
        "enabled": False,
        "configured": True,
        "streaming_supported": False,
        "backend_model": None,
        "base_url": None,
        "timeout_seconds": None,
    }
