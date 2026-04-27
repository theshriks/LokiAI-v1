from __future__ import annotations

from datetime import datetime, timezone

from app.services.projection_builder import ProjectionBuilder
from app.services.shrikdb_client import EventRecord


def test_evaluation_events_update_projection_state() -> None:
    builder = ProjectionBuilder()
    created_at = datetime(2026, 4, 4, tzinfo=timezone.utc)
    failed_at = datetime(2026, 4, 4, 0, 1, tzinfo=timezone.utc)

    builder.apply_event(
        EventRecord(
            stream_id="evaluation-e1",
            event_type="evaluation.created",
            payload={
                "id": "e1",
                "project_id": "project-1",
                "evaluation_type": "baseline-check",
                "status": "pending",
                "created_at": created_at.isoformat(),
                "created_by": "user-1",
                "dataset_id": None,
                "model_id": None,
                "checkpoint_id": "checkpoint-1",
                "metadata": {"suite": "smoke"},
                "started_at": None,
                "completed_at": None,
                "failed_at": None,
                "error_message": None,
                "result_summary": None,
                "metrics": {},
            },
            metadata={},
            timestamp=created_at,
            sequence_number=0,
        )
    )
    builder.apply_event(
        EventRecord(
            stream_id="evaluation-e1",
            event_type="evaluation.failed",
            payload={
                "id": "e1",
                "failed_at": failed_at.isoformat(),
                "error_message": "Evaluation execution backend is disabled.",
            },
            metadata={},
            timestamp=failed_at,
            sequence_number=1,
        )
    )

    evaluation = builder.state.evaluations["e1"]

    assert evaluation.status == "failed"
    assert evaluation.failed_at == failed_at.isoformat()
    assert evaluation.error_message == "Evaluation execution backend is disabled."


def test_settings_updated_event_updates_projection_state() -> None:
    builder = ProjectionBuilder()
    updated_at = datetime(2026, 4, 4, tzinfo=timezone.utc)

    builder.apply_event(
        EventRecord(
            stream_id="settings-user-1",
            event_type="settings.updated",
            payload={
                "user_id": "user-1",
                "default_inference_max_tokens": 512,
                "default_inference_temperature": 0.2,
                "default_inference_top_p": 0.95,
                "default_evaluation_type": "baseline-check",
                "updated_at": updated_at.isoformat(),
            },
            metadata={},
            timestamp=updated_at,
            sequence_number=0,
        )
    )

    settings = builder.state.user_settings["user-1"]

    assert settings.default_inference_max_tokens == 512
    assert settings.default_inference_temperature == 0.2
    assert settings.default_inference_top_p == 0.95
    assert settings.default_evaluation_type == "baseline-check"
    assert settings.updated_at == updated_at.isoformat()
