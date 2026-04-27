from __future__ import annotations

from pathlib import Path

import pytest


pytestmark = pytest.mark.anyio


async def test_create_project_success(client, auth_headers_user_1):
    response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": "Project Alpha"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Alpha"
    assert body["created_by"] == "user-1"
    assert body["dataset_count"] == 0
    assert body["training_job_count"] == 0


async def test_list_projects_only_returns_current_users_projects(client, auth_headers_user_1, auth_headers_user_2):
    await client.post("/projects", headers=auth_headers_user_1, json={"name": "User One Project", "description": None})
    await client.post("/projects", headers=auth_headers_user_2, json={"name": "User Two Project", "description": None})

    response = await client.get("/projects", headers=auth_headers_user_1)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["created_by"] == "user-1"


async def test_get_project_success(client, auth_headers_user_1):
    create_response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": "Project Alpha"},
    )
    project_id = create_response.json()["id"]

    response = await client.get(f"/projects/{project_id}", headers=auth_headers_user_1)

    assert response.status_code == 200
    assert response.json()["id"] == project_id


async def test_get_project_forbidden_for_other_user(client, auth_headers_user_1, auth_headers_user_2):
    create_response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": "Project Alpha"},
    )
    project_id = create_response.json()["id"]

    response = await client.get(f"/projects/{project_id}", headers=auth_headers_user_2)

    assert response.status_code == 403


async def test_delete_project_success(client, auth_headers_user_1):
    create_response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": "Project Alpha"},
    )
    project_id = create_response.json()["id"]

    delete_response = await client.delete(f"/projects/{project_id}", headers=auth_headers_user_1)
    get_response = await client.get(f"/projects/{project_id}", headers=auth_headers_user_1)

    assert delete_response.status_code == 204
    assert get_response.status_code == 404


async def test_delete_project_removes_associated_files_and_state(client, auth_headers_user_1):
    project_response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": "Project Alpha"},
    )
    project_id = project_response.json()["id"]

    dataset_response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.jsonl", b'{"prompt":"hello"}\n', "application/json")},
    )
    checkpoint_response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )

    dataset = dataset_response.json()
    checkpoint = checkpoint_response.json()

    assert Path(dataset["file_path"]).exists()
    assert Path(checkpoint["file_path"]).exists()

    delete_response = await client.delete(f"/projects/{project_id}", headers=auth_headers_user_1)

    assert delete_response.status_code == 204
    assert not Path(dataset["file_path"]).exists()
    assert not Path(checkpoint["file_path"]).exists()
    assert (await client.get(f"/projects/{project_id}", headers=auth_headers_user_1)).status_code == 404
    assert (await client.get(f"/datasets/{dataset['id']}", headers=auth_headers_user_1)).status_code == 404
    assert (await client.get(f"/checkpoints/{checkpoint['id']}", headers=auth_headers_user_1)).status_code == 404


async def test_delete_project_succeeds_when_associated_files_are_already_missing(client, auth_headers_user_1):
    project_response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": "Project Alpha"},
    )
    project_id = project_response.json()["id"]

    dataset_response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.csv", b"a,b\n1,2\n", "text/csv")},
    )
    checkpoint_response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )

    dataset = dataset_response.json()
    checkpoint = checkpoint_response.json()
    Path(dataset["file_path"]).unlink()
    Path(checkpoint["file_path"]).unlink()

    delete_response = await client.delete(f"/projects/{project_id}", headers=auth_headers_user_1)

    assert delete_response.status_code == 204
    assert (await client.get(f"/projects/{project_id}", headers=auth_headers_user_1)).status_code == 404
    assert (await client.get(f"/datasets/{dataset['id']}", headers=auth_headers_user_1)).status_code == 404
    assert (await client.get(f"/checkpoints/{checkpoint['id']}", headers=auth_headers_user_1)).status_code == 404


async def test_delete_missing_project_returns_404(client, auth_headers_user_1):
    response = await client.delete("/projects/missing-project", headers=auth_headers_user_1)
    assert response.status_code == 404


async def test_missing_auth_returns_401_for_projects(client):
    response = await client.get("/projects")
    assert response.status_code == 401


async def test_project_name_must_not_be_whitespace_only(client, auth_headers_user_1):
    response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "   ", "description": "Project Alpha"},
    )

    assert response.status_code == 422


async def test_project_creation_persists_event(app_instance, client, auth_headers_user_1):
    response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Evented", "description": "Stored"},
    )

    events = app_instance.state.services.shrikdb_client.read_all_events(event_types=["project.created"])

    assert response.status_code == 201
    assert len(events) == 1
    assert events[0].payload["id"] == response.json()["id"]
