from __future__ import annotations

import pytest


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


async def upload_dataset(client, headers, project_id: str, filename: str = "records.jsonl") -> str:
    response = await client.post(
        "/datasets/upload",
        headers=headers,
        data={"project_id": project_id},
        files={"file": (filename, b'{"prompt":"hello"}\n', "application/json")},
    )
    assert response.status_code == 201
    return response.json()["id"]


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
