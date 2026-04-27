from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.services.container import build_service_container


@pytest.fixture
def auth_headers_user_1() -> dict[str, str]:
    return {"Authorization": "Bearer dev-token-user-1"}


@pytest.fixture
def auth_headers_user_2() -> dict[str, str]:
    return {"Authorization": "Bearer dev-token-user-2"}


@pytest.fixture
def app_instance(tmp_path: Path):
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        checkpoint_dir=tmp_path / "checkpoints",
    )
    services = build_service_container(settings)
    return create_app(settings=settings, services=services)


@pytest.fixture
async def client(app_instance):
    transport = httpx.ASGITransport(app=app_instance)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
