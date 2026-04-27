from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.config import Settings
from app.core.exceptions import UnsupportedRealShrikDBOperationError
from app.services.shrikdb_client import MockShrikDBClient, build_shrikdb_client


def test_mock_mode_detection_when_credentials_missing(tmp_path):
    settings = Settings(upload_dir=tmp_path / "uploads")
    client = build_shrikdb_client(settings)
    assert client.mode == "mock"


def test_real_mode_detection_when_credentials_present(tmp_path):
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        shrikdb_url="https://shrikdb.example",
        shrikdb_client_id="client-id",
        shrikdb_client_key="client-key",
    )
    client = build_shrikdb_client(settings)
    assert client.mode == "real"


def test_append_event_and_sequence_numbers_increment():
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    times = iter([base, base + timedelta(seconds=1), base + timedelta(seconds=2)])
    client = MockShrikDBClient(timestamp_factory=lambda: next(times))

    event_one = client.append_event("stream-1", "project.created", {"id": "p1"})
    event_two = client.append_event("stream-1", "project.deleted", {"id": "p1"})
    event_three = client.append_event("stream-2", "project.created", {"id": "p2"})

    assert event_one.sequence_number == 0
    assert event_two.sequence_number == 1
    assert event_three.sequence_number == 0
    assert event_two.timestamp == base + timedelta(seconds=1)


def test_read_stream_filters_from_sequence():
    client = MockShrikDBClient()
    client.append_event("stream-1", "project.created", {"id": "p1"})
    client.append_event("stream-1", "project.deleted", {"id": "p1"})
    client.append_event("stream-2", "project.created", {"id": "p2"})

    stream_events = client.read_stream("stream-1", from_sequence=1)

    assert len(stream_events) == 1
    assert stream_events[0].event_type == "project.deleted"


def test_read_all_events_filters_by_event_type():
    client = MockShrikDBClient()
    client.append_event("stream-1", "project.created", {"id": "p1"})
    client.append_event("stream-1", "project.deleted", {"id": "p1"})
    client.append_event("stream-2", "dataset.uploaded", {"id": "d1"})

    filtered = client.read_all_events(event_types=["dataset.uploaded", "project.created"])

    assert [event.event_type for event in filtered] == ["project.created", "dataset.uploaded"]


def test_real_mode_operations_fail_explicitly(tmp_path):
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        shrikdb_url="https://shrikdb.example",
        shrikdb_client_id="client-id",
        shrikdb_client_key="client-key",
    )
    client = build_shrikdb_client(settings)

    with pytest.raises(UnsupportedRealShrikDBOperationError):
        client.append_event("stream-1", "project.created", {"id": "p1"})

    with pytest.raises(UnsupportedRealShrikDBOperationError):
        client.read_stream("stream-1")

    with pytest.raises(UnsupportedRealShrikDBOperationError):
        client.read_all_events()
