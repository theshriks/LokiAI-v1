from __future__ import annotations

from pathlib import Path

import pytest


pytestmark = pytest.mark.anyio


async def create_project(client, headers, name: str = "Alpha") -> str:
    response = await client.post("/projects", headers=headers, json={"name": name, "description": None})
    assert response.status_code == 201
    return response.json()["id"]


async def test_upload_valid_dataset(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)

    response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.jsonl", b'{"prompt":"hello"}\n', "application/json")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["project_id"] == project_id
    assert body["format"] == "jsonl"
    assert Path(body["file_path"]).exists()


async def test_reject_invalid_extension(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)

    response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.exe", b"binary", "application/octet-stream")},
    )

    assert response.status_code == 400


async def test_list_datasets_and_filter_by_project(client, auth_headers_user_1):
    project_one = await create_project(client, auth_headers_user_1, name="One")
    project_two = await create_project(client, auth_headers_user_1, name="Two")

    await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_one},
        files={"file": ("one.json", b"{}", "application/json")},
    )
    await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_two},
        files={"file": ("two.csv", b"a,b\n1,2\n", "text/csv")},
    )

    all_response = await client.get("/datasets", headers=auth_headers_user_1)
    filtered_response = await client.get(f"/datasets?project_id={project_one}", headers=auth_headers_user_1)

    assert all_response.status_code == 200
    assert len(all_response.json()) == 2
    assert filtered_response.status_code == 200
    assert len(filtered_response.json()) == 1
    assert filtered_response.json()[0]["project_id"] == project_one


async def test_get_dataset_success(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    create_response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.txt", b"hello", "text/plain")},
    )
    dataset_id = create_response.json()["id"]

    response = await client.get(f"/datasets/{dataset_id}", headers=auth_headers_user_1)

    assert response.status_code == 200
    assert response.json()["id"] == dataset_id


async def test_get_dataset_forbidden_for_wrong_user(client, auth_headers_user_1, auth_headers_user_2):
    project_id = await create_project(client, auth_headers_user_1)
    create_response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.txt", b"hello", "text/plain")},
    )
    dataset_id = create_response.json()["id"]

    response = await client.get(f"/datasets/{dataset_id}", headers=auth_headers_user_2)

    assert response.status_code == 403


async def test_delete_dataset_success_and_removes_file_from_disk(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    create_response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.csv", b"a,b\n1,2\n", "text/csv")},
    )
    dataset = create_response.json()

    delete_response = await client.delete(f"/datasets/{dataset['id']}", headers=auth_headers_user_1)

    assert delete_response.status_code == 204
    assert not Path(dataset["file_path"]).exists()
    assert (await client.get(f"/datasets/{dataset['id']}", headers=auth_headers_user_1)).status_code == 404


async def test_dataset_events_are_persisted(app_instance, client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    create_response = await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("records.csv", b"a,b\n1,2\n", "text/csv")},
    )
    dataset_id = create_response.json()["id"]

    delete_response = await client.delete(f"/datasets/{dataset_id}", headers=auth_headers_user_1)
    events = app_instance.state.services.shrikdb_client.read_all_events(
        event_types=["dataset.uploaded", "dataset.deleted"]
    )

    assert delete_response.status_code == 204
    assert [event.event_type for event in events] == ["dataset.uploaded", "dataset.deleted"]


async def test_list_datasets_only_returns_current_users_datasets(client, auth_headers_user_1, auth_headers_user_2):
    project_one = await create_project(client, auth_headers_user_1, name="One")
    project_two = await create_project(client, auth_headers_user_2, name="Two")

    await client.post(
        "/datasets/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_one},
        files={"file": ("one.json", b"{}", "application/json")},
    )
    await client.post(
        "/datasets/upload",
        headers=auth_headers_user_2,
        data={"project_id": project_two},
        files={"file": ("two.txt", b"hello", "text/plain")},
    )

    response = await client.get("/datasets", headers=auth_headers_user_1)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["uploaded_by"] == "user-1"


async def test_missing_auth_returns_401_for_datasets(client):
    response = await client.get("/datasets")
    assert response.status_code == 401
