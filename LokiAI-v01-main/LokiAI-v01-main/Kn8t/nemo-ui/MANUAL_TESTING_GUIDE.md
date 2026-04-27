# Manual Testing Guide - Zero Dead Buttons Policy

**Date:** March 20, 2026  
**Task:** 24.2 Test all buttons manually  
**Purpose:** Verify all buttons trigger backend requests, show loading states, and display errors

---

## Prerequisites

1. Start all services: `docker-compose up --build`
2. Open browser to: `http://localhost:8000`
3. Open browser DevTools (F12)
4. Navigate to Network tab
5. Filter by "Fetch/XHR" to see API calls

---

## Testing Checklist

### 1. Checkpoints Page (`/checkpoints`)

#### Test 1.1: List Checkpoints
- [ ] Navigate to Checkpoints page
- [ ] **Expected Network Request:** `GET /api/checkpoints`
- [ ] **Expected Response:** Array of checkpoint metadata
- [ ] **Expected UI:** Checkpoint cards displayed
- [ ] **Loading State:** Spinner or skeleton during load
- [ ] **Error Handling:** Error message if request fails

#### Test 1.2: Delete Checkpoint
- [ ] Click "Delete" button on any checkpoint card
- [ ] **Expected UI:** Confirmation dialog appears
- [ ] Click "Delete" in confirmation dialog
- [ ] **Expected Network Request:** `DELETE /api/checkpoints/{checkpoint_id}`
- [ ] **Expected Response:** `{ success: true, message: "..." }`
- [ ] **Expected UI:** Card removed from list
- [ ] **Loading State:** "Deleting..." text on button
- [ ] **Error Handling:** Error message if deletion fails

#### Test 1.3: Download from NGC
- [ ] Click "📥 Download from NGC" button
- [ ] **Expected UI:** Download dialog opens
- [ ] Enter model ID: `nvidia/parakeet-tdt-1.1b`
- [ ] Click "Download" button
- [ ] **Expected Network Request:** EventSource to `/api/checkpoints/download?model_id=...`
- [ ] **Expected Response:** SSE stream with progress updates
- [ ] **Expected UI:** Progress bar updates in real-time
- [ ] **Loading State:** Progress percentage and speed displayed
- [ ] **Error Handling:** Authentication error if NGC key invalid
- [ ] **Completion:** New checkpoint appears in list

#### Test 1.4: Compare Checkpoints
- [ ] Click "🔍 Compare Mode" button
- [ ] **Expected UI:** Compare mode activated, selection counter appears
- [ ] Click "Compare" on two different checkpoints
- [ ] **Expected UI:** Both cards show "Selected" state
- [ ] Click "Compare Selected" button
- [ ] **Expected Network Request:** `POST /api/checkpoints/compare`
- [ ] **Expected Response:** Comparison object with diffs
- [ ] **Expected UI:** Comparison dialog with side-by-side view
- [ ] **Loading State:** "Comparing checkpoints..." spinner
- [ ] **Error Handling:** Error message if comparison fails

---

### 2. Settings Page (`/settings`)

#### Test 2.1: Load Settings
- [ ] Navigate to Settings page
- [ ] **Expected Network Request:** `GET /api/settings`
- [ ] **Expected Response:** Settings object from .env file
- [ ] **Expected UI:** Form populated with current settings
- [ ] **Loading State:** Spinner during initial load
- [ ] **Error Handling:** Error message if load fails

#### Test 2.2: Verify NGC API Key
- [ ] Enter NGC API key in input field
- [ ] Click "Verify" button next to NGC API Key
- [ ] **Expected Network Request:** `POST /api/settings/verify-api-key` with `{ service: "ngc", api_key: "..." }`
- [ ] **Expected Response:** `{ valid: true/false, username: "...", error_message: "..." }`
- [ ] **Expected UI:** Green checkmark with username OR red X with error
- [ ] **Loading State:** Spinner in Verify button
- [ ] **Error Handling:** Error message displayed inline

#### Test 2.3: Verify HuggingFace Token
- [ ] Enter HuggingFace token in input field
- [ ] Click "Verify" button next to HuggingFace Token
- [ ] **Expected Network Request:** `POST /api/settings/verify-api-key` with `{ service: "huggingface", api_key: "..." }`
- [ ] **Expected Response:** `{ valid: true/false, username: "...", error_message: "..." }`
- [ ] **Expected UI:** Green checkmark with username OR red X with error
- [ ] **Loading State:** Spinner in Verify button
- [ ] **Error Handling:** Error message displayed inline

#### Test 2.4: Verify W&B API Key
- [ ] Enter W&B API key in input field
- [ ] Click "Verify" button next to Weights & Biases API Key
- [ ] **Expected Network Request:** `POST /api/settings/verify-api-key` with `{ service: "wandb", api_key: "..." }`
- [ ] **Expected Response:** `{ valid: true/false, username: "...", error_message: "..." }`
- [ ] **Expected UI:** Green checkmark OR red X with error
- [ ] **Loading State:** Spinner in Verify button
- [ ] **Error Handling:** Error message displayed inline

#### Test 2.5: Update Checkpoint Directory
- [ ] Change checkpoint directory path
- [ ] Blur input field (click outside)
- [ ] **Expected Network Request 1:** `POST /api/settings/validate-path` with `{ path: "..." }`
- [ ] **Expected Response 1:** `{ exists: true/false, readable: true/false, writable: true/false, ... }`
- [ ] **Expected UI:** Validation feedback (✓ Path exists, ✓ Readable, ✓ Writable)
- [ ] **Expected Network Request 2:** `PATCH /api/settings` with `{ key: "checkpoint_dir", value: "..." }`
- [ ] **Expected Response 2:** Updated settings object
- [ ] **Loading State:** None (debounced auto-save)
- [ ] **Error Handling:** Error message if path invalid

#### Test 2.6: Toggle Enable GPU
- [ ] Click "Enable GPU" toggle switch
- [ ] **Expected Network Request:** `PATCH /api/settings` with `{ key: "enable_gpu", value: true/false }`
- [ ] **Expected Response:** Updated settings object
- [ ] **Expected UI:** Toggle switch changes state immediately
- [ ] **Persistence:** Reload page and verify toggle state persists
- [ ] **Loading State:** None (immediate update)
- [ ] **Error Handling:** Error message if update fails

#### Test 2.7: Update Max Concurrent Jobs
- [ ] Change max concurrent jobs number
- [ ] Blur input field
- [ ] **Expected Network Request:** `PATCH /api/settings` with `{ key: "max_concurrent_jobs", value: N }`
- [ ] **Expected Response:** Updated settings object
- [ ] **Loading State:** None (debounced auto-save)
- [ ] **Error Handling:** Error message if update fails

---

### 3. Terminal Page (`/terminal`)

#### Test 3.1: Execute Status Command
- [ ] Navigate to Terminal page
- [ ] Type "status" in command input
- [ ] Click "Execute" button (or press Enter)
- [ ] **Expected Network Request:** `POST /api/system/status`
- [ ] **Expected Response:** `{ cpu_percent: N, memory_percent: N, disk_percent: N, services: {...} }`
- [ ] **Expected UI:** JSON output displayed in terminal
- [ ] **Loading State:** Spinner in Execute button
- [ ] **Error Handling:** Error output in terminal if command fails

#### Test 3.2: Execute GPU Command
- [ ] Type "gpu" in command input
- [ ] Click "Execute" button
- [ ] **Expected Network Request:** `POST /api/system/gpu`
- [ ] **Expected Response:** Array of GPU info objects
- [ ] **Expected UI:** JSON output with GPU details
- [ ] **Loading State:** Spinner in Execute button
- [ ] **Error Handling:** "No GPUs detected" if no GPUs available

#### Test 3.3: Execute List-Models Command
- [ ] Type "list-models" in command input
- [ ] Click "Execute" button
- [ ] **Expected Network Request:** `POST /api/system/list-models`
- [ ] **Expected Response:** Array of model info objects
- [ ] **Expected UI:** JSON output with model list
- [ ] **Loading State:** Spinner in Execute button
- [ ] **Error Handling:** Error output if command fails

#### Test 3.4: Execute Version Command
- [ ] Type "version" in command input
- [ ] Click "Execute" button
- [ ] **Expected Network Request:** `POST /api/system/version`
- [ ] **Expected Response:** `{ nemo_version: "...", pytorch_version: "...", cuda_version: "...", ... }`
- [ ] **Expected UI:** JSON output with version info
- [ ] **Loading State:** Spinner in Execute button
- [ ] **Error Handling:** Error output if command fails

---

### 4. Dashboard - Inference Page

#### Test 4.1: ASR Transcription
- [ ] Navigate to Dashboard → Inference
- [ ] Select an ASR model from dropdown
- [ ] Upload audio file (.wav, .mp3, or .flac)
- [ ] Click "Transcribe" button
- [ ] **Expected Network Request:** `POST /api/inference/asr` with FormData
- [ ] **Expected Response:** `{ transcript: "...", rtfx: N, latency_ms: N }`
- [ ] **Expected UI:** Transcript displayed with metrics
- [ ] **Loading State:** Spinner in Transcribe button
- [ ] **Error Handling:** Toast notification if transcription fails

#### Test 4.2: TTS Synthesis
- [ ] Select a TTS model from dropdown
- [ ] Enter text to synthesize
- [ ] Click "Synthesize" button
- [ ] **Expected Network Request:** `POST /api/inference/tts`
- [ ] **Expected Response:** Audio blob
- [ ] **Expected UI:** Audio player with synthesized audio
- [ ] **Loading State:** Spinner in Synthesize button
- [ ] **Error Handling:** Toast notification if synthesis fails

---

### 5. Dashboard - Fine-Tune Page

#### Test 5.1: Validate Training Manifest
- [ ] Navigate to Dashboard → Fine-Tune
- [ ] Enter training manifest path
- [ ] Click "Validate" button next to Training Manifest
- [ ] **Expected Network Request:** `POST /api/training/validate-manifest` with `{ path: "..." }`
- [ ] **Expected Response:** `{ valid: true/false, sample_count: N, sample_duration_total_hours: N, error: "..." }`
- [ ] **Expected UI:** Green checkmark with sample count OR red X with error
- [ ] **Loading State:** Spinner in Validate button
- [ ] **Error Handling:** Error message displayed inline

#### Test 5.2: Launch Training
- [ ] Fill out all required form fields
- [ ] Click "Launch Training" button
- [ ] **Expected Network Request:** `POST /api/training/start` with full training config
- [ ] **Expected Response:** `{ run_id: "...", status: "..." }`
- [ ] **Expected UI:** New training run appears in table
- [ ] **Loading State:** Spinner in Launch button
- [ ] **Error Handling:** Toast notification if launch fails

#### Test 5.3: View Training Logs
- [ ] Click "View Logs" button on a running training run
- [ ] **Expected Network Connection:** WebSocket to `/api/training/ws/training/{runId}/logs`
- [ ] **Expected Response:** Stream of log messages
- [ ] **Expected UI:** Terminal with real-time log output
- [ ] **Loading State:** None (immediate connection)
- [ ] **Error Handling:** Connection error message if WebSocket fails

#### Test 5.4: Stop Training
- [ ] Click "Stop" button on a running training run
- [ ] **Expected UI:** Confirmation dialog
- [ ] Confirm stop action
- [ ] **Expected Network Request:** `DELETE /api/training/runs/{runId}`
- [ ] **Expected Response:** `{ status: "stopped" }`
- [ ] **Expected UI:** Run status changes to "stopped"
- [ ] **Loading State:** Button disabled during request
- [ ] **Error Handling:** Toast notification if stop fails

---

### 6. Dashboard - Model Management

#### Test 6.1: Load Model
- [ ] Navigate to Dashboard → Models (or equivalent)
- [ ] Click "Load Model" button on an available model
- [ ] **Expected Network Request:** `POST /api/models/load` with model config
- [ ] **Expected Response:** `{ job_id: "...", status: "..." }`
- [ ] **Expected Polling:** `GET /api/models/load/{job_id}` every 2 seconds
- [ ] **Expected UI:** Load job card with progress
- [ ] **Loading State:** "Loading..." text on button
- [ ] **Error Handling:** Error message if load fails

#### Test 6.2: Unload Model
- [ ] Click "Unload" button on a loaded model
- [ ] **Expected Network Request:** `DELETE /api/models/{model_id}`
- [ ] **Expected Response:** Success status
- [ ] **Expected UI:** Model removed from loaded models list
- [ ] **Loading State:** "Unloading..." text on button
- [ ] **Error Handling:** Error message if unload fails

---

### 7. Landing Page

#### Test 7.1: External Links
- [ ] Click "Read the Docs" button
- [ ] **Expected Action:** Opens https://docs.nvidia.com/nemo-framework/ in new tab
- [ ] Click "Browse NGC" button
- [ ] **Expected Action:** Opens https://catalog.ngc.nvidia.com/models in new tab
- [ ] Click any model card
- [ ] **Expected Action:** Opens NGC model page in new tab
- [ ] Click footer links
- [ ] **Expected Action:** Opens respective external URLs

#### Test 7.2: Navigation
- [ ] Click "Launch NeMo" button
- [ ] **Expected Action:** Navigates to `/dashboard`
- [ ] Click "Get Started" button
- [ ] **Expected Action:** Navigates to `/dashboard`

---

## Network Tab Verification Checklist

For each button test above, verify in Network tab:

### Request Verification
- [ ] Request URL matches expected endpoint
- [ ] Request method matches (GET, POST, PATCH, DELETE)
- [ ] Request payload contains expected data
- [ ] Request headers include Content-Type

### Response Verification
- [ ] Response status code is 200 (success) or appropriate error code
- [ ] Response body contains expected data structure
- [ ] Response time is reasonable (< 5s for most operations)

### Loading State Verification
- [ ] Loading indicator appears immediately on button click
- [ ] Loading indicator disappears when response received
- [ ] Button is disabled during loading
- [ ] User cannot trigger duplicate requests

### Error Handling Verification
- [ ] 4xx errors display user-friendly messages
- [ ] 5xx errors display generic error messages
- [ ] Network errors display connection error messages
- [ ] Error messages are visible and readable
- [ ] Errors do not expose sensitive information

---

## Simulated Failure Testing

### Test Invalid API Key
- [ ] Enter invalid NGC API key in Settings
- [ ] Click "Verify" button
- [ ] **Expected:** Error message "Invalid API key" or similar
- [ ] **Expected:** No success state displayed

### Test Invalid Path
- [ ] Enter non-existent path in Checkpoint Directory
- [ ] Blur input field
- [ ] **Expected:** Validation shows "Path does not exist"
- [ ] **Expected:** Can create flag indicates if path can be created

### Test Network Failure
- [ ] Stop backend service: `docker-compose stop backend`
- [ ] Click any button that triggers API call
- [ ] **Expected:** Error message "Failed to connect" or similar
- [ ] **Expected:** Loading state clears after timeout
- [ ] Restart backend: `docker-compose start backend`

### Test Invalid Command
- [ ] Type "invalid-command" in Terminal
- [ ] Click "Execute"
- [ ] **Expected:** Error output in terminal
- [ ] **Expected:** No crash or blank screen

---

## Toggle Switch Persistence Testing

### Test Enable GPU Toggle
- [ ] Navigate to Settings page
- [ ] Note current state of "Enable GPU" toggle
- [ ] Click toggle to change state
- [ ] **Expected Network Request:** `PATCH /api/settings` with `{ key: "enable_gpu", value: true/false }`
- [ ] **Expected Response:** Updated settings object
- [ ] **Expected UI:** Toggle changes state immediately
- [ ] Reload page (F5)
- [ ] **Expected:** Toggle state persists (same as before reload)
- [ ] Check backend .env file
- [ ] **Expected:** `ENABLE_GPU=true` or `ENABLE_GPU=false` in file

---

## WebSocket Testing

### Test Job Execution Streaming
- [ ] Start a curator or datadesigner job
- [ ] **Expected Network Connection:** WebSocket upgrade to `/api/jobs/{jobId}`
- [ ] **Expected:** Real-time output appears in job console
- [ ] **Expected:** Output updates continuously during job execution
- [ ] Click "Cancel" button
- [ ] **Expected:** WebSocket connection closes
- [ ] **Expected:** Job terminates

### Test Training Log Streaming
- [ ] Start a training run
- [ ] Click "View Logs" button
- [ ] **Expected Network Connection:** WebSocket to `/api/training/ws/training/{runId}/logs`
- [ ] **Expected:** Real-time log lines appear in terminal
- [ ] **Expected:** Metrics update in training run table
- [ ] Click "Hide Logs" button
- [ ] **Expected:** WebSocket connection closes

---

## Performance Testing

### Test Loading States
- [ ] Click multiple buttons rapidly
- [ ] **Expected:** Each button shows loading state
- [ ] **Expected:** Buttons are disabled during loading
- [ ] **Expected:** No duplicate requests sent

### Test Concurrent Operations
- [ ] Start NGC download
- [ ] While downloading, navigate to Settings
- [ ] Update a setting
- [ ] **Expected:** Both operations complete successfully
- [ ] **Expected:** No interference between operations

---

## Accessibility Testing

### Test Keyboard Navigation
- [ ] Tab through all buttons
- [ ] **Expected:** Focus indicator visible on each button
- [ ] Press Enter on focused button
- [ ] **Expected:** Button action triggers

### Test Screen Reader
- [ ] Enable screen reader
- [ ] Navigate to each button
- [ ] **Expected:** Button purpose announced
- [ ] **Expected:** Loading states announced
- [ ] **Expected:** Error messages announced

---

## Test Results Template

```
Date: ___________
Tester: ___________

| Test ID | Component | Button | Network Request | Loading State | Error Handling | Result |
|---------|-----------|--------|-----------------|---------------|----------------|--------|
| 1.1 | Checkpoints | List | GET /api/checkpoints | ✅ | ✅ | PASS |
| 1.2 | Checkpoints | Delete | DELETE /api/checkpoints/{id} | ✅ | ✅ | PASS |
| 1.3 | Checkpoints | Download | SSE /api/checkpoints/download | ✅ | ✅ | PASS |
| 1.4 | Checkpoints | Compare | POST /api/checkpoints/compare | ✅ | ✅ | PASS |
| 2.1 | Settings | Load | GET /api/settings | ✅ | ✅ | PASS |
| 2.2 | Settings | Verify NGC | POST /api/settings/verify-api-key | ✅ | ✅ | PASS |
| 2.3 | Settings | Verify HF | POST /api/settings/verify-api-key | ✅ | ✅ | PASS |
| 2.4 | Settings | Verify W&B | POST /api/settings/verify-api-key | ✅ | ✅ | PASS |
| 2.5 | Settings | Update Path | PATCH /api/settings | ✅ | ✅ | PASS |
| 2.6 | Settings | Toggle GPU | PATCH /api/settings | ✅ | ✅ | PASS |
| 3.1 | Terminal | Status | POST /api/system/status | ✅ | ✅ | PASS |
| 3.2 | Terminal | GPU | POST /api/system/gpu | ✅ | ✅ | PASS |
| 3.3 | Terminal | List Models | POST /api/system/list-models | ✅ | ✅ | PASS |
| 3.4 | Terminal | Version | POST /api/system/version | ✅ | ✅ | PASS |
| 4.1 | Inference | Transcribe | POST /api/inference/asr | ✅ | ✅ | PASS |
| 4.2 | Inference | Synthesize | POST /api/inference/tts | ✅ | ✅ | PASS |
| 5.1 | Fine-Tune | Validate | POST /api/training/validate-manifest | ✅ | ✅ | PASS |
| 5.2 | Fine-Tune | Launch | POST /api/training/start | ✅ | ✅ | PASS |
| 5.3 | Fine-Tune | View Logs | WS /api/training/ws/... | ✅ | ✅ | PASS |
| 5.4 | Fine-Tune | Stop | DELETE /api/training/runs/{id} | ✅ | ✅ | PASS |
| 6.1 | Models | Load | POST /api/models/load | ✅ | ✅ | PASS |
| 6.2 | Models | Unload | DELETE /api/models/{id} | ✅ | ✅ | PASS |

**Overall Result:** PASS / FAIL
**Dead Buttons Found:** 0
**Notes:** ___________
```

---

## Common Issues and Troubleshooting

### Issue: Network request not appearing
- **Cause:** Button might be disabled or loading state not cleared
- **Solution:** Check button disabled state, verify loading state management

### Issue: Request sent but no response
- **Cause:** Backend service might be down or endpoint not implemented
- **Solution:** Check backend logs, verify service health

### Issue: Error message not displayed
- **Cause:** Error handling might not be implemented
- **Solution:** Check error state management in store and component

### Issue: Loading state stuck
- **Cause:** Loading state not cleared in finally block
- **Solution:** Verify finally block in API call

---

## Automated Testing Script

For automated verification, run:

```bash
# Start services
docker-compose up --build -d

# Wait for services to be healthy
sleep 10

# Run automated button tests (if implemented)
npm run test:buttons

# Check results
cat test-results/button-tests.json
```

---

## Sign-Off

**Code Audit:** ✅ Completed  
**Manual Testing:** ⏳ Pending  
**Network Verification:** ⏳ Pending  
**Error Handling:** ⏳ Pending  
**Loading States:** ⏳ Pending  

**Tester Signature:** ___________  
**Date:** ___________
