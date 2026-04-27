from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings
from app.core.exceptions import (
    ConfigurationError,
    InferenceBackendDisabledError,
    InferenceBackendResponseError,
    InferenceBackendUnavailableError,
)


class InferenceBackendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str
    max_tokens: int
    temperature: float
    top_p: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class InferenceUsage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class InferenceBackendResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backend: str
    backend_model: str | None = None
    output_text: str
    finish_reason: str | None = None
    usage: InferenceUsage = Field(default_factory=InferenceUsage)


class BaseInferenceBackend(ABC):
    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    async def generate(self, request: InferenceBackendRequest) -> InferenceBackendResult:
        raise NotImplementedError

    @abstractmethod
    def describe(self) -> dict[str, Any]:
        raise NotImplementedError


class DisabledInferenceBackend(BaseInferenceBackend):
    def __init__(self) -> None:
        super().__init__(name="disabled")

    async def generate(self, request: InferenceBackendRequest) -> InferenceBackendResult:
        raise InferenceBackendDisabledError(
            "Inference backend is disabled. Set INFERENCE_BACKEND=vllm and configure the vLLM settings to enable inference."
        )

    def describe(self) -> dict[str, Any]:
        return {
            "backend": self.name,
            "enabled": False,
            "configured": True,
            "streaming_supported": False,
            "backend_model": None,
        }


class VLLMInferenceBackend(BaseInferenceBackend):
    def __init__(
        self,
        *,
        base_url: str | None,
        model_name: str | None,
        timeout_seconds: float,
        api_key: str | None = None,
        client_factory: Callable[[], httpx.AsyncClient] | None = None,
    ) -> None:
        super().__init__(name="vllm")
        self._base_url = base_url.rstrip("/") if base_url else None
        self._model_name = model_name
        self._timeout_seconds = timeout_seconds
        self._api_key = api_key
        self._client_factory = client_factory

    async def generate(self, request: InferenceBackendRequest) -> InferenceBackendResult:
        self._require_configuration()
        payload = {
            "model": self._model_name,
            "prompt": request.prompt,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "top_p": request.top_p,
            "stream": False,
        }
        if request.metadata:
            payload["metadata"] = request.metadata

        try:
            async with self._build_client() as client:
                response = await client.post(
                    "/v1/completions",
                    json=payload,
                    headers=self._build_request_headers(),
                )
        except httpx.TimeoutException as exc:
            raise InferenceBackendUnavailableError("vLLM backend request timed out.") from exc
        except httpx.RequestError as exc:
            raise InferenceBackendUnavailableError("vLLM backend request failed.") from exc

        if response.status_code >= 400:
            raise InferenceBackendUnavailableError(
                f"vLLM backend returned status code {response.status_code}."
            )

        try:
            body = response.json()
        except ValueError as exc:
            raise InferenceBackendResponseError("vLLM backend returned invalid JSON.") from exc

        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise InferenceBackendResponseError("vLLM backend response did not include any choices.")

        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            raise InferenceBackendResponseError("vLLM backend choice payload was invalid.")

        output_text = first_choice.get("text")
        if not isinstance(output_text, str):
            raise InferenceBackendResponseError("vLLM backend response did not include text output.")
        finish_reason = first_choice.get("finish_reason")
        if finish_reason is not None and not isinstance(finish_reason, str):
            raise InferenceBackendResponseError("vLLM backend finish_reason must be a string when present.")

        backend_model = body.get("model", self._model_name)
        if backend_model is not None and not isinstance(backend_model, str):
            raise InferenceBackendResponseError("vLLM backend model field must be a string when present.")

        usage_payload = body.get("usage", {})
        if not isinstance(usage_payload, dict):
            usage_payload = {}

        return InferenceBackendResult(
            backend=self.name,
            backend_model=backend_model,
            output_text=output_text,
            finish_reason=finish_reason,
            usage=InferenceUsage(
                prompt_tokens=_as_optional_int(usage_payload.get("prompt_tokens")),
                completion_tokens=_as_optional_int(usage_payload.get("completion_tokens")),
                total_tokens=_as_optional_int(usage_payload.get("total_tokens")),
            ),
        )

    def describe(self) -> dict[str, Any]:
        return {
            "backend": self.name,
            "enabled": True,
            "configured": bool(self._base_url and self._model_name),
            "streaming_supported": False,
            "backend_model": self._model_name,
            "base_url": self._base_url,
            "timeout_seconds": self._timeout_seconds,
        }

    def _require_configuration(self) -> None:
        if not self._base_url:
            raise ConfigurationError("VLLM_BASE_URL must be configured when INFERENCE_BACKEND=vllm.")
        if not self._model_name:
            raise ConfigurationError("VLLM_MODEL_NAME must be configured when INFERENCE_BACKEND=vllm.")

    def _build_client(self) -> httpx.AsyncClient:
        if self._client_factory is not None:
            return self._client_factory()

        return httpx.AsyncClient(
            base_url=self._base_url or "",
            timeout=self._timeout_seconds,
        )

    def _build_request_headers(self) -> dict[str, str]:
        if not self._api_key:
            return {}
        return {"Authorization": f"Bearer {self._api_key}"}


def build_inference_backend(settings: Settings) -> BaseInferenceBackend:
    if settings.inference_backend == "disabled":
        return DisabledInferenceBackend()
    if settings.inference_backend == "vllm":
        return VLLMInferenceBackend(
            base_url=settings.vllm_base_url,
            model_name=settings.vllm_model_name,
            timeout_seconds=settings.vllm_timeout_seconds,
            api_key=settings.vllm_api_key,
        )
    raise ConfigurationError(f"Unsupported inference backend: {settings.inference_backend}")


def _as_optional_int(value: Any) -> int | None:
    if value is None:
        return None
    if type(value) is int:
        return value
    raise InferenceBackendResponseError("vLLM backend usage fields must be integers when present.")
