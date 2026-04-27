from __future__ import annotations

import pytest


pytestmark = pytest.mark.anyio


async def test_get_settings_returns_defaults(client, auth_headers_user_1):
    response = await client.get("/settings", headers=auth_headers_user_1)

    assert response.status_code == 200
    assert response.json() == {
        "user_id": "user-1",
        "default_inference_max_tokens": 256,
        "default_inference_temperature": 0.7,
        "default_inference_top_p": 1.0,
        "default_evaluation_type": None,
        "updated_at": None,
    }


async def test_update_settings_persists_within_app_lifetime(client, auth_headers_user_1):
    update_response = await client.put(
        "/settings",
        headers=auth_headers_user_1,
        json={
            "default_inference_max_tokens": 512,
            "default_inference_temperature": 0.2,
            "default_inference_top_p": 0.95,
            "default_evaluation_type": "baseline-check",
        },
    )
    get_response = await client.get("/settings", headers=auth_headers_user_1)

    assert update_response.status_code == 200
    assert update_response.json()["default_inference_max_tokens"] == 512
    assert update_response.json()["default_inference_temperature"] == 0.2
    assert update_response.json()["default_inference_top_p"] == 0.95
    assert update_response.json()["default_evaluation_type"] == "baseline-check"
    assert update_response.json()["updated_at"] is not None
    assert get_response.status_code == 200
    assert get_response.json() == update_response.json()


async def test_update_settings_can_reset_numeric_values_to_defaults(client, auth_headers_user_1):
    first_update = await client.put(
        "/settings",
        headers=auth_headers_user_1,
        json={"default_inference_max_tokens": 512, "default_inference_temperature": 0.2},
    )
    second_update = await client.put(
        "/settings",
        headers=auth_headers_user_1,
        json={"default_inference_max_tokens": None, "default_inference_temperature": None},
    )

    assert first_update.status_code == 200
    assert second_update.status_code == 200
    assert second_update.json()["default_inference_max_tokens"] == 256
    assert second_update.json()["default_inference_temperature"] == 0.7


async def test_settings_are_scoped_per_user(client, auth_headers_user_1, auth_headers_user_2):
    update_response = await client.put(
        "/settings",
        headers=auth_headers_user_1,
        json={"default_inference_max_tokens": 384},
    )
    other_user_response = await client.get("/settings", headers=auth_headers_user_2)

    assert update_response.status_code == 200
    assert other_user_response.status_code == 200
    assert other_user_response.json()["user_id"] == "user-2"
    assert other_user_response.json()["default_inference_max_tokens"] == 256


async def test_settings_reject_invalid_updates_and_require_auth(client, auth_headers_user_1):
    empty_update = await client.put("/settings", headers=auth_headers_user_1, json={})
    invalid_update = await client.put(
        "/settings",
        headers=auth_headers_user_1,
        json={"default_inference_top_p": 0.0},
    )
    blank_string_update = await client.put(
        "/settings",
        headers=auth_headers_user_1,
        json={"default_evaluation_type": "   "},
    )
    auth_response = await client.get("/settings")

    assert empty_update.status_code == 422
    assert invalid_update.status_code == 422
    assert blank_string_update.status_code == 422
    assert auth_response.status_code == 401
