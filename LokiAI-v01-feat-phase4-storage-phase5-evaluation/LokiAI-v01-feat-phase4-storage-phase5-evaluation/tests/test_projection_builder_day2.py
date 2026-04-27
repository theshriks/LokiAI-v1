from __future__ import annotations

from datetime import datetime, timezone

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


def test_checkpoint_uploaded_and_deleted_update_projection():
    builder = ProjectionBuilder()
    builder.apply_event(
        build_event(
            "checkpoint.uploaded",
            {
                "id": "checkpoint-1",
                "name": "model.ckpt",
                "project_id": "project-1",
                "model_id": None,
                "training_job_id": "job-1",
                "file_path": "/tmp/model.ckpt",
                "size_bytes": 128,
                "step": 42,
                "loss": 0.12,
                "created_at": "2026-01-01T00:00:00+00:00",
                "created_by": "user-1",
            },
        )
    )
    assert builder.state.checkpoints["checkpoint-1"].training_job_id == "job-1"

    builder.apply_event(build_event("checkpoint.deleted", {"id": "checkpoint-1"}, sequence_number=1))
    assert "checkpoint-1" not in builder.state.checkpoints
