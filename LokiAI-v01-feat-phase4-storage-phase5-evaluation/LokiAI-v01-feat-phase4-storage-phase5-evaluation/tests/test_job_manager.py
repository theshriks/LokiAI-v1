from __future__ import annotations

import pytest

from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.services.job_manager import JobManager
from app.services.projects import ProjectService


pytestmark = pytest.mark.anyio


async def test_create_job_emits_started_event_and_updates_projection(app_instance):
    services = app_instance.state.services
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")

    job = await services.job_manager.create_job(project_id=project.id, created_by="user-1")
    events = services.shrikdb_client.read_all_events(event_types=["training.started"])

    assert job.project_id == project.id
    assert job.status == "running"
    assert len(events) == 1
    assert services.projection_builder.state.training_jobs[job.id].status == "running"


async def test_update_job_progress_emits_step_event_and_updates_projection(app_instance):
    services = app_instance.state.services
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    job = await services.job_manager.create_job(project_id=project.id, created_by="user-1")

    updated = await services.job_manager.update_job_progress(
        job_id=job.id,
        actor_user_id="user-1",
        step="tokenizing",
        details={"percent": 25},
    )

    assert updated.current_step == "tokenizing"
    assert updated.step_count == 1
    assert updated.details == {"percent": 25}
    assert services.shrikdb_client.read_all_events(event_types=["training.step"])[0].payload["step"] == "tokenizing"


async def test_complete_job_emits_completed_event_and_prevents_further_updates(app_instance):
    services = app_instance.state.services
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    job = await services.job_manager.create_job(project_id=project.id, created_by="user-1")

    completed = await services.job_manager.complete_job(job_id=job.id, actor_user_id="user-1")

    assert completed.status == "completed"
    assert services.shrikdb_client.read_all_events(event_types=["training.completed"])[0].payload["id"] == job.id
    with pytest.raises(ConflictError):
        await services.job_manager.update_job_progress(job_id=job.id, actor_user_id="user-1", step="late")


async def test_fail_job_emits_failed_event_and_updates_projection(app_instance):
    services = app_instance.state.services
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    job = await services.job_manager.create_job(project_id=project.id, created_by="user-1")

    failed = await services.job_manager.fail_job(
        job_id=job.id,
        actor_user_id="user-1",
        error_message="Out of memory",
    )

    assert failed.status == "failed"
    assert failed.error_message == "Out of memory"
    assert services.shrikdb_client.read_all_events(event_types=["training.failed"])[0].payload["error_message"] == "Out of memory"


async def test_get_job_status_and_list_jobs_work(app_instance):
    services = app_instance.state.services
    project = ProjectService(services).create_project(name="Alpha", description=None, created_by="user-1")
    first_job = await services.job_manager.create_job(project_id=project.id, created_by="user-1")
    second_job = await services.job_manager.create_job(project_id=project.id, created_by="user-1")

    fetched = services.job_manager.get_job_status(job_id=first_job.id, actor_user_id="user-1")
    jobs = services.job_manager.list_jobs(actor_user_id="user-1", project_id=project.id)

    assert fetched.id == first_job.id
    assert [job.id for job in jobs] == [first_job.id, second_job.id]


async def test_missing_job_handling_is_explicit(app_instance):
    with pytest.raises(ResourceNotFoundError):
        app_instance.state.services.job_manager.get_job_status(job_id="missing-job", actor_user_id="user-1")
