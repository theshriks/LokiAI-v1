# LokiAI / NeMo Bridge Backend

Day 1 through Day 4 backend foundation for LokiAI / NeMo Bridge, plus Phase 5 evaluation-path hardening, with:
- credential-aware ShrikDB client selection
- event-sourced projection builder for projects, datasets, training jobs, models, and checkpoints
- projects CRUD API
- dataset upload/list/get/delete API
- training job creation, status lookup, status updates, and WebSocket streaming
- checkpoint upload/list/get/download/delete API
- inference service layer with explicit backend abstraction
- evaluation workflow foundation with explicit unsupported execution behavior
- user-scoped typed settings management
- disabled-by-default inference mode with optional vLLM HTTP adapter
- centralized app wiring and config
- automated test coverage for services, HTTP APIs, projections, adapter contracts, and WebSocket behavior

## Requirements
- Python 3.11+

## Install
```bash
cd /home/theshriks/lokiai_nemo_bridge_backend
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
```

## Run
```bash
cd /home/theshriks/lokiai_nemo_bridge_backend
.venv/bin/uvicorn app.main:app --reload
```

## Run Tests
```bash
cd /home/theshriks/lokiai_nemo_bridge_backend
.venv/bin/python -m pytest -vv
```

## Local Auth Tokens
The auth layer is intentionally local and deterministic for this backend foundation.

- `dev-token-user-1` -> `user-1`
- `dev-token-user-2` -> `user-2`

Use them like:
```bash
curl -H 'Authorization: Bearer dev-token-user-1' http://127.0.0.1:8000/projects
```

## Environment Variables
- `APP_NAME`: optional app title override
- `ENVIRONMENT`: optional environment label, defaults to `development`
- `UPLOAD_DIR`: local directory for dataset storage, defaults to `./uploads`
- `CHECKPOINT_DIR`: local directory for checkpoint storage, defaults to `./checkpoints`
- `SHRIKDB_URL`: enables real-mode interface only when set with both credentials
- `SHRIKDB_CLIENT_ID`: enables real-mode interface only when set with both other ShrikDB vars
- `SHRIKDB_CLIENT_KEY`: enables real-mode interface only when set with both other ShrikDB vars
- `INFERENCE_BACKEND`: `disabled` or `vllm`, defaults to `disabled`
- `EVALUATION_BACKEND`: `disabled` or `local`, defaults to `disabled`
- `VLLM_BASE_URL`: base URL for a running vLLM OpenAI-compatible HTTP server. It must be an absolute `http://` or `https://` URL without a path, query string, or fragment.
- `VLLM_MODEL_NAME`: served model name sent to the vLLM completions endpoint
- `VLLM_API_KEY`: optional bearer token passed to the vLLM HTTP server
- `VLLM_TIMEOUT_SECONDS`: request timeout for vLLM calls, defaults to `30.0`

## API Summary
### Core
- `GET /health`

### Projects
- `POST /projects`
- `GET /projects`
- `GET /projects/{project_id}`
- `DELETE /projects/{project_id}`

### Datasets
- `POST /datasets/upload`
- `GET /datasets`
- `GET /datasets/{dataset_id}`
- `DELETE /datasets/{dataset_id}`

### Training Jobs
- `POST /training/jobs`
- `GET /training/jobs`
- `GET /training/jobs/{job_id}`
- `POST /training/jobs/{job_id}/progress`
- `POST /training/jobs/{job_id}/complete`
- `POST /training/jobs/{job_id}/fail`
- `WS /training/ws`

### Checkpoints
- `POST /checkpoints/upload`
- `GET /checkpoints`
- `GET /checkpoints/{checkpoint_id}`
- `GET /checkpoints/{checkpoint_id}/download`
- `DELETE /checkpoints/{checkpoint_id}`

### Inference
- `GET /inference/health`
- `POST /inference/generate`

### Evaluations
- `POST /evaluations`
- `GET /evaluations`
- `GET /evaluations/{evaluation_id}`
- `POST /evaluations/{evaluation_id}/start`

### Settings
- `GET /settings`
- `PUT /settings`

## WebSocket Usage
Connect with the same bearer token used for HTTP requests.

Example subscribe message:
```json
{"action":"subscribe","job_id":"job-123"}
```

Example unsubscribe message:
```json
{"action":"unsubscribe","job_id":"job-123"}
```

Broadcast payload shape:
```json
{
  "type": "training.step",
  "job_id": "job-123",
  "data": {
    "id": "job-123",
    "step": "preparing",
    "details": {"percent": 10}
  },
  "timestamp": "2026-04-03T00:00:00+00:00"
}
```

## Inference Usage
Day 3 adds a non-streaming inference endpoint.

Example request against checkpoint-backed inference context:
```bash
curl \
  -H 'Authorization: Bearer dev-token-user-1' \
  -H 'Content-Type: application/json' \
  -X POST http://127.0.0.1:8000/inference/generate \
  -d '{
    "project_id": "<project-id>",
    "checkpoint_id": "<checkpoint-id>",
    "prompt": "Summarize this dataset schema.",
    "max_tokens": 128,
    "temperature": 0.2,
    "top_p": 0.95
  }'
```

Important Day 3 behavior:
- inference requires exactly one of `checkpoint_id` or `model_id`
- streaming is not implemented in Day 3 and requests with `stream=true` are rejected
- the backend is disabled by default
- when `INFERENCE_BACKEND=vllm`, the server sends requests to a real vLLM-compatible HTTP endpoint if configured
- existing project and checkpoint ownership checks still apply before any backend request is sent

## Evaluation Usage
Day 4 adds the evaluation workflow foundation, and the current Phase 5 work adds a local execution mode on top of it.

Example request against checkpoint-backed evaluation context:
```bash
curl \
  -H 'Authorization: Bearer dev-token-user-1' \
  -H 'Content-Type: application/json' \
  -X POST http://127.0.0.1:8000/evaluations \
  -d '{
    "project_id": "<project-id>",
    "checkpoint_id": "<checkpoint-id>",
    "dataset_id": "<dataset-id>",
    "evaluation_type": "baseline-check",
    "metadata": {"suite": "smoke"}
  }'
```

Important Day 4 evaluation behavior:
- evaluations require exactly one of `checkpoint_id` or `model_id`
- dataset attachment is optional, but if provided it must belong to the same project
- evaluation creation persists real workflow state in the event-backed projection layer
- `EVALUATION_BACKEND=disabled` keeps `POST /evaluations/{evaluation_id}/start` as a controlled `503 Service Unavailable` failure
- `EVALUATION_BACKEND=local` executes prompt-based cases from stored dataset files through the configured inference backend
- local evaluation currently supports `jsonl`, `json`, and `csv` datasets
- each local evaluation case must include a non-empty `prompt`
- `expected_output` is optional and, when present, is used for exact-match metrics only
- local evaluation persists deterministic metrics for completed runs and bounded partial metrics for failed runs
- no fake scores, metrics, or benchmark outputs are generated

## Settings Usage
Day 4 adds user-scoped typed settings.

Example update request:
```bash
curl \
  -H 'Authorization: Bearer dev-token-user-1' \
  -H 'Content-Type: application/json' \
  -X PUT http://127.0.0.1:8000/settings \
  -d '{
    "default_inference_max_tokens": 512,
    "default_inference_temperature": 0.2,
    "default_inference_top_p": 0.95,
    "default_evaluation_type": "baseline-check"
  }'
```

Settings behavior:
- settings are scoped to the current authenticated user
- unknown keys are rejected
- partial updates are supported
- numeric fields can be reset to their defaults by sending `null`
- settings persistence follows the same in-memory mock event-store limitations as the rest of the app

## Behavior Notes
- If ShrikDB credentials are absent, the app uses in-memory mock event storage.
- If all three ShrikDB credentials are present, the app switches to real-mode interface selection. Because no real adapter is implemented yet, write operations return a controlled `503 Service Unavailable` response instead of a generic `500`.
- `UPLOAD_DIR` and `CHECKPOINT_DIR` must resolve to different directories.
- Dataset files are stored under the configured upload directory using generated IDs, not the raw client filename.
- Checkpoint files are stored under the configured checkpoint directory using generated IDs, not the raw client filename.
- Stored dataset and checkpoint paths are derived from generated IDs, not raw client-controlled paths, and the storage layer rejects directory components and overwrite attempts.
- Deleting a project also removes its associated dataset and checkpoint files from local disk before the project projection is removed. Files that are already missing on disk are treated as cleanly absent.
- Project, dataset, training job, checkpoint, and inference access is scoped to the current authenticated user via project ownership.
- Job updates and checkpoint uploads persist events to the ShrikDB client and update projections immediately.
- WebSocket messages are only sent when real job manager operations occur. There is no simulated background training loop.
- Inference validates project ownership and the referenced checkpoint or model before calling the configured backend.
- Checkpoint downloads are served with a file-backed response instead of preloading the entire artifact into memory.
- Evaluation records are event-backed and project-scoped. They preserve honest workflow state for disabled, completed, and failed execution paths.
- User settings are event-backed and scoped to the authenticated user.

## Known Intentional Limitations
- Real ShrikDB integration is intentionally not implemented because backend protocol details were not provided. Real mode still raises explicit `UnsupportedRealShrikDBOperationError` internally for unsupported operations, and the HTTP API maps that condition to `503 Service Unavailable`.
- Event storage in mock mode is in-memory only and resets with process restart.
- There is no real training executor in Day 2. Job status changes happen only through the explicit job manager and training status endpoints.
- There is no model CRUD API yet. `model_id` on checkpoints and inference is validated only if a model already exists in the projection state.
- Day 3 does not dynamically load checkpoints into vLLM or manage model deployment. `checkpoint_id` and `model_id` are validated application context only; actual generation is sent to the configured served vLLM model name.
- When the Day 3 inference adapter forwards optional metadata to a vLLM-compatible HTTP endpoint, it sends that metadata as top-level JSON fields in the raw HTTP request body rather than nesting it under an SDK-only `extra_body` wrapper.
- Inference streaming is not implemented in Day 3.
- Local evaluation execution is the only real evaluation runner in this repository today. It runs stored prompt cases through the configured inference backend and records simple exact-match metrics when references are available.
- There is still no external benchmark runner, no richer grading framework, and no training-runtime-backed evaluation path beyond the local prompt execution mode.
- Day 4 settings are user-scoped only. There is no project-scoped or organization-scoped settings layer yet.
- Dataset and checkpoint files are stored on local disk only. No object storage, virus scanning, or distributed locking is included.
- Project names, evaluation types, and settings string fields must contain non-whitespace characters when provided.
