# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - UI Components Display Placeholders/Hardcoded Data
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bugs exist
  - **Scoped PBT Approach**: Scope the property to concrete failing cases: Evaluate page placeholder, Models page hardcoded data, dead buttons, invalid /ws/gpu endpoint, LIVE indicator without health check
  - Test that Evaluate page displays "Coming in Phase 4" placeholder (from Bug Condition in design)
  - Test that Evaluate page does NOT call POST /api/system/version, POST /api/system/status, POST /api/system/gpu
  - Test that Inference page does NOT call POST /api/system/list-models
  - Test that "Validate" buttons do NOT call POST /api/settings/validate-path
  - Test that test files attempt to connect to /ws/gpu endpoint
  - Test that LIVE indicator does NOT call GET /health endpoint
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bugs exist)
  - Document counterexamples found to understand root cause
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.10, 1.11, 1.12, 1.13, 1.14, 1.15, 1.16_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Existing Working Pages Unchanged
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for working pages (Fine-Tune, Inference ASR/TTS, Checkpoints, Settings, Overview)
  - Observe that Fine-Tune page form validation, log streaming, and training run display work correctly
  - Observe that Inference page ASR/TTS inference with file upload, drag-and-drop, and result display work correctly
  - Observe that Checkpoints page data fetching, grid layout, and operations work correctly
  - Observe that Settings page settings fetching, persistence, API key verification, and path validation work correctly
  - Observe that Overview page GPU cards, system health metrics, and recent activity display work correctly
  - Observe that routing, error handling, validation, loading states, data tables, and button states work correctly
  - Write property-based tests capturing observed behavior patterns from Preservation Requirements
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 3.11_

- [ ] 3. Fix UI wiring issues

  - [x] 3.1 Wire Evaluate page to backend
    - Remove construction barrier placeholder div with "Coming in Phase 4" text
    - Add state management for version info, system status, and GPU info
    - Implement useEffect hooks to fetch data from POST /api/system/version, POST /api/system/status, POST /api/system/gpu
    - Display version cards (NeMo/PyTorch/CUDA) in top row
    - Display GPU utilization bar with 5-second polling interval
    - Display system metrics (CPU%, memory, disk) in bottom section
    - Add "Run Benchmark" button that POSTs to /nemo/eval with {job_id, model_path, benchmarks}
    - Implement WebSocket connection to ws://localhost:8000/ws/jobs/{jobId} for benchmark results
    - _Bug_Condition: isBugCondition(input) where input.page == 'Evaluate' AND input.displays == 'placeholder_barrier'_
    - _Expected_Behavior: expectedBehavior(result) - Evaluate page displays real dashboard with API calls_
    - _Preservation: Preservation Requirements - existing pages unchanged_
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 2.3, 2.4_

  - [x] 3.2 Wire Models page to backend
    - Remove hardcoded model array (if exists)
    - Add state management for models list
    - Implement useEffect hook to fetch models from POST /api/system/list-models on mount
    - Display each model with name, size, type, and last modified timestamp
    - Add "Load for Inference" button per model with onClick handler
    - Add "Delete" button per model with confirmation dialog
    - Add empty state message "No models found" when models.length === 0
    - _Bug_Condition: isBugCondition(input) where input.page == 'Models' AND input.dataSource == 'hardcoded'_
    - _Expected_Behavior: expectedBehavior(result) - Models page fetches and displays real model list_
    - _Preservation: Preservation Requirements - existing Inference ASR/TTS functionality unchanged_
    - _Requirements: 1.5, 1.6, 1.7, 1.8, 1.9, 2.5, 2.6, 2.7, 2.8, 2.9_

  - [x] 3.3 Wire dead buttons across pages
    - Wire "Validate" buttons to call POST /api/settings/validate-path with {path} payload
    - Display validation results in UI after API response
    - Wire "Hide Logs" buttons to toggle local state (useState hook)
    - Update log panel visibility based on state
    - Wire navigation items to use router navigation (navigate('/path'))
    - Verify form submissions fire correct API endpoints
    - _Bug_Condition: isBugCondition(input) where input.action == 'button_click' AND input.apiCall == null_
    - _Expected_Behavior: expectedBehavior(result) - buttons trigger correct API calls or state changes_
    - _Preservation: Preservation Requirements - existing button functionality unchanged_
    - _Requirements: 1.10, 1.11, 1.12, 1.13, 2.10, 2.11, 2.12, 2.13_

  - [x] 3.4 Wire LIVE indicator to health check
    - Add state management for health status ('healthy' | 'unhealthy')
    - Implement useEffect hook to poll GET /health endpoint every 10 seconds
    - Update health status based on response (200 = 'healthy', otherwise 'unhealthy')
    - Update indicator color based on health status (green for healthy, red for unhealthy)
    - _Bug_Condition: isBugCondition(input) where input.indicator == 'LIVE' AND input.healthCheck == false_
    - _Expected_Behavior: expectedBehavior(result) - LIVE indicator reflects real backend health_
    - _Preservation: Preservation Requirements - existing Overview page functionality unchanged_
    - _Requirements: 1.14, 2.14_

  - [x] 3.5 Remove invalid /ws/gpu endpoint references
    - Remove all references to /ws/gpu endpoint from test files
    - Update files: Overview.bugfix.test.tsx, test-websocket-shutdown.py, test-performance.py, test-endpoints.py, status.py, monitor.py, dashboard.py
    - Remove WebSocket connection attempts to /ws/gpu
    - Remove test assertions checking /ws/gpu endpoint
    - Update tests to only check valid WebSocket endpoints like ws://localhost:8000/ws/jobs/{jobId}
    - _Bug_Condition: isBugCondition(input) where input.endpoint == '/ws/gpu' AND input.protocol == 'WebSocket'_
    - _Expected_Behavior: expectedBehavior(result) - no references to invalid /ws/gpu endpoint_
    - _Preservation: Preservation Requirements - existing valid WebSocket connections unchanged_
    - _Requirements: 1.15, 1.16, 2.15, 2.16_

  - [x] 3.6 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - UI Components Display Real Data
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bugs are fixed)
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 2.10, 2.11, 2.12, 2.13, 2.14, 2.15, 2.16_

  - [x] 3.7 Verify preservation tests still pass
    - **Property 2: Preservation** - Existing Working Pages Unchanged
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 3.11_

- [x] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.
