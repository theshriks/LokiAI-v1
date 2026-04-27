from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Callable, Iterable

from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings
from app.core.exceptions import UnsupportedRealShrikDBOperationError


class EventRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    stream_id: str
    event_type: str
    payload: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime
    sequence_number: int


class BaseShrikDBClient(ABC):
    def __init__(self, mode: str) -> None:
        self.mode = mode

    @abstractmethod
    def append_event(
        self,
        stream_id: str,
        event_type: str,
        payload: dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> EventRecord:
        raise NotImplementedError

    @abstractmethod
    def read_stream(self, stream_id: str, from_sequence: int = 0) -> list[EventRecord]:
        raise NotImplementedError

    @abstractmethod
    def read_all_events(self, event_types: Iterable[str] | None = None) -> list[EventRecord]:
        raise NotImplementedError


class MockShrikDBClient(BaseShrikDBClient):
    def __init__(self, timestamp_factory: Callable[[], datetime] | None = None) -> None:
        super().__init__(mode="mock")
        self._timestamp_factory = timestamp_factory or (lambda: datetime.now(timezone.utc))
        self._events_by_stream: dict[str, list[EventRecord]] = {}
        self._all_events: list[EventRecord] = []

    def append_event(
        self,
        stream_id: str,
        event_type: str,
        payload: dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> EventRecord:
        stream_events = self._events_by_stream.setdefault(stream_id, [])
        event = EventRecord(
            stream_id=stream_id,
            event_type=event_type,
            payload=payload,
            metadata=metadata or {},
            timestamp=self._timestamp_factory(),
            sequence_number=len(stream_events),
        )
        stream_events.append(event)
        self._all_events.append(event)
        return event

    def read_stream(self, stream_id: str, from_sequence: int = 0) -> list[EventRecord]:
        return [
            event
            for event in self._events_by_stream.get(stream_id, [])
            if event.sequence_number >= from_sequence
        ]

    def read_all_events(self, event_types: Iterable[str] | None = None) -> list[EventRecord]:
        if event_types is None:
            return list(self._all_events)
        allowed_event_types = set(event_types)
        return [event for event in self._all_events if event.event_type in allowed_event_types]


class UnsupportedRealShrikDBClient(BaseShrikDBClient):
    def __init__(self, url: str, client_id: str, client_key: str) -> None:
        super().__init__(mode="real")
        self.url = url
        self.client_id = client_id
        self.client_key = client_key

    def _raise(self) -> None:
        raise UnsupportedRealShrikDBOperationError(
            "ShrikDB real mode is configured, but the real adapter is not implemented yet. "
            "Day 1 through Day 3 only support the in-memory mock event store for actual operations."
        )

    def append_event(
        self,
        stream_id: str,
        event_type: str,
        payload: dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> EventRecord:
        self._raise()

    def read_stream(self, stream_id: str, from_sequence: int = 0) -> list[EventRecord]:
        self._raise()

    def read_all_events(self, event_types: Iterable[str] | None = None) -> list[EventRecord]:
        self._raise()


def build_shrikdb_client(
    settings: Settings,
    timestamp_factory: Callable[[], datetime] | None = None,
) -> BaseShrikDBClient:
    if settings.shrikdb_mode == "real":
        return UnsupportedRealShrikDBClient(
            url=settings.shrikdb_url or "",
            client_id=settings.shrikdb_client_id or "",
            client_key=settings.shrikdb_client_key or "",
        )
    return MockShrikDBClient(timestamp_factory=timestamp_factory)
