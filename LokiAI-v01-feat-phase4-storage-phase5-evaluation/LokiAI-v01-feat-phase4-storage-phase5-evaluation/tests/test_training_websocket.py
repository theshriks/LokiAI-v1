from __future__ import annotations

import asyncio
import time
from threading import Thread

import httpx
import pytest
import uvicorn
import websockets


pytestmark = pytest.mark.anyio


@pytest.fixture
def live_server(app_instance, free_tcp_port):
    host = "127.0.0.1"
    port = free_tcp_port
    server = uvicorn.Server(
        uvicorn.Config(app_instance, host=host, port=port, log_level="warning")
    )
    thread = Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 5
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError("Uvicorn server thread exited before startup completed.")
        if time.time() > deadline:
            raise RuntimeError("Timed out waiting for Uvicorn test server startup.")
        time.sleep(0.05)

    yield {
        "http_base": f"http://{host}:{port}",
        "ws_base": f"ws://{host}:{port}",
        "server": server,
    }

    server.should_exit = True
    thread.join(timeout=5)


async def create_project(client: httpx.AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/projects", headers=headers, json={"name": "Alpha", "description": None})
    assert response.status_code == 201
    return response.json()["id"]


async def create_job(client: httpx.AsyncClient, headers: dict[str, str], project_id: str) -> str:
    response = await client.post("/training/jobs", headers=headers, json={"project_id": project_id})
    assert response.status_code == 201
    return response.json()["id"]


async def test_websocket_subscribe_receive_unsubscribe_and_malformed(live_server, app_instance, auth_headers_user_1):
    async with httpx.AsyncClient(base_url=live_server["http_base"]) as client:
        project_id = await create_project(client, auth_headers_user_1)
        job_one = await create_job(client, auth_headers_user_1, project_id)
        job_two = await create_job(client, auth_headers_user_1, project_id)

        async with websockets.connect(
            f"{live_server['ws_base']}/training/ws",
            additional_headers=auth_headers_user_1,
        ) as websocket:
            ready_message = await websocket.recv()
            assert 'connection.ready' in ready_message

            await websocket.send('{"action":"subscribe","job_id":"%s"}' % job_one)
            subscribed_message = await websocket.recv()
            assert 'subscription.confirmed' in subscribed_message
            assert job_one in subscribed_message

            progress_response = await client.post(
                f"/training/jobs/{job_one}/progress",
                headers=auth_headers_user_1,
                json={"step": "preparing", "details": {"percent": 10}},
            )
            assert progress_response.status_code == 200
            job_update = await websocket.recv()
            assert 'training.step' in job_update
            assert job_one in job_update
            assert 'preparing' in job_update

            other_response = await client.post(
                f"/training/jobs/{job_two}/progress",
                headers=auth_headers_user_1,
                json={"step": "other-job", "details": {}},
            )
            assert other_response.status_code == 200

            await websocket.send('{"action":"unsubscribe","job_id":"%s"}' % job_one)
            unsubscribed_message = await websocket.recv()
            assert 'subscription.removed' in unsubscribed_message
            assert job_one in unsubscribed_message

            post_unsubscribe_response = await client.post(
                f"/training/jobs/{job_one}/progress",
                headers=auth_headers_user_1,
                json={"step": "after-unsubscribe", "details": {}},
            )
            assert post_unsubscribe_response.status_code == 200

            await websocket.send("not-json")
            error_message = await websocket.recv()
            assert 'Malformed JSON message.' in error_message


async def test_websocket_disconnect_cleans_up_subscriptions(live_server, app_instance, auth_headers_user_1):
    async with httpx.AsyncClient(base_url=live_server["http_base"]) as client:
        project_id = await create_project(client, auth_headers_user_1)
        job_id = await create_job(client, auth_headers_user_1, project_id)

        async with websockets.connect(
            f"{live_server['ws_base']}/training/ws",
            additional_headers=auth_headers_user_1,
        ) as websocket:
            await websocket.recv()
            await websocket.send('{"action":"subscribe","job_id":"%s"}' % job_id)
            await websocket.recv()

        await asyncio.sleep(0.1)
        assert app_instance.state.services.websocket_manager._connection_jobs == {}
        assert app_instance.state.services.websocket_manager._job_subscribers == {}


async def test_websocket_trims_job_ids_and_cleans_up_empty_subscription_state(
    live_server,
    app_instance,
    auth_headers_user_1,
):
    async with httpx.AsyncClient(base_url=live_server["http_base"]) as client:
        project_id = await create_project(client, auth_headers_user_1)
        job_id = await create_job(client, auth_headers_user_1, project_id)

        async with websockets.connect(
            f"{live_server['ws_base']}/training/ws",
            additional_headers=auth_headers_user_1,
        ) as websocket:
            await websocket.recv()
            await websocket.send('{"action":"subscribe","job_id":"  %s  "}' % job_id)
            subscribed_message = await websocket.recv()
            assert 'subscription.confirmed' in subscribed_message
            assert job_id in subscribed_message
            assert len(app_instance.state.services.websocket_manager._connection_jobs) == 1
            assert list(app_instance.state.services.websocket_manager._connection_jobs.values()) == [{job_id}]

            await websocket.send('{"action":"unsubscribe","job_id":"  %s  "}' % job_id)
            unsubscribed_message = await websocket.recv()
            assert 'subscription.removed' in unsubscribed_message
            assert job_id in unsubscribed_message
            assert app_instance.state.services.websocket_manager._connection_jobs == {}
            assert app_instance.state.services.websocket_manager._job_subscribers == {}
