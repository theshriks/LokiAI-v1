# Review Fixes Report

Reviewed repository: `/home/theshriks/lokiai_nemo_bridge_backend`

## Summary

This patch fixes all four reviewed issues:

1. ShrikDB real mode no longer leaks raw `500 Internal Server Error` responses for unsupported write operations.
2. Project deletion now removes associated dataset and checkpoint files from local disk before removing projection state.
3. The vLLM raw HTTP adapter no longer nests metadata under an SDK-only `extra_body` wrapper.
4. Checkpoint downloads now use a file-backed response instead of preloading the full artifact into memory.

## Finding 1: ShrikDB real mode returned raw 500s

### Fix

Code changes:
- Added a global FastAPI exception handler for `UnsupportedRealShrikDBOperationError` in `app/main.py`.
- The handler now returns `503 Service Unavailable` with the explicit unsupported-real-mode detail.
- Updated the unsupported ShrikDB error message in `app/services/shrikdb_client.py` so it accurately describes the Day 1 through Day 3 state.

### Tests

Added:
- `tests/test_error_mapping_api.py::test_real_mode_project_create_returns_controlled_503`
- `tests/test_error_mapping_api.py::test_real_mode_training_create_returns_controlled_503`

These verify that configured real mode returns a controlled API error instead of a raw internal server error.

## Finding 2: Project deletion leaked dataset and checkpoint files

### Fix

Code changes:
- `app/services/projects.py` now performs explicit cascade file cleanup for all datasets and checkpoints associated with the project before appending `project.deleted`.
- Cleanup deduplicates file paths and deletes them in a stable order.
- Missing files are treated as already absent.
- `app/services/storage_service.py` now raises `StorageOperationError` for real local delete failures instead of leaving that path as an implicit low-level error.
- Added a global FastAPI handler for `StorageOperationError` in `app/main.py` so storage failures surface as controlled API errors.

Behavioral policy:
- If a project-owned file is already missing, deletion proceeds.
- If a real delete operation fails with an OS-level error, the API fails instead of silently ignoring the problem.
- Because files are deleted before the `project.deleted` event is appended, a rare storage failure can leave the project state present while some files are already gone; that is intentional because it avoids dropping projection state while cleanup is incomplete, and the delete can be retried deterministically.

### Tests

Added:
- `tests/test_projects_api.py::test_delete_project_removes_associated_files_and_state`
- `tests/test_projects_api.py::test_delete_project_succeeds_when_associated_files_are_already_missing`

These verify:
- dataset files are removed
- checkpoint files are removed
- project, dataset, and checkpoint state become inaccessible
- deletion remains successful when a physical file is already missing

## Finding 3: vLLM raw HTTP payload shape was wrong

### Fix

Code changes:
- `app/services/inference_backends.py` now merges metadata directly into the top-level JSON body as `metadata` when present.
- It no longer sends metadata inside `extra_body`, which is an SDK-style wrapper and not the intended raw HTTP payload shape.

Scope:
- This fixes the raw HTTP request contract only.
- It does not claim that all possible top-level extra fields are supported by every vLLM deployment.
- Auth header, timeout behavior, and response parsing were preserved.

### Tests

Updated:
- `tests/test_inference_backends.py::test_vllm_backend_builds_request_payload_and_parses_response`
- `tests/test_inference_api.py::test_inference_generate_success_with_vllm_adapter_contract`

These verify:
- metadata is sent as a top-level JSON field
- authorization headers are preserved
- the adapter still parses success responses correctly
- previous timeout and HTTP error mapping tests still pass unchanged

## Finding 4: Checkpoint download buffered the full file into memory

### Fix

Code changes:
- `app/routers/checkpoints.py` now returns `FileResponse` for downloads instead of reading the full file with `read_bytes()`.
- Ownership checks and missing-file checks in the service layer were preserved.
- Attachment filename behavior was preserved via the response `filename`.

### Tests

Added:
- `tests/test_checkpoints_api.py::test_checkpoint_download_uses_file_backed_response_without_read_bytes`
- `tests/test_checkpoints_api.py::test_checkpoint_download_forbidden_and_missing_file_are_handled`

These verify:
- download content remains correct
- the route no longer relies on `Path.read_bytes()`
- forbidden access still returns `403`
- missing on-disk files still return `404`

## Files Changed

- `README.md`
- `app/core/exceptions.py`
- `app/main.py`
- `app/routers/checkpoints.py`
- `app/services/inference_backends.py`
- `app/services/projects.py`
- `app/services/shrikdb_client.py`
- `app/services/storage_service.py`
- `tests/test_checkpoints_api.py`
- `tests/test_inference_api.py`
- `tests/test_inference_backends.py`
- `tests/test_projects_api.py`
- `tests/test_error_mapping_api.py`

## Exact Test Commands Run

```bash
.venv/bin/python -m pytest tests/test_error_mapping_api.py tests/test_projects_api.py tests/test_checkpoints_api.py tests/test_inference_backends.py tests/test_inference_api.py
.venv/bin/python -m pytest -vv
```

## Actual Test Output

### Targeted Regression Run

```text
..............................                                           [100%]
30 passed in 1.81s
```

### Full Suite

```text
============================= test session starts ==============================
platform linux -- Python 3.13.11, pytest-9.0.2, pluggy-1.6.0 -- /home/theshriks/lokiai_nemo_bridge_backend/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/theshriks/lokiai_nemo_bridge_backend
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.13.0
collecting ... collected 70 items

tests/test_checkpoints_api.py::test_upload_list_get_download_and_delete_checkpoint[asyncio] PASSED [  1%]
tests/test_checkpoints_api.py::test_checkpoint_download_uses_file_backed_response_without_read_bytes[asyncio] PASSED [  2%]
tests/test_checkpoints_api.py::test_checkpoint_invalid_input_is_handled[asyncio] PASSED [  4%]
tests/test_checkpoints_api.py::test_checkpoint_access_is_forbidden_for_other_user[asyncio] PASSED [  5%]
tests/test_checkpoints_api.py::test_checkpoint_download_forbidden_and_missing_file_are_handled[asyncio] PASSED [  7%]
tests/test_checkpoints_api.py::test_checkpoint_auth_required_and_missing_checkpoint_returns_404[asyncio] PASSED [  8%]
tests/test_datasets_api.py::test_upload_valid_dataset[asyncio] PASSED    [ 10%]
tests/test_datasets_api.py::test_reject_invalid_extension[asyncio] PASSED [ 11%]
tests/test_datasets_api.py::test_list_datasets_and_filter_by_project[asyncio] PASSED [ 12%]
tests/test_datasets_api.py::test_get_dataset_success[asyncio] PASSED     [ 14%]
tests/test_datasets_api.py::test_get_dataset_forbidden_for_wrong_user[asyncio] PASSED [ 15%]
tests/test_datasets_api.py::test_delete_dataset_success_and_removes_file_from_disk[asyncio] PASSED [ 17%]
tests/test_datasets_api.py::test_dataset_events_are_persisted[asyncio] PASSED [ 18%]
tests/test_datasets_api.py::test_list_datasets_only_returns_current_users_datasets[asyncio] PASSED [ 20%]
tests/test_datasets_api.py::test_missing_auth_returns_401_for_datasets[asyncio] PASSED [ 21%]
tests/test_error_mapping_api.py::test_real_mode_project_create_returns_controlled_503[asyncio] PASSED [ 22%]
tests/test_error_mapping_api.py::test_real_mode_training_create_returns_controlled_503[asyncio] PASSED [ 24%]
tests/test_inference_api.py::test_inference_generate_returns_503_when_backend_disabled[asyncio] PASSED [ 25%]
tests/test_inference_api.py::test_inference_generate_success_with_vllm_adapter_contract[asyncio] PASSED [ 27%]
tests/test_inference_api.py::test_inference_generate_requires_auth[asyncio] PASSED [ 28%]
tests/test_inference_api.py::test_inference_generate_forbidden_for_other_user[asyncio] PASSED [ 30%]
tests/test_inference_api.py::test_inference_generate_handles_invalid_inputs[asyncio] PASSED [ 31%]
tests/test_inference_api.py::test_inference_generate_returns_404_for_missing_checkpoint[asyncio] PASSED [ 32%]
tests/test_inference_api.py::test_inference_health_reports_backend_state[asyncio] PASSED [ 34%]
tests/test_inference_backends.py::test_vllm_backend_builds_request_payload_and_parses_response[asyncio] PASSED [ 35%]
tests/test_inference_backends.py::test_vllm_backend_maps_http_error_to_backend_unavailable[asyncio] PASSED [ 37%]
tests/test_inference_backends.py::test_vllm_backend_maps_timeout_to_backend_unavailable[asyncio] PASSED [ 38%]
tests/test_inference_backends.py::test_vllm_backend_requires_configuration[asyncio] PASSED [ 40%]
tests/test_inference_backends.py::test_build_inference_backend_returns_disabled_backend_by_default[asyncio] PASSED [ 41%]
tests/test_inference_service.py::test_inference_service_rejects_disabled_backend[asyncio] PASSED [ 42%]
tests/test_inference_service.py::test_inference_service_enforces_project_ownership[asyncio] PASSED [ 44%]
tests/test_inference_service.py::test_inference_service_validates_target_selection[asyncio] PASSED [ 45%]
tests/test_inference_service.py::test_inference_service_calls_vllm_backend_successfully[asyncio] PASSED [ 47%]
tests/test_job_manager.py::test_create_job_emits_started_event_and_updates_projection[asyncio] PASSED [ 48%]
tests/test_job_manager.py::test_update_job_progress_emits_step_event_and_updates_projection[asyncio] PASSED [ 50%]
tests/test_job_manager.py::test_complete_job_emits_completed_event_and_prevents_further_updates[asyncio] PASSED [ 51%]
tests/test_job_manager.py::test_fail_job_emits_failed_event_and_updates_projection[asyncio] PASSED [ 52%]
tests/test_job_manager.py::test_get_job_status_and_list_jobs_work[asyncio] PASSED [ 54%]
tests/test_job_manager.py::test_missing_job_handling_is_explicit[asyncio] PASSED [ 55%]
tests/test_projection_builder.py::test_project_created_applied_correctly PASSED [ 57%]
tests/test_projection_builder.py::test_project_deleted_applied_correctly PASSED [ 58%]
tests/test_projection_builder.py::test_dataset_uploaded_and_deleted_applied_correctly PASSED [ 60%]
tests/test_projection_builder.py::test_training_events_update_state_correctly PASSED [ 61%]
tests/test_projection_builder.py::test_training_failed_updates_state_correctly PASSED [ 62%]
tests/test_projection_builder.py::test_model_events_update_state_correctly PASSED [ 64%]
tests/test_projection_builder.py::test_rebuild_from_events_reconstructs_state_correctly PASSED [ 65%]
tests/test_projection_builder.py::test_unknown_events_are_handled_intentionally PASSED [ 67%]
tests/test_projection_builder_day2.py::test_checkpoint_uploaded_and_deleted_update_projection PASSED [ 68%]
tests/test_projects_api.py::test_create_project_success[asyncio] PASSED  [ 70%]
tests/test_projects_api.py::test_list_projects_only_returns_current_users_projects[asyncio] PASSED [ 71%]
tests/test_projects_api.py::test_get_project_success[asyncio] PASSED     [ 72%]
tests/test_projects_api.py::test_get_project_forbidden_for_other_user[asyncio] PASSED [ 74%]
tests/test_projects_api.py::test_delete_project_success[asyncio] PASSED  [ 75%]
tests/test_projects_api.py::test_delete_project_removes_associated_files_and_state[asyncio] PASSED [ 77%]
tests/test_projects_api.py::test_delete_project_succeeds_when_associated_files_are_already_missing[asyncio] PASSED [ 78%]
tests/test_projects_api.py::test_delete_missing_project_returns_404[asyncio] PASSED [ 80%]
tests/test_projects_api.py::test_missing_auth_returns_401_for_projects[asyncio] PASSED [ 81%]
tests/test_projects_api.py::test_project_creation_persists_event[asyncio] PASSED [ 82%]
tests/test_shrikdb_client.py::test_mock_mode_detection_when_credentials_missing PASSED [ 84%]
tests/test_shrikdb_client.py::test_real_mode_detection_when_credentials_present PASSED [ 85%]
tests/test_shrikdb_client.py::test_append_event_and_sequence_numbers_increment PASSED [ 87%]
tests/test_shrikdb_client.py::test_read_stream_filters_from_sequence PASSED [ 88%]
tests/test_shrikdb_client.py::test_read_all_events_filters_by_event_type PASSED [ 90%]
tests/test_shrikdb_client.py::test_real_mode_operations_fail_explicitly PASSED [ 91%]
tests/test_storage_service.py::test_storage_service_save_exists_size_and_delete[asyncio] PASSED [ 92%]
tests/test_training_api.py::test_create_list_and_get_training_jobs[asyncio] PASSED [ 94%]
tests/test_training_api.py::test_training_jobs_require_auth[asyncio] PASSED [ 95%]
tests/test_training_api.py::test_training_job_access_is_forbidden_for_other_user[asyncio] PASSED [ 97%]
tests/test_training_websocket.py::test_websocket_subscribe_receive_unsubscribe_and_malformed[asyncio] PASSED [ 98%]
tests/test_training_websocket.py::test_websocket_disconnect_cleans_up_subscriptions[asyncio] PASSED [100%]

=============================== warnings summary ===============================
tests/test_training_websocket.py::test_websocket_subscribe_receive_unsubscribe_and_malformed[asyncio]
  /home/theshriks/lokiai_nemo_bridge_backend/.venv/lib/python3.13/site-packages/websockets/legacy/__init__.py:6: DeprecationWarning: websockets.legacy is deprecated; see https://websockets.readthedocs.io/en/stable/howto/upgrade.html for upgrade instructions
    warnings.warn(  # deprecated in 14.0 - 2024-11-09

tests/test_training_websocket.py::test_websocket_subscribe_receive_unsubscribe_and_malformed[asyncio]
  /home/theshriks/lokiai_nemo_bridge_backend/.venv/lib/python3.13/site-packages/uvicorn/protocols/websockets/websockets_impl.py:17: DeprecationWarning: websockets.server.WebSocketServerProtocol is deprecated
    from websockets.server import WebSocketServerProtocol

tests/test_training_websocket.py::test_websocket_subscribe_receive_unsubscribe_and_malformed[asyncio]
tests/test_training_websocket.py::test_websocket_disconnect_cleans_up_subscriptions[asyncio]
  /home/theshriks/lokiai_nemo_bridge_backend/.venv/lib/python3.13/site-packages/websockets/legacy/server.py:1178: DeprecationWarning: remove second argument of ws_handler
    warnings.warn("remove second argument of ws_handler", DeprecationWarning)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 70 passed, 4 warnings in 3.83s ========================
```

## Final Result

- Final pass count: `70 passed`
- Warning count: `4 warnings`
- Previous Day 1, Day 2, and Day 3 tests still pass in the same full-suite run.

## Remaining Limitations

- Real ShrikDB integration is still intentionally unsupported. The change here is the API error mapping, not a backend implementation.
- Event storage is still in-memory in mock mode and resets on process restart.
- Day 3 inference still validates `checkpoint_id` and `model_id` only at the application level; it does not dynamically load checkpoints into vLLM.
- Inference streaming is still not implemented.
- Dataset and checkpoint files are still local-disk only, with no object storage, distributed locking, or background reconciliation for external file tampering.
