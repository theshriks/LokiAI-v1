from __future__ import annotations

import json

import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.services.container import build_service_container
from app.services.inference_backends import VLLMInferenceBackend

pytestmark = pytest.mark.anyio


async def create_project(client, headers, name: str = "Alpha") -> str:
    response = await client.post("/projects", headers=headers, json={"name": name, "description": None})
    assert response.status_code == 201
    return response.json()["id"]


async def upload_checkpoint(client, headers, project_id: str, filename: str = "model.ckpt") -> str:
    response = await client.post(
        "/checkpoints/upload",
        headers=headers,
        data={"project_id": project_id},
        files={"file": (filename, b"checkpoint-data", "application/octet-stream")},
    )
    assert response.status_code == 201
    return response.json()["id"]


async def upload_dataset(
    client,
    headers,
    project_id: str,
    filename: str = "records.jsonl",
    content: bytes = b'{"prompt":"hello"}\n',
    content_type: str = "application/json",
) -> str:
    response = await client.post(
        "/datasets/upload",
        headers=headers,
        data={"project_id": project_id},
        files={"file": (filename, content, content_type)},
    )
    assert response.status_code == 201
    return response.json()["id"]


def build_local_evaluation_client(
    tmp_path,
    *,
    inference_handler,
) -> httpx.AsyncClient:
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
        evaluation_backend="local",
    )
    services = build_service_container(settings)
    services.inference_backend = VLLMInferenceBackend(
        base_url="http://vllm.test",
        model_name="served-model",
        timeout_seconds=5.0,
        client_factory=lambda: httpx.AsyncClient(
            transport=httpx.MockTransport(inference_handler),
            base_url="http://vllm.test",
        ),
    )
    app = create_app(settings=settings, services=services)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")


async def test_create_list_and_get_evaluation(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    dataset_id = await upload_dataset(client, auth_headers_user_1, project_id)
    checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)

    create_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "checkpoint_id": checkpoint_id,
            "evaluation_type": "baseline-check",
            "metadata": {"suite": "smoke"},
        },
    )
    evaluation_id = create_response.json()["id"]

    list_response = await client.get("/evaluations", headers=auth_headers_user_1)
    get_response = await client.get(f"/evaluations/{evaluation_id}", headers=auth_headers_user_1)

    assert create_response.status_code == 201
    assert create_response.json()["status"] == "pending"
    assert create_response.json()["dataset_id"] == dataset_id
    assert create_response.json()["checkpoint_id"] == checkpoint_id
    assert create_response.json()["metadata"] == {"suite": "smoke"}
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert get_response.status_code == 200
    assert get_response.json()["id"] == evaluation_id


async def test_list_evaluations_can_filter_by_project(client, auth_headers_user_1):
    project_one = await create_project(client, auth_headers_user_1, name="One")
    project_two = await create_project(client, auth_headers_user_1, name="Two")
    checkpoint_one = await upload_checkpoint(client, auth_headers_user_1, project_one)
    checkpoint_two = await upload_checkpoint(client, auth_headers_user_1, project_two)

    response_one = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_one, "checkpoint_id": checkpoint_one, "evaluation_type": "one"},
    )
    response_two = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_two, "checkpoint_id": checkpoint_two, "evaluation_type": "two"},
    )

    filtered_response = await client.get(f"/evaluations?project_id={project_one}", headers=auth_headers_user_1)

    assert response_one.status_code == 201
    assert response_two.status_code == 201
    assert filtered_response.status_code == 200
    assert len(filtered_response.json()) == 1
    assert filtered_response.json()[0]["project_id"] == project_one


async def test_evaluation_access_is_forbidden_for_other_user(client, auth_headers_user_1, auth_headers_user_2):
    project_id = await create_project(client, auth_headers_user_1)
    checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)
    create_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_id, "checkpoint_id": checkpoint_id, "evaluation_type": "baseline-check"},
    )

    forbidden_response = await client.get(f"/evaluations/{create_response.json()['id']}", headers=auth_headers_user_2)

    assert forbidden_response.status_code == 403


async def test_evaluation_create_rejects_invalid_references(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    other_project_id = await create_project(client, auth_headers_user_1, name="Other")
    dataset_id = await upload_dataset(client, auth_headers_user_1, other_project_id)

    missing_checkpoint_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_id, "checkpoint_id": "missing-checkpoint", "evaluation_type": "baseline-check"},
    )
    wrong_dataset_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "checkpoint_id": await upload_checkpoint(client, auth_headers_user_1, project_id),
            "evaluation_type": "baseline-check",
        },
    )
    missing_model_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_id, "model_id": "missing-model", "evaluation_type": "baseline-check"},
    )

    assert missing_checkpoint_response.status_code == 404
    assert wrong_dataset_response.status_code == 400
    assert missing_model_response.status_code == 404


async def test_evaluation_start_returns_503_and_marks_evaluation_failed(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)
    create_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_id, "checkpoint_id": checkpoint_id, "evaluation_type": "baseline-check"},
    )
    evaluation_id = create_response.json()["id"]

    start_response = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)
    get_response = await client.get(f"/evaluations/{evaluation_id}", headers=auth_headers_user_1)

    assert start_response.status_code == 503
    assert "disabled" in start_response.json()["detail"].lower()
    assert get_response.status_code == 200
    assert get_response.json()["status"] == "failed"
    assert "disabled" in get_response.json()["error_message"].lower()


async def test_evaluation_cannot_be_started_twice_after_failure(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)
    create_response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_id, "checkpoint_id": checkpoint_id, "evaluation_type": "baseline-check"},
    )
    evaluation_id = create_response.json()["id"]

    first_start = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)
    second_start = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)

    assert first_start.status_code == 503
    assert second_start.status_code == 409


async def test_evaluations_require_auth(client):
    list_response = await client.get("/evaluations")
    create_response = await client.post(
        "/evaluations",
        json={"project_id": "project-1", "checkpoint_id": "checkpoint-1", "evaluation_type": "baseline-check"},
    )

    assert list_response.status_code == 401
    assert create_response.status_code == 401


async def test_evaluation_rejects_whitespace_only_type(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)

    response = await client.post(
        "/evaluations",
        headers=auth_headers_user_1,
        json={"project_id": project_id, "checkpoint_id": checkpoint_id, "evaluation_type": "   "},
    )

    assert response.status_code == 422


async def test_local_evaluation_executes_against_dataset_and_persists_deterministic_metrics(
    tmp_path,
    auth_headers_user_1,
):
    async def handler(request: httpx.Request) -> httpx.Response:
        prompt = json.loads(request.content)["prompt"]
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": prompt.upper(), "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    async with build_local_evaluation_client(tmp_path, inference_handler=handler) as client:
        project_id = await create_project(client, auth_headers_user_1)
        dataset_id = await upload_dataset(
            client,
            auth_headers_user_1,
            project_id,
            content=(
                b'{"prompt":"alpha","expected_output":"ALPHA"}\n'
                b'{"prompt":"beta","expected_output":"BETA"}\n'
            ),
        )
        checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)

        create_response = await client.post(
            "/evaluations",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "dataset_id": dataset_id,
                "checkpoint_id": checkpoint_id,
                "evaluation_type": "exact-match",
            },
        )
        evaluation_id = create_response.json()["id"]

        start_response = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)
        get_response = await client.get(f"/evaluations/{evaluation_id}", headers=auth_headers_user_1)
        list_response = await client.get("/evaluations", headers=auth_headers_user_1)

    assert start_response.status_code == 200
    assert start_response.json()["status"] == "completed"
    assert start_response.json()["result_summary"] == "Executed 2 cases with exact match 2/2."
    assert start_response.json()["metrics"] == {
        "total_case_count": 2,
        "attempted_case_count": 2,
        "completed_case_count": 2,
        "total_reference_case_count": 2,
        "completed_reference_case_count": 2,
        "exact_match_count": 2,
        "exact_match_rate": 1.0,
    }
    assert get_response.status_code == 200
    assert get_response.json()["metrics"] == start_response.json()["metrics"]
    assert list_response.status_code == 200
    assert list_response.json()[0]["metrics"] == start_response.json()["metrics"]


async def test_local_evaluation_requires_dataset_and_marks_failure(
    tmp_path,
    auth_headers_user_1,
):
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "output", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    async with build_local_evaluation_client(tmp_path, inference_handler=handler) as client:
        project_id = await create_project(client, auth_headers_user_1)
        checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)
        create_response = await client.post(
            "/evaluations",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "checkpoint_id": checkpoint_id,
                "evaluation_type": "missing-dataset",
            },
        )
        evaluation_id = create_response.json()["id"]

        start_response = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)
        get_response = await client.get(f"/evaluations/{evaluation_id}", headers=auth_headers_user_1)

    assert start_response.status_code == 400
    assert "requires a dataset_id" in start_response.json()["detail"]
    assert get_response.status_code == 200
    assert get_response.json()["status"] == "failed"
    assert get_response.json()["started_at"] is None
    assert get_response.json()["metrics"] == {}


async def test_local_evaluation_rejects_malformed_dataset_rows_and_persists_failure(
    tmp_path,
    auth_headers_user_1,
):
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "output", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    async with build_local_evaluation_client(tmp_path, inference_handler=handler) as client:
        project_id = await create_project(client, auth_headers_user_1)
        dataset_id = await upload_dataset(
            client,
            auth_headers_user_1,
            project_id,
            content=b'{"prompt":"ok"}\n{"prompt": 123}\n',
        )
        checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)
        create_response = await client.post(
            "/evaluations",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "dataset_id": dataset_id,
                "checkpoint_id": checkpoint_id,
                "evaluation_type": "malformed-jsonl",
            },
        )
        evaluation_id = create_response.json()["id"]

        start_response = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)
        get_response = await client.get(f"/evaluations/{evaluation_id}", headers=auth_headers_user_1)

    assert start_response.status_code == 400
    assert "record 2" in start_response.json()["detail"]
    assert get_response.status_code == 200
    assert get_response.json()["status"] == "failed"
    assert "record 2" in get_response.json()["error_message"]
    assert get_response.json()["metrics"] == {
        "total_case_count": 0,
        "attempted_case_count": 0,
        "completed_case_count": 0,
        "total_reference_case_count": 0,
        "completed_reference_case_count": 0,
        "exact_match_count": 0,
        "exact_match_rate": None,
    }


async def test_local_evaluation_rejects_empty_or_unsupported_dataset_content(
    tmp_path,
    auth_headers_user_1,
):
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [{"text": "output", "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    async with build_local_evaluation_client(tmp_path, inference_handler=handler) as client:
        project_id = await create_project(client, auth_headers_user_1)
        empty_dataset_id = await upload_dataset(
            client,
            auth_headers_user_1,
            project_id,
            filename="empty.jsonl",
            content=b"\n\n",
        )
        unsupported_dataset_id = await upload_dataset(
            client,
            auth_headers_user_1,
            project_id,
            filename="plain.txt",
            content=b"just text",
            content_type="text/plain",
        )
        checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)

        empty_eval = await client.post(
            "/evaluations",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "dataset_id": empty_dataset_id,
                "checkpoint_id": checkpoint_id,
                "evaluation_type": "empty",
            },
        )
        unsupported_eval = await client.post(
            "/evaluations",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "dataset_id": unsupported_dataset_id,
                "checkpoint_id": checkpoint_id,
                "evaluation_type": "unsupported",
            },
        )

        empty_start = await client.post(f"/evaluations/{empty_eval.json()['id']}/start", headers=auth_headers_user_1)
        unsupported_start = await client.post(
            f"/evaluations/{unsupported_eval.json()['id']}/start",
            headers=auth_headers_user_1,
        )

    assert empty_start.status_code == 400
    assert "did not contain any executable cases" in empty_start.json()["detail"]
    assert unsupported_start.status_code == 400
    assert "only supports jsonl, json, and csv" in unsupported_start.json()["detail"]


async def test_local_evaluation_maps_backend_unavailable_and_persists_partial_metrics(
    tmp_path,
    auth_headers_user_1,
):
    call_count = {"value": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        call_count["value"] += 1
        if call_count["value"] == 1:
            prompt = json.loads(request.content)["prompt"]
            return httpx.Response(
                200,
                json={
                    "model": "served-model",
                    "choices": [{"text": prompt.upper(), "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                },
            )
        return httpx.Response(503, json={"detail": "backend unavailable"})

    async with build_local_evaluation_client(tmp_path, inference_handler=handler) as client:
        project_id = await create_project(client, auth_headers_user_1)
        dataset_id = await upload_dataset(
            client,
            auth_headers_user_1,
            project_id,
            content=(
                b'{"prompt":"alpha","expected_output":"ALPHA"}\n'
                b'{"prompt":"beta","expected_output":"BETA"}\n'
            ),
        )
        checkpoint_id = await upload_checkpoint(client, auth_headers_user_1, project_id)
        create_response = await client.post(
            "/evaluations",
            headers=auth_headers_user_1,
            json={
                "project_id": project_id,
                "dataset_id": dataset_id,
                "checkpoint_id": checkpoint_id,
                "evaluation_type": "partial-failure",
            },
        )
        evaluation_id = create_response.json()["id"]

        start_response = await client.post(f"/evaluations/{evaluation_id}/start", headers=auth_headers_user_1)
        get_response = await client.get(f"/evaluations/{evaluation_id}", headers=auth_headers_user_1)

    assert start_response.status_code == 502
    assert "status code 503" in start_response.json()["detail"]
    assert get_response.status_code == 200
    assert get_response.json()["status"] == "failed"
    assert get_response.json()["started_at"] is not None
    assert get_response.json()["metrics"] == {
        "total_case_count": 2,
        "attempted_case_count": 2,
        "completed_case_count": 1,
        "total_reference_case_count": 2,
        "completed_reference_case_count": 1,
        "exact_match_count": 1,
        "exact_match_rate": 1.0,
    }
    assert get_response.json()["result_summary"] == (
        "Execution failed after 1/2 completed cases: vLLM backend returned status code 503."
    )
