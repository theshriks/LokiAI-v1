# Bugfix Requirements Document

## Introduction

Multiple pages in the NeMo Developer Hub frontend display static data, placeholders, or have non-functional buttons instead of connecting to the live backend at http://localhost:8000. This affects the Fine-Tune page (training log streaming), Inference page (model loading warnings), Checkpoints page (data fetching), and Settings page (button functionality). Users cannot see real training logs, load models for inference, manage checkpoints, or configure settings properly.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a training run completes on the Fine-Tune page THEN the system shows "No logs yet" instead of streaming logs from the WebSocket

1.2 WHEN the user clicks "Launch Training" on the Fine-Tune page THEN the system does not send a POST request to /nemo/finetune with the correct payload structure

1.3 WHEN the user views the Training Runs table on the Fine-Tune page THEN the system shows hardcoded status values instead of real status from the backend

1.4 WHEN the Inference page loads THEN the system displays "No ASR model loaded" and "No TTS model loaded" warning cards instead of fetching the model list from the backend

1.5 WHEN the Checkpoints page loads THEN the system does not fetch checkpoint data from GET /api/checkpoints

1.6 WHEN the user clicks the delete button on the Checkpoints page THEN the system does not send a DELETE request to /api/checkpoints/{checkpoint_id}

1.7 WHEN the user clicks "Download from NGC" on the Checkpoints page THEN the download dialog does not wire to POST /api/checkpoints/download

1.8 WHEN the Settings page loads THEN the system does not fetch settings from GET /api/settings to populate fields

1.9 WHEN the user modifies a field on the Settings page THEN the system does not send a PATCH request to /api/settings on field blur

1.10 WHEN the user clicks verify buttons on the Settings page THEN the system does not send POST requests to /api/settings/verify-api-key

1.11 WHEN the user enters a path on the Settings page THEN the system does not send POST requests to /api/settings/validate-path

### Expected Behavior (Correct)

2.1 WHEN a training run is active on the Fine-Tune page THEN the system SHALL connect to WebSocket ws://localhost:8000/ws/jobs/{jobId} and stream every log line into the Terminal component with auto-scroll

2.2 WHEN the user clicks "Launch Training" on the Fine-Tune page THEN the system SHALL send POST /nemo/finetune with payload: {job_id: uuid(), model_name, dataset_path, output_dir: "/checkpoints/" + run_name, hyperparams: {learning_rate, max_steps: 1000, batch_size, num_gpus}}

2.3 WHEN the user views the Training Runs table on the Fine-Tune page THEN the system SHALL display real status values from the backend training run shape: {job_id, status: "queued"|"running"|"completed"|"failed", step, total_steps, current_loss, elapsed_seconds}

2.4 WHEN the Inference page loads THEN the system SHALL call POST /api/system/list-models and display a dropdown to select ASR and TTS models, or show "No models found — download from Checkpoints page" if the list is empty

2.5 WHEN the Checkpoints page loads THEN the system SHALL call GET /api/checkpoints and display the checkpoint list with shape: {success: true, data: [{name, path, size_bytes, modified_at}]}

2.6 WHEN the user clicks the delete button on the Checkpoints page THEN the system SHALL show a confirmation dialog and send DELETE /api/checkpoints/{checkpoint_id}, then refresh the list

2.7 WHEN the user clicks "Download from NGC" on the Checkpoints page THEN the system SHALL wire the dialog to POST /api/checkpoints/download with the NGC model ID

2.8 WHEN the Settings page loads THEN the system SHALL call GET /api/settings and populate all form fields with the returned values

2.9 WHEN the user modifies a field on the Settings page THEN the system SHALL send PATCH /api/settings with {key, value} on field blur to persist to .env

2.10 WHEN the user clicks verify buttons (NGC/HuggingFace/W&B) on the Settings page THEN the system SHALL send POST /api/settings/verify-api-key with {service, api_key} and display the username or error message

2.11 WHEN the user enters a path on the Settings page THEN the system SHALL send POST /api/settings/validate-path with {path} and display validation results (exists, readable, writable, can_create)

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the user interacts with the Fine-Tune page form validation THEN the system SHALL CONTINUE TO validate run_name, base_model, task, gpus, max_epochs, batch_size, learning_rate, dataset manifests using Zod schema

3.2 WHEN the user clicks "Validate" on manifest fields on the Fine-Tune page THEN the system SHALL CONTINUE TO call the existing validateManifest API and display sample count and duration

3.3 WHEN the user views the Training Runs table on the Fine-Tune page THEN the system SHALL CONTINUE TO display status indicators with correct colors (green for running/done, red for failed, yellow for stopped)

3.4 WHEN the user interacts with the Inference page ASR panel THEN the system SHALL CONTINUE TO support file drag-and-drop, file selection, transcription with beam_width/language/punctuation options, and result display with copy/download buttons

3.5 WHEN the user interacts with the Inference page TTS panel THEN the system SHALL CONTINUE TO support text input with character count, synthesis with speed/pitch options, and audio playback with download

3.6 WHEN the user views the Checkpoints page THEN the system SHALL CONTINUE TO display checkpoints in a grid layout with file type badges (.nemo vs other formats) and formatted file sizes

3.7 WHEN the user enables compare mode on the Checkpoints page THEN the system SHALL CONTINUE TO allow selecting 2 checkpoints and display architecture diff, hyperparameters diff, and metrics diff

3.8 WHEN the user views the Settings page THEN the system SHALL CONTINUE TO display API keys as password fields, toggle switches for boolean settings, and number inputs for max_concurrent_jobs

3.9 WHEN the user modifies settings on the Settings page THEN the system SHALL CONTINUE TO show loading states (saving/verifying spinners) and display validation results with color-coded messages

3.10 WHEN any page encounters an error THEN the system SHALL CONTINUE TO display toast notifications with error messages

3.11 WHEN the user navigates between pages THEN the system SHALL CONTINUE TO maintain the existing routing structure and page layouts
