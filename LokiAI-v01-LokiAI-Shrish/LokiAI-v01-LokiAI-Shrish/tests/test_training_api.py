from __future__ import annotations

import pytest


pytestmark = pytest.mark.anyio


async def create_project(client, headers) -> str:
    response = await client.post("/projects", headers=headers, json={"name": "Alpha", "description": None})
    assert response.status_code == 201
    return response.json()["id"]


async def test_create_list_and_get_training_jobs(client, auth_headers_user_1):
    project_id = await create_project(client, auth_headers_user_1)
    create_response = await client.post("/training/jobs", headers=auth_headers_user_1, json={"project_id": project_id})

    list_response = await client.get("/training/jobs", headers=auth_headers_user_1)
    get_response = await client.get(f"/training/jobs/{create_response.json()['id']}", headers=auth_headers_user_1)

    assert create_response.status_code == 201
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert get_response.status_code == 200
    assert get_response.json()["id"] == create_response.json()["id"]


async def test_training_jobs_require_auth(client):
    response = await client.get("/training/jobs")
    assert response.status_code == 401


async def test_training_job_access_is_forbidden_for_other_user(client, auth_headers_user_1, auth_headers_user_2):
    project_response = await client.post(
        "/projects",
        headers=auth_headers_user_1,
        json={"name": "Alpha", "description": None},
    )
    job_response = await client.post(
        "/training/jobs",
        headers=auth_headers_user_1,
        json={"project_id": project_response.json()["id"]},
    )

    forbidden_response = await client.get(f"/training/jobs/{job_response.json()['id']}", headers=auth_headers_user_2)

    assert forbidden_response.status_code == 403
