from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.core.exceptions import UnknownEventTypeError
from app.services.projection_builder import ProjectionBuilder
from app.services.shrikdb_client import EventRecord


def build_event(event_type: str, payload: dict, sequence_number: int = 0) -> EventRecord:
    return EventRecord(
        stream_id=f"stream-{payload.get('id', 'x')}",
        event_type=event_type,
        payload=payload,
        metadata={},
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        sequence_number=sequence_number,
    )


def test_project_created_applied_correctly():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "project.created",
            {
                "id": "project-1",
                "name": "Alpha",
                "description": "First project",
                "created_at": "2026-01-01T00:00:00+00:00",
                "created_by": "user-1",
            },
        )
    )

    state = builder.state
    assert state.projects["project-1"].name == "Alpha"


def test_project_deleted_applied_correctly():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "project.created",
            {
                "id": "project-1",
                "name": "Alpha",
                "description": None,
                "created_at": "2026-01-01T00:00:00+00:00",
                "created_by": "user-1",
            },
        )
    )
    builder.apply_event(build_event("project.deleted", {"id": "project-1"}, sequence_number=1))

    assert "project-1" not in builder.state.projects


def test_dataset_uploaded_and_deleted_applied_correctly():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "dataset.uploaded",
            {
                "id": "dataset-1",
                "name": "records.jsonl",
                "file_path": "/tmp/dataset-1.jsonl",
                "size_bytes": 12,
                "format": "jsonl",
                "project_id": "project-1",
                "uploaded_by": "user-1",
                "uploaded_at": "2026-01-01T00:00:00+00:00",
                "status": "available",
            },
        )
    )
    assert builder.state.datasets["dataset-1"].name == "records.jsonl"

    builder.apply_event(build_event("dataset.deleted", {"id": "dataset-1"}, sequence_number=1))
    assert "dataset-1" not in builder.state.datasets


def test_training_events_update_state_correctly():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "training.started",
            {
                "id": "job-1",
                "project_id": "project-1",
                "started_at": "2026-01-01T00:00:00+00:00",
                "started_by": "user-1",
            },
        )
    )
    builder.apply_event(build_event("training.step", {"id": "job-1", "step": "preparing"}, sequence_number=1))
    builder.apply_event(
        build_event(
            "training.completed",
            {"id": "job-1", "completed_at": "2026-01-01T00:05:00+00:00"},
            sequence_number=2,
        )
    )

    job = builder.state.training_jobs["job-1"]
    assert job.status == "completed"
    assert job.current_step == "preparing"
    assert job.step_count == 1


def test_training_failed_updates_state_correctly():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "training.started",
            {
                "id": "job-2",
                "project_id": "project-1",
                "started_at": "2026-01-01T00:00:00+00:00",
                "started_by": "user-1",
            },
        )
    )
    builder.apply_event(
        build_event(
            "training.failed",
            {
                "id": "job-2",
                "failed_at": "2026-01-01T00:03:00+00:00",
                "error_message": "GPU unavailable",
            },
            sequence_number=1,
        )
    )

    job = builder.state.training_jobs["job-2"]
    assert job.status == "failed"
    assert job.failed_at == "2026-01-01T00:03:00+00:00"
    assert job.error_message == "GPU unavailable"


def test_model_events_update_state_correctly():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "model.created",
            {
                "id": "model-1",
                "project_id": "project-1",
                "created_at": "2026-01-01T00:00:00+00:00",
                "created_by": "user-1",
                "status": "ready",
                "name": "baseline-v1",
            },
        )
    )
    assert builder.state.models["model-1"].name == "baseline-v1"

    builder.apply_event(build_event("model.deleted", {"id": "model-1"}, sequence_number=1))
    assert "model-1" not in builder.state.models


def test_rebuild_from_events_reconstructs_state_correctly():
    builder = ProjectionBuilder()
    events = [
        build_event(
            "project.created",
            {
                "id": "project-1",
                "name": "Alpha",
                "description": "First project",
                "created_at": "2026-01-01T00:00:00+00:00",
                "created_by": "user-1",
            },
        ),
        build_event(
            "dataset.uploaded",
            {
                "id": "dataset-1",
                "name": "records.jsonl",
                "file_path": "/tmp/dataset-1.jsonl",
                "size_bytes": 12,
                "format": "jsonl",
                "project_id": "project-1",
                "uploaded_by": "user-1",
                "uploaded_at": "2026-01-01T00:01:00+00:00",
                "status": "available",
            },
            sequence_number=1,
        ),
    ]

    rebuilt_state = builder.rebuild_from_events(events)

    assert rebuilt_state.projects["project-1"].created_by == "user-1"
    assert rebuilt_state.datasets["dataset-1"].project_id == "project-1"


def test_unknown_events_are_handled_intentionally():
    builder = ProjectionBuilder()

    with pytest.raises(UnknownEventTypeError):
        builder.apply_event(build_event("unknown.event", {"id": "x"}))
