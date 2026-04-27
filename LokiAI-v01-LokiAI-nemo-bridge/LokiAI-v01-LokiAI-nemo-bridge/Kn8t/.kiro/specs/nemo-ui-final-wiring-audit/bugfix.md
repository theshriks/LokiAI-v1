# Bugfix Requirements Document

## Introduction

Multiple pages in the NeMo Developer Hub UI are showing placeholder text ("Coming in Phase 4"), making non-functional API calls to invalid endpoints, or have dead buttons that don't perform real actions. The backend is live at http://localhost:8000 with working endpoints, but the frontend is not properly wired to use them. This affects the Evaluate page (placeholder barrier), Models page (hardcoded data), Overview page (LIVE indicator), and multiple test files (invalid WebSocket endpoint /ws/gpu causing 404 errors).

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN the user navigates to the Evaluate page THEN the system displays a construction barrier with "Coming in Phase 4" placeholder text instead of showing a functional evaluation dashboard

1.2 WHEN the Evaluate page loads THEN the system does not call POST /api/system/version, POST /api/system/status, or POST /api/system/gpu to fetch system information

1.3 WHEN the Evaluate page is displayed THEN the system does not show version cards (NeMo/PyTorch/CUDA), GPU utilization bar, or system metrics (CPU%, memory, disk)

1.4 WHEN the user views the Evaluate page THEN the system does not provide a "Run Benchmark" button to POST to /nemo/eval with job_id, model_path, and benchmarks

1.5 WHEN the Models page loads THEN the system displays 12 hardcoded models in the sidebar instead of fetching real model list from POST /api/system/list-models

1.6 WHEN the Models page displays models THEN the system does not show each model with name, size, type, and last modified timestamp from the backend

1.7 WHEN the user views a model on the Models page THEN the system does not provide a "Load for Inference" button per model

1.8 WHEN the user views a model on the Models page THEN the system does not provide a "Delete" button with confirmation dialog per model

1.9 WHEN the Models page receives an empty model list THEN the system does not show an empty state message

1.10 WHEN the user clicks "Validate" buttons across pages THEN the system does not send POST /api/settings/validate-path to verify paths

1.11 WHEN the user clicks "Hide Logs" buttons THEN the system does not toggle log panel visibility using local state

1.12 WHEN the user clicks navigation items THEN the system does not route to the correct page

1.13 WHEN the user submits forms THEN the system does not fire the correct API endpoint

1.14 WHEN the Overview page displays the LIVE indicator THEN the system does not check /health endpoint to determine if it should be green (200 response) or red (non-200 response)

1.15 WHEN test files run THEN the system attempts to connect to GET /ws/gpu WebSocket endpoint which returns 404 errors repeatedly

1.16 WHEN WebSocket connections are established THEN the system does not confirm each connects to valid endpoints like ws://localhost:8000/ws/jobs/{jobId}

### Expected Behavior (Correct)

2.1 WHEN the user navigates to the Evaluate page THEN the system SHALL remove the construction barrier placeholder entirely and display a real evaluation dashboard

2.2 WHEN the Evaluate page mounts THEN the system SHALL call POST /api/system/version, POST /api/system/status, and POST /api/system/gpu to fetch system information

2.3 WHEN the Evaluate page displays system information THEN the system SHALL show a top row with NeMo/PyTorch/CUDA version cards, a middle section with GPU utilization bar (polling every 5 seconds), and a bottom section with system metrics (CPU%, memory, disk)

2.4 WHEN the user views the Evaluate page THEN the system SHALL provide a "Run Benchmark" button that POSTs to /nemo/eval with payload {job_id, model_path, benchmarks} and displays benchmark results via WebSocket connection to /ws/jobs/{jobId}

2.5 WHEN the Models page loads THEN the system SHALL fetch the real model list from POST /api/system/list-models and display each model in the sidebar

2.6 WHEN the Models page displays models THEN the system SHALL show each model with name, size, type, and last modified timestamp from the backend response

2.7 WHEN the user views a model on the Models page THEN the system SHALL provide a "Load for Inference" button per model that triggers model loading

2.8 WHEN the user views a model on the Models page THEN the system SHALL provide a "Delete" button per model that shows a confirmation dialog before deletion

2.9 WHEN the Models page receives an empty model list THEN the system SHALL show an empty state message "No models found"

2.10 WHEN the user clicks "Validate" buttons across pages THEN the system SHALL send POST /api/settings/validate-path with {path} payload and display validation results

2.11 WHEN the user clicks "Hide Logs" buttons THEN the system SHALL toggle log panel visibility using local state management

2.12 WHEN the user clicks navigation items THEN the system SHALL route to the correct page using the application router

2.13 WHEN the user submits forms THEN the system SHALL fire the correct API endpoint with proper payload structure

2.14 WHEN the Overview page displays the LIVE indicator THEN the system SHALL call /health endpoint and display green indicator if response is 200, red indicator otherwise

2.15 WHEN test files run THEN the system SHALL NOT attempt to connect to /ws/gpu endpoint and SHALL remove all references to this invalid endpoint

2.16 WHEN WebSocket connections are established THEN the system SHALL confirm each connects to valid endpoints (e.g., ws://localhost:8000/ws/jobs/{jobId}) and SHALL replace or remove any invalid WebSocket endpoints

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the user navigates between pages THEN the system SHALL CONTINUE TO maintain the existing routing structure and page layouts

3.2 WHEN the user interacts with the Fine-Tune page THEN the system SHALL CONTINUE TO validate forms, stream training logs, and display training runs as currently implemented

3.3 WHEN the user interacts with the Inference page THEN the system SHALL CONTINUE TO support ASR/TTS inference with file upload, drag-and-drop, and result display as currently implemented

3.4 WHEN the user interacts with the Checkpoints page THEN the system SHALL CONTINUE TO fetch checkpoint data, display grid layout, and support delete/download/compare operations as currently implemented

3.5 WHEN the user interacts with the Settings page THEN the system SHALL CONTINUE TO fetch settings, persist changes on blur, verify API keys, and validate paths as currently implemented

3.6 WHEN the user views the Overview page THEN the system SHALL CONTINUE TO display GPU cards, system health metrics, and recent activity as currently implemented

3.7 WHEN any page encounters an error THEN the system SHALL CONTINUE TO display toast notifications with error messages

3.8 WHEN the user interacts with forms THEN the system SHALL CONTINUE TO perform client-side validation using Zod schemas

3.9 WHEN the user views loading states THEN the system SHALL CONTINUE TO display spinners and loading indicators

3.10 WHEN the user views data tables THEN the system SHALL CONTINUE TO display formatted data with proper styling and badges

3.11 WHEN the user interacts with buttons THEN the system SHALL CONTINUE TO show hover states, disabled states, and loading states as currently implemented
