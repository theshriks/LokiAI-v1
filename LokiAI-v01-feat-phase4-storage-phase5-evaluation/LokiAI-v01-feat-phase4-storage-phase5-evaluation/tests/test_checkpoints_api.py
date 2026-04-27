from __future__ import annotations

from pathlib import Path

import pytest


pytestmark = pytest.mark.anyio


async def create_project(client, headers, name: str = "Alpha") -> str:
    response = await client.post("/projects", headers=headers, json={"name": name, "description": None})
    assert response.status_code == 201
    return response.json()["id"]


async def create_job(client, headers, project_id: str) -> str:
    response = await client.post("/training/jobs", headers=headers, json={"project_id": project_id})
    assert response.status_code == 201
    return response.json()["id"]


async def test_upload_list_get_download_and_delete_checkpoint(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    job_id = await create_job(client, auth_headers_user_1, project_id)

    upload_response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id, "training_job_id": job_id, "step": "10", "loss": "0.42"},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )
    checkpoint = upload_response.json()

    list_response = await client.get("/checkpoints", headers=auth_headers_user_1)
    get_response = await client.get(f"/checkpoints/{checkpoint['id']}", headers=auth_headers_user_1)
    download_response = await client.get(f"/checkpoints/{checkpoint['id']}/download", headers=auth_headers_user_1)

    assert upload_response.status_code == 201
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert get_response.status_code == 200
    assert download_response.status_code == 200
    assert download_response.content == b"checkpoint-data"
    assert Path(checkpoint["file_path"]).exists()

    delete_response = await client.delete(f"/checkpoints/{checkpoint['id']}", headers=auth_headers_user_1)
    assert delete_response.status_code == 204
    assert not Path(checkpoint["file_path"]).exists()
    assert (await client.get(f"/checkpoints/{checkpoint['id']}", headers=auth_headers_user_1)).status_code == 404


async def test_checkpoint_download_uses_file_backed_response_without_read_bytes(
    client,
    auth_headers_user_1,
    monkeypatch,
):
    project_id = await create_project(client, auth_headers_user_1)

    upload_response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )
    checkpoint = upload_response.json()

    def fail_read_bytes(self):
        raise AssertionError("Path.read_bytes should not be used for checkpoint downloads.")

    monkeypatch.setattr(Path, "read_bytes", fail_read_bytes)

    download_response = await client.get(f"/checkpoints/{checkpoint['id']}/download", headers=auth_headers_user_1)

    assert download_response.status_code == 200
    assert download_response.content == b"checkpoint-data"
    assert download_response.headers["content-disposition"] == 'attachment; filename="model.ckpt"'


async def test_checkpoint_invalid_input_is_handled(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)

    response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id, "training_job_id": "missing-job"},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )

    assert response.status_code == 404


async def test_checkpoint_access_is_forbidden_for_other_user(client, auth_headers_user_1, auth_headers_user_2):
    project_id = await create_project(client, auth_headers_user_1)
    upload_response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )

    forbidden_response = await client.get(f"/checkpoints/{upload_response.json()['id']}", headers=auth_headers_user_2)

    assert forbidden_response.status_code == 403


async def test_checkpoint_download_forbidden_and_missing_file_are_handled(
    client,
    auth_headers_user_1,
    auth_headers_user_2,
):
    project_id = await create_project(client, auth_headers_user_1)
    upload_response = await client.post(
        "/checkpoints/upload",
        headers=auth_headers_user_1,
        data={"project_id": project_id},
        files={"file": ("model.ckpt", b"checkpoint-data", "application/octet-stream")},
    )
    checkpoint = upload_response.json()

    forbidden_response = await client.get(f"/checkpoints/{checkpoint['id']}/download", headers=auth_headers_user_2)
    Path(checkpoint["file_path"]).unlink()
    missing_response = await client.get(f"/checkpoints/{checkpoint['id']}/download", headers=auth_headers_user_1)

    assert forbidden_response.status_code == 403
    assert missing_response.status_code == 404


async def test_checkpoint_auth_required_and_missing_checkpoint_returns_404(client, auth_headers_user_1):
    auth_response = await client.get("/checkpoints")
    missing_response = await client.get("/checkpoints/missing", headers=auth_headers_user_1)

    assert auth_response.status_code == 401
    assert missing_response.status_code == 404
