from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self) -> None:
        self._lock = RLock()
        self._job_subscribers: dict[str, set[WebSocket]] = defaultdict(set)
        self._connection_jobs: dict[WebSocket, set[str]] = defaultdict(set)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        with self._lock:
            self._connection_jobs.setdefault(websocket, set())

    async def disconnect(self, websocket: WebSocket) -> None:
        with self._lock:
            subscribed_jobs = self._connection_jobs.pop(websocket, set())
            for job_id in subscribed_jobs:
                subscribers = self._job_subscribers.get(job_id)
                if subscribers is None:
                    continue
                subscribers.discard(websocket)
                if not subscribers:
                    self._job_subscribers.pop(job_id, None)

    async def subscribe(self, websocket: WebSocket, job_id: str) -> None:
        with self._lock:
            self._job_subscribers[job_id].add(websocket)
            self._connection_jobs[websocket].add(job_id)

    async def unsubscribe(self, websocket: WebSocket, job_id: str) -> None:
        with self._lock:
            subscribers = self._job_subscribers.get(job_id)
            if subscribers is not None:
                subscribers.discard(websocket)
                if not subscribers:
                    self._job_subscribers.pop(job_id, None)
            connection_jobs = self._connection_jobs.get(websocket)
            if connection_jobs is not None:
                connection_jobs.discard(job_id)
                if not connection_jobs:
                    self._connection_jobs.pop(websocket, None)

    async def broadcast_job_update(self, job_id: str, message_type: str, data: dict[str, Any]) -> None:
        message = {
            "type": message_type,
            "job_id": job_id,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            subscribers = list(self._job_subscribers.get(job_id, set()))

        stale_connections: list[WebSocket] = []
        for websocket in subscribers:
            try:
                await websocket.send_json(message)
            except Exception:
                stale_connections.append(websocket)

        for websocket in stale_connections:
            await self.disconnect(websocket)
