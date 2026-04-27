# NeMo UI Final Wiring Audit Bugfix Design

## Overview

This bugfix addresses multiple UI wiring issues where the NeMo Developer Hub frontend displays placeholder content, uses hardcoded data, or attempts to connect to invalid endpoints instead of properly wiring to the live backend at http://localhost:8000. The fix involves removing placeholder barriers, replacing hardcoded data with real API calls, wiring dead buttons to their correct endpoints, and removing invalid WebSocket endpoint references. The approach is to systematically wire each disconnected component to its corresponding backend endpoint while preserving all existing functionality that already works correctly.

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when UI components display placeholders, use hardcoded data, or attempt invalid endpoint connections instead of calling real backend APIs
- **Property (P)**: The desired behavior when pages load or buttons are clicked - components should fetch real data from backend endpoints and display live information
- **Preservation**: Existing working pages (Fine-Tune, Inference, Checkpoints, Settings), routing structure, form validation, error handling, and styling that must remain unchanged by the fix
- **Evaluate Page**: The page at `nemo-ui/frontend/src/pages/dashboard/Evaluate.tsx` that currently shows a construction barrier placeholder
- **Models Page**: Refers to the model list functionality in the Inference page at `nemo-ui/frontend/src/pages/dashboard/Inference.tsx` that uses hardcoded model data
- **Overview Page**: The page at `nemo-ui/frontend/src/pages/dashboard/Overview.tsx` that displays GPU cards and system health
- **LIVE Indicator**: The connection status indicator on the Overview page that should reflect backend health status
- **/ws/gpu**: An invalid WebSocket endpoint that returns 404 errors and should be removed from test files

## Bug Details

### Bug Condition

The bug manifests when UI components are loaded or buttons are clicked but the frontend is not properly wired to backend endpoints. The components either display placeholder text, use hardcoded data, make calls to invalid endpoints, or fail to make any API calls at all.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type UIInteraction
  OUTPUT: boolean
  
  RETURN (input.page == 'Evaluate' AND input.displays == 'placeholder_barrier')
         OR (input.page == 'Models' AND input.dataSource == 'hardcoded')
         OR (input.action == 'button_click' AND input.apiCall == null)
         OR (input.endpoint == '/ws/gpu' AND input.protocol == 'WebSocket')
         OR (input.indicator == 'LIVE' AND input.healthCheck == false)
END FUNCTION
```

### Examples

- **Evaluate Page Placeholder**: User navigates to /evaluate → System displays "Coming in Phase 4" construction barrier → No dashboard or API calls made → Expected: Display evaluation dashboard with version cards, GPU utilization, and system metrics
- **Models Page Hardcoded Data**: Inference page loads → System displays 12 hardcoded models in sidebar → No call to POST /api/system/list-models → Expected: Fetch and display real model list from backend
- **Dead Validate Button**: User clicks "Validate" button on Settings page → No API call to POST /api/settings/validate-path → Expected: Send path validation request and display results
- **Invalid WebSocket Endpoint**: Test file runs → Attempts connection to ws://localhost:8000/ws/gpu → Backend returns 404 error → Expected: Remove all references to /ws/gpu endpoint
- **LIVE Indicator Not Checking Health**: Overview page displays LIVE indicator → Shows status without checking /health endpoint → Expected: Call /health and display green for 200 response, red otherwise

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Fine-Tune page form validation, training log streaming, and training run display must continue to work exactly as before
- Inference page ASR/TTS inference with file upload, drag-and-drop, and result display must remain unchanged
- Checkpoints page data fetching, grid layout, and delete/download/compare operations must remain unchanged
- Settings page settings fetching, persistence on blur, API key verification, and path validation must remain unchanged
- Overview page GPU cards, system health metrics display, and recent activity display must remain unchanged
- All existing routing, page layouts, error handling with toast notifications, client-side validation with Zod schemas, loading states with spinners, data table formatting, and button states must continue to work as currently implemented

**Scope:**
All inputs that do NOT involve the Evaluate page, Models page hardcoded data, dead buttons, /ws/gpu endpoint, or LIVE indicator health check should be completely unaffected by this fix. This includes:
- All working API calls on Fine-Tune, Inference, Checkpoints, and Settings pages
- All working WebSocket connections (e.g., ws://localhost:8000/ws/jobs/{jobId})
- All working form submissions and validations
- All working navigation and routing

## Hypothesized Root Cause

Based on the bug description, the most likely issues are:

1. **Placeholder Not Removed**: The Evaluate page component still contains the construction barrier JSX that was meant to be temporary
   - File: `nemo-ui/frontend/src/pages/dashboard/Evaluate.tsx`
   - The entire placeholder div needs to be replaced with a real dashboard implementation

2. **Hardcoded Model Data**: The Inference page uses a hardcoded array of models instead of calling the API
   - File: `nemo-ui/frontend/src/pages/dashboard/Inference.tsx`
   - Likely has a `const models = [...]` array that should be replaced with API call to POST /api/system/list-models

3. **Missing Button Handlers**: Buttons across pages have onClick handlers that don't make API calls
   - "Validate" buttons should call POST /api/settings/validate-path
   - "Hide Logs" buttons should toggle local state
   - Navigation items should use router navigation

4. **Invalid WebSocket Endpoint in Tests**: Test files reference /ws/gpu which doesn't exist in backend
   - Files: Test files in `nemo-ui/frontend/src/pages/dashboard/` and root-level Python test files
   - The /ws/gpu endpoint was likely removed or never implemented, but references remain

5. **LIVE Indicator Not Checking Health**: The Overview page displays a connection indicator but doesn't verify backend health
   - File: `nemo-ui/frontend/src/pages/dashboard/Overview.tsx`
   - The indicator should call GET /health endpoint to determine status

## Correctness Properties

Property 1: Bug Condition - UI Components Display Real Data

_For any_ UI interaction where a page loads or button is clicked and the bug condition holds (isBugCondition returns true), the fixed frontend SHALL make the appropriate API call to the backend, receive real data, and display it to the user instead of showing placeholders, hardcoded data, or making invalid endpoint calls.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 2.10, 2.11, 2.12, 2.13, 2.14, 2.15, 2.16**

Property 2: Preservation - Existing Working Pages Unchanged

_For any_ UI interaction that does NOT involve the Evaluate page, Models page hardcoded data, dead buttons, /ws/gpu endpoint, or LIVE indicator health check (isBugCondition returns false), the fixed frontend SHALL produce exactly the same behavior as the original frontend, preserving all existing functionality for Fine-Tune, Inference, Checkpoints, Settings pages, routing, error handling, validation, and styling.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 3.11**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `nemo-ui/frontend/src/pages/dashboard/Evaluate.tsx`

**Function**: `Evaluate` component

**Specific Changes**:
1. **Remove Placeholder Barrier**: Delete the entire construction barrier div with "Coming in Phase 4" text
   - Remove: `<div className="text-center py-20">...</div>` section

2. **Add System Information Fetching**: Implement useEffect hooks to fetch version, status, and GPU data
   - Add: `const [versionInfo, setVersionInfo] = useState<VersionInfo | null>(null)`
   - Add: `const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null)`
   - Add: `const [gpuInfo, setGPUInfo] = useState<GPUInfo[] | null>(null)`
   - Add: `useEffect(() => { fetchVersionInfo(); }, [])`
   - Add: `useEffect(() => { fetchSystemStatus(); }, [])`
   - Add: `useEffect(() => { const interval = setInterval(fetchGPUInfo, 5000); return () => clearInterval(interval); }, [])`

3. **Display Version Cards**: Render NeMo/PyTorch/CUDA version cards in top row
   - Add: Version card components displaying `versionInfo.nemo_version`, `versionInfo.pytorch_version`, `versionInfo.cuda_version`

4. **Display GPU Utilization**: Render GPU utilization bar with 5-second polling
   - Add: GPU utilization bar component using `gpuInfo` data

5. **Display System Metrics**: Render system metrics (CPU%, memory, disk) in bottom section
   - Add: System metrics component displaying `systemStatus.cpu_percent`, `systemStatus.memory_percent`, `systemStatus.disk_percent`

6. **Add Run Benchmark Button**: Implement button that POSTs to /nemo/eval
   - Add: "Run Benchmark" button with onClick handler
   - Add: Handler that calls `POST /nemo/eval` with `{job_id, model_path, benchmarks}` payload
   - Add: WebSocket connection to `ws://localhost:8000/ws/jobs/{jobId}` to display results

**File**: `nemo-ui/frontend/src/pages/dashboard/Inference.tsx`

**Function**: Model list rendering

**Specific Changes**:
1. **Remove Hardcoded Models**: Delete the hardcoded model array
   - Remove: `const models = [...]` array (if it exists)

2. **Fetch Real Models**: Call POST /api/system/list-models on component mount
   - Add: `const [models, setModels] = useState<ModelInfo[]>([])`
   - Add: `useEffect(() => { fetchModels(); }, [])`
   - Add: `const fetchModels = async () => { const data = await listModels(); setModels(data); }`

3. **Display Model Properties**: Ensure each model shows name, size, type, and last modified timestamp
   - Update: Model list rendering to display all properties from backend response

4. **Add Load for Inference Button**: Implement button per model that triggers model loading
   - Add: "Load for Inference" button with onClick handler per model
   - Add: Handler that calls model loading endpoint

5. **Add Delete Button**: Implement delete button with confirmation dialog per model
   - Add: "Delete" button with onClick handler per model
   - Add: Confirmation dialog before deletion

6. **Add Empty State**: Display "No models found" message when model list is empty
   - Add: Conditional rendering for `models.length === 0` case

**File**: `nemo-ui/frontend/src/pages/dashboard/Overview.tsx`

**Function**: LIVE indicator rendering

**Specific Changes**:
1. **Add Health Check**: Implement health endpoint polling for LIVE indicator
   - Add: `const [healthStatus, setHealthStatus] = useState<'healthy' | 'unhealthy'>('unhealthy')`
   - Add: `useEffect(() => { const interval = setInterval(checkHealth, 10000); return () => clearInterval(interval); }, [])`
   - Add: `const checkHealth = async () => { try { await getHealth(); setHealthStatus('healthy'); } catch { setHealthStatus('unhealthy'); } }`

2. **Update Indicator Color**: Change indicator color based on health check result
   - Update: `connectionIndicator.className` to use `healthStatus === 'healthy' ? 'bg-green' : 'bg-red'`

**Files**: Test files and Python scripts

**Specific Changes**:
1. **Remove /ws/gpu References**: Delete all references to the invalid WebSocket endpoint
   - Files to update: `nemo-ui/frontend/src/pages/dashboard/Overview.bugfix.test.tsx`, `nemo-ui/test-websocket-shutdown.py`, `nemo-ui/test-performance.py`, `nemo-ui/test-endpoints.py`, `nemo-ui/status.py`, `nemo-ui/monitor.py`, `nemo-ui/dashboard.py`
   - Remove: All WebSocket connection attempts to `/ws/gpu`
   - Remove: All test assertions checking `/ws/gpu` endpoint

2. **Update Test Expectations**: Update tests to expect valid endpoints only
   - Update: Test files to only check valid WebSocket endpoints like `ws://localhost:8000/ws/jobs/{jobId}`

**Files**: Button handlers across pages

**Specific Changes**:
1. **Wire Validate Buttons**: Connect "Validate" buttons to POST /api/settings/validate-path
   - Add: onClick handler that calls `validatePath(path)` API function
   - Add: Display validation results in UI

2. **Wire Hide Logs Buttons**: Connect "Hide Logs" buttons to local state toggle
   - Add: `const [logsVisible, setLogsVisible] = useState(true)`
   - Add: onClick handler that calls `setLogsVisible(!logsVisible)`

3. **Wire Navigation Items**: Ensure navigation items use router navigation
   - Update: onClick handlers to use `navigate('/path')` from react-router-dom

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bugs on unfixed code, then verify the fixes work correctly and preserve existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bugs BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that render each affected component and assert that real API calls are made and real data is displayed. Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **Evaluate Page Placeholder Test**: Render Evaluate page → Assert placeholder text "Coming in Phase 4" exists (will fail on unfixed code)
2. **Evaluate Page API Calls Test**: Render Evaluate page → Assert calls to POST /api/system/version, POST /api/system/status, POST /api/system/gpu are made (will fail on unfixed code)
3. **Models Page Hardcoded Data Test**: Render Inference page → Assert POST /api/system/list-models is called (will fail on unfixed code)
4. **Dead Button Test**: Click "Validate" button → Assert POST /api/settings/validate-path is called (will fail on unfixed code)
5. **Invalid WebSocket Test**: Run test files → Assert connection attempts to /ws/gpu endpoint (will fail on unfixed code)
6. **LIVE Indicator Health Check Test**: Render Overview page → Assert GET /health endpoint is called (will fail on unfixed code)

**Expected Counterexamples**:
- Evaluate page displays "Coming in Phase 4" placeholder text
- Evaluate page makes no API calls to version, status, or GPU endpoints
- Inference page does not call POST /api/system/list-models
- "Validate" buttons do not trigger API calls
- Test files attempt to connect to /ws/gpu and receive 404 errors
- LIVE indicator does not check /health endpoint
- Possible causes: placeholder not removed, hardcoded data not replaced, button handlers not wired, invalid endpoint references not removed, health check not implemented

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := renderComponent_fixed(input)
  ASSERT expectedBehavior(result)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT renderComponent_original(input) = renderComponent_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for working pages (Fine-Tune, Inference, Checkpoints, Settings), then write property-based tests capturing that behavior.

**Test Cases**:
1. **Fine-Tune Page Preservation**: Observe that Fine-Tune page works correctly on unfixed code, then write test to verify form validation, log streaming, and training run display continue after fix
2. **Inference Page Preservation**: Observe that Inference page ASR/TTS functionality works correctly on unfixed code, then write test to verify file upload, drag-and-drop, and result display continue after fix
3. **Checkpoints Page Preservation**: Observe that Checkpoints page works correctly on unfixed code, then write test to verify data fetching, grid layout, and operations continue after fix
4. **Settings Page Preservation**: Observe that Settings page works correctly on unfixed code, then write test to verify settings fetching, persistence, API key verification, and path validation continue after fix
5. **Routing Preservation**: Observe that routing works correctly on unfixed code, then write test to verify all routes continue to work after fix
6. **Error Handling Preservation**: Observe that error handling works correctly on unfixed code, then write test to verify toast notifications continue to display after fix

### Unit Tests

- Test Evaluate page renders dashboard with version cards, GPU utilization, and system metrics
- Test Evaluate page makes API calls to POST /api/system/version, POST /api/system/status, POST /api/system/gpu
- Test Inference page calls POST /api/system/list-models and displays real model data
- Test "Validate" buttons call POST /api/settings/validate-path with correct payload
- Test "Hide Logs" buttons toggle log panel visibility
- Test LIVE indicator calls GET /health and displays correct color based on response
- Test no references to /ws/gpu endpoint exist in test files

### Property-Based Tests

- Generate random page navigation sequences and verify correct API calls are made for each page
- Generate random button click sequences and verify correct API endpoints are called
- Generate random model lists and verify Inference page displays all models correctly
- Generate random system status data and verify Evaluate page displays all metrics correctly
- Generate random health check responses and verify LIVE indicator displays correct status

### Integration Tests

- Test full Evaluate page flow: navigate to page → fetch version/status/GPU data → display dashboard → click "Run Benchmark" → display results
- Test full Models page flow: navigate to Inference page → fetch model list → display models → click "Load for Inference" → load model
- Test full button flow: click "Validate" button → send API request → display validation results
- Test full health check flow: load Overview page → check /health endpoint → display LIVE indicator with correct color
