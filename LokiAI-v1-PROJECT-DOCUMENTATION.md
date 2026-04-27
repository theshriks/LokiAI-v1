# ⚠️ PROJECT CONFIDENTIALITY NOTICE ⚠️

# 🔒 THIS REPOSITORY IS HOSTED ON AN EMPTY GITHUB ACCOUNT TO MAINTAIN PROJECT CONFIDENTIALITY 🔒

**Repository:** https://github.com/theshriks/LokiAI-v1

This is a **confidential project** and the code is hosted on a separate GitHub account specifically created to maintain privacy and security of the proprietary LokiAI platform development.

---

# LokiAI v1 — NeMo Bridge Backend System

## 📋 Document Purpose

This document provides comprehensive technical documentation for the **LokiAI / NeMo Bridge Backend** system, a FastAPI-based backend foundation that integrates LokiAI with NVIDIA's NeMo framework for managing complete machine learning workflows.

---

## 🎯 Project Overview

**LokiAI / NeMo Bridge Backend** is an event-sourced, FastAPI-based backend system that provides REST API and WebSocket infrastructure for managing end-to-end machine learning workflows including:

- **Project Management** - Organize ML work with user-scoped projects
- **Dataset Handling** - Upload, store, validate, and manage training datasets
- **Training Orchestration** - Create and monitor training jobs with real-time WebSocket streaming
- **Checkpoint Management** - Store, retrieve, and download model checkpoints
- **Inference Execution** - Run predictions against vLLM backends with explicit backend abstraction
- **Evaluation Workflows** - Test model performance with local execution and deterministic metrics
- **User Settings** - Personalized, user-scoped configuration management

---

## 🏗️ Architecture Overview

### Event-Sourced Architecture

The system is built on a robust event-sourcing pattern:

- **ShrikDB Client**: Abstraction layer supporting both mock (in-memory) and real modes for event persistence
- **ProjectionBuilder**: Event-sourced state management that rebuilds application state from events
- **ServiceContainer**: Dependency injection container wiring all services together

### Layered Design

```
┌─────────────────────────────────────────────────────────┐
│                    HTTP/WebSocket Layer                  │
│  (Routers: Projects, Datasets, Training, Checkpoints,   │
│   Inference, Evaluations, Settings)                      │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                     Service Layer                        │
│  (Business Logic: ProjectService, DatasetService,       │
│   JobManager, CheckpointService, InferenceService,       │
│   EvaluationService, SettingsService)                    │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                  Event Store & Projections               │
│  (ShrikDB Client, ProjectionBuilder, Event Records)     │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    Storage Layer                         │
│  (Local File Storage, StorageService)                   │
└─────────────────────────────────────────────────────────┘
```

### Key Design Patterns

- **Event Sourcing** - All state changes persisted as immutable events
- **Projection Pattern** - Efficient read models built from events for fast queries
- **User Scoping** - All resources scoped to authenticated user via project ownership
- **Explicit Error Handling** - Known failure modes return controlled responses (503), not generic 500s
- **Honest Limitations** - No fake data, no simulated processes, no pretended functionality

---

## 🛠️ Technology Stack

### Core Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.11+ | Core language |
| **FastAPI** | 0.118.0 | Web framework |
| **Uvicorn** | 0.37.0 | ASGI server |
| **Pydantic** | 2.12.0 | Data validation |
| **httpx** | 0.28.0 | Async HTTP client |
| **aiofiles** | 24.1.0 | Async file operations |
| **python-multipart** | 0.0.20 | File upload handling |

### Testing Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| **pytest** | 9.0.0 | Test framework |
| **websockets** | 15.0.0 | WebSocket testing |

### External Integrations

- **vLLM** - OpenAI-compatible inference backend (optional, disabled by default)
- **ShrikDB** - Event store abstraction (real mode not yet implemented)

---

## 📦 Repository Structure

This project is organized into **5 separate branches** corresponding to different development phases:

### Branch Structure

```
main/
├── LokiAI-v01-main/                              → main branch
├── LokiAI-v01-nemo-backend/                      → nemo-backend branch
├── LokiAI-v01-LokiAI-nemo-bridge/               → nemo-bridge branch
├── LokiAI-v01-LokiAI-Shrish/                    → shrish-dev branch
└── LokiAI-v01-feat-phase4-storage-phase5-evaluation/ → phase5-evaluation branch
```

Each folder represents a distinct development branch with specific features and implementations.

---

## 🚀 Development Phases

### Phase 1 (Day 1): Foundation
✅ **Complete**
- Projects CRUD API
- Dataset upload/list/get/delete API
- User authentication (local, deterministic tokens)
- Event-sourced projection system
- Automated test coverage

### Phase 2 (Day 2): Training & Checkpoints
✅ **Complete**
- WebSocket streaming for training jobs
- JobManager for training state management
- Training job APIs (create, list, get, progress, complete, fail)
- Checkpoint upload/list/get/download/delete API
- StorageService for file operations
- Real loopback WebSocket tests

### Phase 3 (Day 3): Inference
✅ **Complete**
- Inference backend abstraction (disabled/vllm modes)
- vLLM HTTP adapter with OpenAI-compatible contract
- Inference service layer with validation
- `/inference/health` and `/inference/generate` endpoints
- Explicit disabled backend failure mode

### Phase 4 (Day 4): Evaluations & Settings
✅ **Complete**
- Evaluation workflow foundation with event-backed state
- Evaluation APIs (create, list, get, start)
- User-scoped typed settings management
- Settings APIs (get, update)
- Honest unsupported execution behavior (503 when no backend)

### Phase 5: Evaluation Hardening
✅ **Complete**
- Local evaluation execution using stored datasets
- Deterministic metrics persistence
- Bounded partial metrics for failed runs
- Dataset validation and error handling
- Backend unavailable/invalid response mapping

---

## 📊 Test Coverage

**Current Status:** ✅ **102 tests passing**

```
Phase 1-4 Tests: All passing
Phase 5 Tests: All passing
Full Regression Suite: 102 passed, 5 warnings
```

### Test Categories

- ✅ Projects API tests
- ✅ Datasets API tests
- ✅ Training API tests
- ✅ Checkpoints API tests
- ✅ Inference API tests
- ✅ Evaluations API tests
- ✅ Settings API tests
- ✅ WebSocket tests
- ✅ Service layer tests
- ✅ Projection builder tests
- ✅ Storage service tests
- ✅ Error mapping tests

---

## 🔌 API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Application health check |

### Projects

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/projects` | Create new project |
| `GET` | `/projects` | List all projects |
| `GET` | `/projects/{project_id}` | Get project details |
| `DELETE` | `/projects/{project_id}` | Delete project |

### Datasets

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/datasets/upload` | Upload dataset |
| `GET` | `/datasets` | List datasets |
| `GET` | `/datasets/{dataset_id}` | Get dataset details |
| `DELETE` | `/datasets/{dataset_id}` | Delete dataset |

### Training Jobs

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/training/jobs` | Create training job |
| `GET` | `/training/jobs` | List training jobs |
| `GET` | `/training/jobs/{job_id}` | Get job details |
| `POST` | `/training/jobs/{job_id}/progress` | Update job progress |
| `POST` | `/training/jobs/{job_id}/complete` | Mark job complete |
| `POST` | `/training/jobs/{job_id}/fail` | Mark job failed |
| `WS` | `/training/ws` | WebSocket streaming |

### Checkpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/checkpoints/upload` | Upload checkpoint |
| `GET` | `/checkpoints` | List checkpoints |
| `GET` | `/checkpoints/{checkpoint_id}` | Get checkpoint details |
| `GET` | `/checkpoints/{checkpoint_id}/download` | Download checkpoint |
| `DELETE` | `/checkpoints/{checkpoint_id}` | Delete checkpoint |

### Inference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/inference/health` | Inference backend health |
| `POST` | `/inference/generate` | Generate inference |

### Evaluations

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/evaluations` | Create evaluation |
| `GET` | `/evaluations` | List evaluations |
| `GET` | `/evaluations/{evaluation_id}` | Get evaluation details |
| `POST` | `/evaluations/{evaluation_id}/start` | Start evaluation |

### Settings

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/settings` | Get user settings |
| `PUT` | `/settings` | Update user settings |

---

## 🔐 Authentication

The system uses **local, deterministic authentication** for development:

### Development Tokens

```bash
# User 1
Authorization: Bearer dev-token-user-1  → user-1

# User 2
Authorization: Bearer dev-token-user-2  → user-2
```

### Example Usage

```bash
curl -H 'Authorization: Bearer dev-token-user-1' \
     http://127.0.0.1:8000/projects
```

---

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | LokiAI / NeMo Bridge Backend | Application title |
| `ENVIRONMENT` | development | Environment label |
| `UPLOAD_DIR` | ./uploads | Dataset storage directory |
| `CHECKPOINT_DIR` | ./checkpoints | Checkpoint storage directory |
| `SHRIKDB_URL` | None | ShrikDB connection URL |
| `SHRIKDB_CLIENT_ID` | None | ShrikDB client ID |
| `SHRIKDB_CLIENT_KEY` | None | ShrikDB client key |
| `INFERENCE_BACKEND` | disabled | Inference backend (disabled/vllm) |
| `EVALUATION_BACKEND` | disabled | Evaluation backend (disabled/local) |
| `VLLM_BASE_URL` | None | vLLM server base URL |
| `VLLM_MODEL_NAME` | None | vLLM model name |
| `VLLM_API_KEY` | None | vLLM API key |
| `VLLM_TIMEOUT_SECONDS` | 30.0 | vLLM request timeout |

### Configuration Rules

- `UPLOAD_DIR` and `CHECKPOINT_DIR` **must** be different directories
- `VLLM_BASE_URL` must be absolute HTTP/HTTPS URL without path/query/fragment
- ShrikDB real mode requires all three credentials (URL, CLIENT_ID, CLIENT_KEY)

---

## 📡 WebSocket Usage

### Connection

Connect using the same bearer token as HTTP requests:

```javascript
const ws = new WebSocket('ws://127.0.0.1:8000/training/ws');
ws.setRequestHeader('Authorization', 'Bearer dev-token-user-1');
```

### Subscribe to Job

```json
{
  "action": "subscribe",
  "job_id": "job-123"
}
```

### Unsubscribe from Job

```json
{
  "action": "unsubscribe",
  "job_id": "job-123"
}
```

### Broadcast Message Format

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

---

## 🧪 Inference Usage

### Example Request

```bash
curl -H 'Authorization: Bearer dev-token-user-1' \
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

### Important Behavior

- Requires exactly one of `checkpoint_id` or `model_id`
- Streaming not implemented (requests with `stream=true` are rejected)
- Backend disabled by default
- When `INFERENCE_BACKEND=vllm`, requests forwarded to vLLM HTTP endpoint
- Project and checkpoint ownership validated before backend request

---

## 📈 Evaluation Usage

### Example Request

```bash
curl -H 'Authorization: Bearer dev-token-user-1' \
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

### Evaluation Behavior

- Requires exactly one of `checkpoint_id` or `model_id`
- Dataset attachment optional but must belong to same project if provided
- `EVALUATION_BACKEND=disabled` returns controlled `503 Service Unavailable`
- `EVALUATION_BACKEND=local` executes prompt-based cases through inference backend
- Supports `jsonl`, `json`, and `csv` datasets
- Each case must include non-empty `prompt`
- `expected_output` optional, used for exact-match metrics when present
- Persists deterministic metrics for completed runs
- Persists bounded partial metrics for failed runs

---

## 🎛️ Settings Usage

### Example Update Request

```bash
curl -H 'Authorization: Bearer dev-token-user-1' \
     -H 'Content-Type: application/json' \
     -X PUT http://127.0.0.1:8000/settings \
     -d '{
       "default_inference_max_tokens": 512,
       "default_inference_temperature": 0.2,
       "default_inference_top_p": 0.95,
       "default_evaluation_type": "baseline-check"
     }'
```

### Settings Behavior

- Scoped to authenticated user
- Unknown keys rejected
- Partial updates supported
- Numeric fields can be reset to defaults by sending `null`
- Persistence follows in-memory mock event-store limitations

---

## 🗂️ Data Models (Projections)

### ProjectProjection

```python
{
  "id": str,
  "name": str,
  "description": str | None,
  "created_at": str,
  "created_by": str
}
```

### DatasetProjection

```python
{
  "id": str,
  "name": str,
  "file_path": str,
  "size_bytes": int,
  "format": str,
  "project_id": str,
  "uploaded_by": str,
  "uploaded_at": str,
  "status": str
}
```

### TrainingJobProjection

```python
{
  "id": str,
  "project_id": str,
  "status": str,
  "started_at": str,
  "started_by": str,
  "completed_at": str | None,
  "failed_at": str | None,
  "current_step": str | None,
  "error_message": str | None,
  "step_count": int,
  "details": dict
}
```

### CheckpointProjection

```python
{
  "id": str,
  "name": str,
  "project_id": str,
  "model_id": str | None,
  "training_job_id": str | None,
  "file_path": str,
  "size_bytes": int,
  "step": int | None,
  "loss": float | None,
  "created_at": str,
  "created_by": str
}
```

### EvaluationProjection

```python
{
  "id": str,
  "project_id": str,
  "evaluation_type": str,
  "status": str,
  "created_at": str,
  "created_by": str,
  "dataset_id": str | None,
  "model_id": str | None,
  "checkpoint_id": str | None,
  "metadata": dict,
  "started_at": str | None,
  "completed_at": str | None,
  "failed_at": str | None,
  "error_message": str | None,
  "result_summary": str | None,
  "metrics": dict
}
```

### UserSettingsProjection

```python
{
  "user_id": str,
  "default_inference_max_tokens": int | None,
  "default_inference_temperature": float | None,
  "default_inference_top_p": float | None,
  "default_evaluation_type": str | None,
  "updated_at": str
}
```

---

## 📋 Event Types

The system uses event sourcing with the following event types:

### Project Events
- `project.created`
- `project.deleted`

### Dataset Events
- `dataset.uploaded`
- `dataset.deleted`

### Training Events
- `training.started`
- `training.step`
- `training.completed`
- `training.failed`

### Model Events
- `model.created`
- `model.deleted`

### Checkpoint Events
- `checkpoint.uploaded`
- `checkpoint.deleted`

### Evaluation Events
- `evaluation.created`
- `evaluation.started`
- `evaluation.completed`
- `evaluation.failed`

### Settings Events
- `settings.updated`

---

## ⚠️ Known Limitations

### Intentional Limitations

1. **Real ShrikDB Integration** - Not implemented; real mode raises explicit `UnsupportedRealShrikDBOperationError` (returns 503)
2. **Event Storage** - Mock mode is in-memory only, resets on process restart
3. **Training Executor** - No real training executor; status changes via explicit API calls only
4. **Model CRUD API** - Not yet implemented; `model_id` validated only if model exists in projection
5. **Dynamic Checkpoint Loading** - Checkpoints not dynamically loaded into vLLM
6. **Inference Streaming** - Not implemented
7. **External Benchmark Runner** - No external evaluation runner beyond local prompt execution
8. **Project-Scoped Settings** - Only user-scoped settings currently supported
9. **Object Storage** - Local disk only; no distributed storage, virus scanning, or locking

### Known Issues (From Code Review)

1. ⚠️ **Project deletion doesn't cascade to dataset/checkpoint files** - Files remain on disk after project deletion
2. ⚠️ **Checkpoint downloads buffer entire file** - Should use `FileResponse` for streaming
3. ⚠️ **vLLM payload shape** - May need adjustment for raw HTTP contract
4. ✅ **ShrikDB real mode error handling** - Fixed with global exception handler (returns 503)

---

## 🚦 Installation & Setup

### Requirements

- Python 3.11+
- pip or uv package manager

### Installation

```bash
# Navigate to project directory
cd /path/to/project

# Create virtual environment
python3 -m venv .venv

# Install dependencies
.venv/bin/pip install -e '.[dev]'
```

### Running the Server

```bash
# Start development server
.venv/bin/uvicorn app.main:app --reload
```

### Running Tests

```bash
# Run all tests
.venv/bin/python -m pytest -vv

# Run specific test file
.venv/bin/python -m pytest tests/test_projects_api.py -vv

# Run with coverage
.venv/bin/python -m pytest --cov=app --cov-report=html
```

---

## 🎯 Design Principles

### 1. Honest Limitations
No fake data, no simulated functionality, no pretended capabilities. The system clearly communicates what it can and cannot do.

### 2. Explicit Error Handling
Known failure modes return controlled responses (503 Service Unavailable) with clear messages, not generic 500 errors.

### 3. User-Scoped Access
All resources validated against project ownership. Users can only access their own projects, datasets, and checkpoints.

### 4. Event Sourcing
All state changes persisted as immutable events, enabling audit trails and state reconstruction.

### 5. Projection Pattern
Efficient read models built from events for fast queries without scanning entire event log.

### 6. Async Throughout
Full async/await support with aiofiles and httpx for non-blocking I/O operations.

### 7. Comprehensive Testing
102 tests covering services, APIs, projections, adapters, and WebSocket behavior.

---

## 🔄 Development Workflow

### 1. Feature Development
```bash
# Create feature branch
git checkout -b feature/new-feature

# Make changes
# Write tests
# Run tests
.venv/bin/python -m pytest -vv

# Commit changes
git commit -m "feat: add new feature"
```

### 2. Code Review
- All changes require tests
- Maintain 100% test pass rate
- Follow existing code patterns
- Update documentation

### 3. Deployment
- Ensure all tests pass
- Update version numbers
- Tag releases
- Deploy to target environment

---

## 📚 Additional Documentation

### Implementation Reports

- `DAY2_IMPLEMENTATION_REPORT.md` - Phase 2 implementation details
- `DAY3_IMPLEMENTATION_REPORT.md` - Phase 3 implementation details
- `DAY3_VLLM_LIVE_VALIDATION_REPORT.md` - vLLM integration validation
- `DAY4_IMPLEMENTATION_REPORT.md` - Phase 4 implementation details
- `PHASE5_IMPROVEMENT_REPORT.md` - Phase 5 evaluation hardening
- `CODE_REVIEW_REPORT.md` - Code review findings
- `REVIEW_FIXES_REPORT.md` - Review fixes implementation
- `HARDENING_REPORT.md` - System hardening details

---

## 🤝 Contributing

This is a confidential project. Contributions are limited to authorized team members only.

### Code Standards

- Follow PEP 8 style guide
- Use type hints throughout
- Write comprehensive docstrings
- Maintain test coverage
- Use async/await for I/O operations
- Follow existing patterns and conventions

---

## 📞 Support & Contact

For questions or issues related to this project, contact the LokiAI development team through authorized channels only.

---

## 📄 License

**Proprietary and Confidential**

This code is proprietary to LokiAI and is not licensed for public use, modification, or distribution.

---

## 🔒 Security Notice

This repository contains confidential and proprietary code. Do not share, distribute, or discuss this code outside of authorized channels.

**All access is logged and monitored.**

---

**Last Updated:** April 28, 2026  
**Version:** 1.0  
**Status:** Active Development  
**Test Coverage:** 102/102 tests passing ✅
