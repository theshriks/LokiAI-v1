from __future__ import annotations

import json

import httpx
import pytest

from app.config import Settings
from app.core.exceptions import (
    ConfigurationError,
    InferenceBackendResponseError,
    InferenceBackendUnavailableError,
)
from app.services.inference_backends import (
    InferenceBackendRequest,
    VLLMInferenceBackend,
    build_inference_backend,
)


pytestmark = pytest.mark.anyio


async def test_vllm_backend_builds_request_payload_and_parses_response() -> None:
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "hello world", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
            },
        )

    backend = VLLMInferenceBackend(
        base_url="http://vllm.test",
        model_name="served-model",
        timeout_seconds=12.0,
        api_key="secret-token",
        client_factory=lambda: httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            base_url="http://vllm.test",
        ),
    )

    result = await backend.generate(
        InferenceBackendRequest(
            prompt="hello",
            max_tokens=32,
            temperature=0.4,
            top_p=0.9,
            metadata={"request_source": "test"},
        )
    )

    assert captured["method"] == "POST"
    assert captured["url"] == "http://vllm.test/v1/completions"
    assert captured["authorization"] == "Bearer secret-token"
    assert captured["body"] == {
        "model": "served-model",
        "prompt": "hello",
        "max_tokens": 32,
        "temperature": 0.4,
        "top_p": 0.9,
        "stream": False,
        "metadata": {"request_source": "test"},
    }
    assert result.output_text == "hello world"
    assert result.finish_reason == "stop"
    assert result.usage.total_tokens == 7


async def test_vllm_backend_maps_http_error_to_backend_unavailable() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "unavailable"})

    backend = VLLMInferenceBackend(
        base_url="http://vllm.test",
        model_name="served-model",
        timeout_seconds=5.0,
        client_factory=lambda: httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            base_url="http://vllm.test",
        ),
    )

    with pytest.raises(InferenceBackendUnavailableError, match="status code 503"):
        await backend.generate(
            InferenceBackendRequest(prompt="hello", max_tokens=8, temperature=0.0, top_p=1.0)
        )


async def test_vllm_backend_maps_timeout_to_backend_unavailable() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timed out")

    backend = VLLMInferenceBackend(
        base_url="http://vllm.test",
        model_name="served-model",
        timeout_seconds=1.0,
        client_factory=lambda: httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            base_url="http://vllm.test",
        ),
    )

    with pytest.raises(InferenceBackendUnavailableError, match="timed out"):
        await backend.generate(
            InferenceBackendRequest(prompt="hello", max_tokens=8, temperature=0.0, top_p=1.0)
        )


async def test_vllm_backend_requires_configuration() -> None:
    backend = VLLMInferenceBackend(
        base_url=None,
        model_name=None,
        timeout_seconds=5.0,
    )

    with pytest.raises(ConfigurationError, match="VLLM_BASE_URL"):
        await backend.generate(
            InferenceBackendRequest(prompt="hello", max_tokens=8, temperature=0.0, top_p=1.0)
        )


async def test_build_inference_backend_returns_disabled_backend_by_default(tmp_path) -> None:
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
    )

    backend = build_inference_backend(settings)

    assert backend.describe()["backend"] == "disabled"
    assert backend.describe()["enabled"] is False


async def test_vllm_backend_rejects_non_string_model_field() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": {"invalid": True},
                "choices": [{"text": "hello world", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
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

    with pytest.raises(InferenceBackendResponseError, match="model field must be a string"):
        await backend.generate(
            InferenceBackendRequest(prompt="hello", max_tokens=8, temperature=0.0, top_p=1.0)
        )


async def test_vllm_backend_rejects_non_integer_usage_values() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "hello world", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": True, "completion_tokens": 2, "total_tokens": 7},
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

    with pytest.raises(InferenceBackendResponseError, match="must be integers"):
        await backend.generate(
            InferenceBackendRequest(prompt="hello", max_tokens=8, temperature=0.0, top_p=1.0)
        )
