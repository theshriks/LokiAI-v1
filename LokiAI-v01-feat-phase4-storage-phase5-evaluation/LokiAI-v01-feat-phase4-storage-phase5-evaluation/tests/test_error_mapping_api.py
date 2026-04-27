from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.services.container import build_service_container
from app.services.shrikdb_client import EventRecord


pytestmark = pytest.mark.anyio


def _build_real_mode_client(tmp_path):
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
        shrikdb_url="https://shrikdb.example",
        shrikdb_client_id="client-id",
        shrikdb_client_key="client-key",
    )
    app = create_app(settings=settings, services=build_service_container(settings))
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    return app, httpx.AsyncClient(transport=transport, base_url="http://testserver")


async def test_real_mode_project_create_returns_controlled_503(tmp_path, auth_headers_user_1):
    app, client = _build_real_mode_client(tmp_path)

    async with client:
        response = await client.post(
            "/projects",
            headers=auth_headers_user_1,
            json={"name": "Alpha", "description": None},
        )

    assert response.status_code == 503
    assert "real mode is configured" in response.json()["detail"].lower()
    assert "not implemented" in response.json()["detail"].lower()


async def test_real_mode_training_create_returns_controlled_503(tmp_path, auth_headers_user_1):
    app, client = _build_real_mode_client(tmp_path)
    project_id = "project-1"
    app.state.services.projection_builder.apply_event(
        EventRecord(
            stream_id=f"project-{project_id}",
            event_type="project.created",
            payload={
                "id": project_id,
                "name": "Seeded Project",
                "description": None,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "created_by": "user-1",
            },
            metadata={"actor_user_id": "user-1"},
            timestamp=datetime.now(timezone.utc),
            sequence_number=0,
        )
    )

    async with client:
        response = await client.post(
            "/training/jobs",
            headers=auth_headers_user_1,
            json={"project_id": project_id},
        )

    assert response.status_code == 503
    assert "real mode is configured" in response.json()["detail"].lower()
