# NeMo Pages Backend Wiring Bugfix Design

## Overview

Four pages in the NeMo Developer Hub frontend (Fine-Tune, Inference, Checkpoints, Settings) display static data, placeholders, or have non-functional buttons instead of connecting to the live backend at http://localhost:8000. The root cause is incomplete API integration: missing API calls, incorrect WebSocket URLs, and placeholder data in hooks/stores. The fix involves wiring each page to the correct backend endpoints, implementing WebSocket connections for training logs, and replacing mock data with real API responses.

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when pages load or users interact with buttons, but no backend API calls are made
- **Property (P)**: The desired behavior - pages should fetch real data from backend endpoints and display live information
- **Preservation**: Existing form validation, UI interactions, and component rendering that must remain unchanged by the fix
- **useTraining hook**: The hook in `nemo-ui/frontend/src/hooks/useTraining.ts` that manages training run state and WebSocket connections
- **useModels hook**: The hook in `nemo-ui/frontend/src/hooks/useModels.ts` that manages model loading state
- **trainingApi**: The API client in `nemo-ui/frontend/src/api/training.ts` that communicates with backend training endpoints
- **apiClient**: The configured Axios instance in `nemo-ui/frontend/src/api/client.ts` with base URL http://localhost:8000/api
- **WebSocket URL**: The WebSocket base URL ws://localhost:8000/ws for real-time log streaming

## Bug Details

### Bug Condition

The bug manifests when users load any of the four affected pages or interact with buttons that should trigger backend operations. The frontend components are either not calling backend APIs, using incorrect endpoint URLs, or displaying hardcoded placeholder data instead of fetching real data.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type PageLoadEvent OR ButtonClickEvent
  OUTPUT: boolean
  
  RETURN (input.page IN ['FineTune', 'Inference', 'Checkpoints', 'Settings'])
         AND (noAPICallMade(input) OR incorrectEndpointUsed(input) OR placeholderDataDisplayed(input))
         AND expectedBackendIntegrationMissing(input)
END FUNCTION
```

### Examples

**Fine-Tune Page:**
- When training completes, logs show "No logs yet" instead of streaming from WebSocket ws://localhost:8000/ws/training/{runId}/logs
- Clicking "Launch Training" doesn't send POST /api/training/start with correct payload
- Training Runs table shows hardcoded status instead of fetching from GET /api/training/runs

**Inference Page:**
- Page loads showing "No ASR model loaded" warning instead of calling POST /api/system/list-models
- Model dropdowns are empty because loadedModels array is not populated from backend

**Checkpoints Page:**
- Page loads without calling GET /api/checkpoints to fetch checkpoint list
- Delete button doesn't send DELETE /api/checkpoints/{checkpoint_id}
- "Download from NGC" dialog doesn't wire to POST /api/checkpoints/download

**Settings Page:**
- Page loads without calling GET /api/settings to populate form fields
- Field blur events don't send PATCH /api/settings to persist changes
- Verify buttons don't send POST /api/settings/verify-api-key
- Path validation doesn't send POST /api/settings/validate-path

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Form validation using Zod schemas must continue to work exactly as before
- Manifest validation on Fine-Tune page must continue to call existing validateManifest API
- Training Runs table status indicators must continue to display with correct colors
- Inference page drag-and-drop, file selection, and result display must remain unchanged
- Checkpoints page grid layout, file type badges, and compare mode must remain unchanged
- Settings page password fields, toggle switches, and number inputs must remain unchanged
- Toast notifications for errors must continue to work
- Page routing and layouts must remain unchanged

**Scope:**
All UI interactions, form validation, and component rendering that do NOT involve fetching data from the backend should be completely unaffected by this fix. This includes:
- Client-side form validation
- UI state management (expand/collapse, show/hide)
- Component styling and animations
- Local state updates (before API calls)

## Hypothesized Root Cause

Based on the bug description and code analysis, the most likely issues are:

1. **Missing API Calls in useEffect Hooks**: Pages load but don't call backend APIs in useEffect hooks to fetch initial data
   - Fine-Tune page doesn't fetch training runs on mount
   - Inference page doesn't fetch loaded models on mount
   - Checkpoints page doesn't call getCheckpoints() on mount
   - Settings page doesn't call getSettings() on mount

2. **Incorrect WebSocket URL Construction**: The trainingApi.createLogStream() function uses incorrect WebSocket URL
   - Current: `${WS_URL}/api/training/ws/training/${runId}/logs`
   - Correct: `${WS_URL}/ws/training/${runId}/logs` (backend router has prefix `/api/training`)

3. **Missing Button Click Handlers**: Buttons are rendered but onClick handlers don't call backend APIs
   - Launch Training button doesn't call trainingApi.startRun()
   - Delete checkpoint button doesn't call deleteCheckpoint()
   - Verify API key buttons don't call verifyApiKey()

4. **Placeholder Data in Hooks**: Hooks return empty arrays or null instead of fetching from backend
   - useModels hook's loadedModels is empty because fetchLoadedModels() is not called
   - useTraining hook's runs array is empty because fetchRuns() is not called

## Correctness Properties

Property 1: Bug Condition - Backend Integration for All Pages

_For any_ page load or button click event where the bug condition holds (isBugCondition returns true), the fixed code SHALL make the correct backend API call, receive the response, update the component state, and display real data instead of placeholders.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 2.10, 2.11**

Property 2: Preservation - Existing UI Behavior

_For any_ user interaction that does NOT involve backend data fetching (form validation, UI state changes, component rendering), the fixed code SHALL produce exactly the same behavior as the original code, preserving all existing functionality for client-side interactions.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 3.11**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `nemo-ui/frontend/src/api/training.ts`

**Function**: `createLogStream`

**Specific Changes**:
1. **Fix WebSocket URL**: Change WebSocket URL construction to match backend router
   - Remove duplicate `/api/training` prefix since backend router already has it
   - Change from: `${WS_URL}/api/training/ws/training/${runId}/logs`
   - Change to: `${WS_URL}/ws/training/${runId}/logs`

**File**: `nemo-ui/frontend/src/pages/dashboard/FineTune.tsx`

**Component**: `FineTune`

**Specific Changes**:
1. **Add useEffect for Initial Data Fetch**: Call fetchRuns() on component mount to load training runs
2. **Wire Launch Training Button**: Ensure handleSubmit calls startRun() with correct payload structure
3. **Verify WebSocket Connection**: Ensure openLogStream() is called when viewing logs

**File**: `nemo-ui/frontend/src/pages/dashboard/Inference.tsx`

**Component**: `Inference`

**Specific Changes**:
1. **Add Model Fetching Logic**: Call a new API endpoint to list available models for ASR/TTS
   - Create new API function: `inferenceApi.listModels()` that calls POST /api/system/list-models
   - Update useModels hook to fetch loaded models on mount
2. **Update Warning Display Logic**: Show "No models found" only when API returns empty list, not by default
3. **Verify Model Dropdowns**: Ensure asrModels and ttsModels are populated from loadedModels

**File**: `nemo-ui/frontend/src/pages/dashboard/Checkpoints.tsx`

**Component**: `Checkpoints`

**Specific Changes**:
1. **Add useEffect for Initial Data Fetch**: Call loadCheckpoints() on component mount
   - loadCheckpoints() already exists and calls getCheckpoints() API
   - Ensure it's called in useEffect with empty dependency array
2. **Verify Delete Handler**: Ensure handleDelete() calls deleteCheckpoint() API
3. **Verify Download Handler**: Ensure handleDownload() calls downloadFromNGC() API
4. **Verify Compare Handler**: Ensure handleCompare() calls compareCheckpoints() API

**File**: `nemo-ui/frontend/src/pages/dashboard/Settings.tsx`

**Component**: `Settings`

**Specific Changes**:
1. **Add useEffect for Initial Data Fetch**: Call loadSettings() on component mount
   - loadSettings() already exists and calls getSettings() API
   - Ensure it's called in useEffect with empty dependency array
2. **Verify Field Blur Handlers**: Ensure onBlur calls handleUpdateSetting() which calls updateSetting() API
3. **Verify Verify Button Handlers**: Ensure onClick calls handleVerifyApiKey() which calls verifyApiKey() API
4. **Verify Path Validation**: Ensure onBlur on path fields calls handleValidatePath() which calls validatePath() API

**File**: `nemo-ui/frontend/src/hooks/useTraining.ts`

**Hook**: `useTraining`

**Specific Changes**:
1. **Verify Auto-Fetch**: Ensure useEffect calls fetchRuns() on mount (already exists, verify it's working)
2. **Verify WebSocket Connection**: Ensure openLogStream() creates WebSocket with correct URL

**File**: `nemo-ui/frontend/src/hooks/useModels.ts`

**Hook**: `useModels`

**Specific Changes**:
1. **Verify Auto-Fetch**: Ensure useEffect calls fetchLoadedModels() on mount (already exists, verify it's working)
2. **Add Error Handling**: Ensure API errors are caught and logged

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that load each page and interact with buttons, then assert that backend API calls are made. Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **Fine-Tune Page Load Test**: Load Fine-Tune page and assert GET /api/training/runs is called (will fail on unfixed code)
2. **Launch Training Test**: Click "Launch Training" and assert POST /api/training/start is called (will fail on unfixed code)
3. **WebSocket Connection Test**: View logs and assert WebSocket connection to ws://localhost:8000/ws/training/{runId}/logs is established (will fail on unfixed code)
4. **Inference Page Load Test**: Load Inference page and assert model list API is called (will fail on unfixed code)
5. **Checkpoints Page Load Test**: Load Checkpoints page and assert GET /api/checkpoints is called (will fail on unfixed code)
6. **Delete Checkpoint Test**: Click delete button and assert DELETE /api/checkpoints/{id} is called (will fail on unfixed code)
7. **Settings Page Load Test**: Load Settings page and assert GET /api/settings is called (will fail on unfixed code)
8. **Settings Update Test**: Modify field and blur, assert PATCH /api/settings is called (will fail on unfixed code)
9. **Verify API Key Test**: Click verify button and assert POST /api/settings/verify-api-key is called (will fail on unfixed code)

**Expected Counterexamples**:
- API calls are not made when pages load or buttons are clicked
- WebSocket connections use incorrect URLs
- Pages display placeholder data instead of real backend data
- Possible causes: missing useEffect hooks, incorrect API URLs, missing onClick handlers

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := handlePageLoadOrButtonClick_fixed(input)
  ASSERT expectedBehavior(result)
  ASSERT backendAPICallMade(result)
  ASSERT realDataDisplayed(result)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT handleUIInteraction_original(input) = handleUIInteraction_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for form validation and UI interactions, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Form Validation Preservation**: Verify Zod schema validation continues to work for all form fields
2. **Manifest Validation Preservation**: Verify validateManifest API continues to work on Fine-Tune page
3. **Status Indicator Preservation**: Verify training run status colors continue to display correctly
4. **Drag-and-Drop Preservation**: Verify file drag-and-drop continues to work on Inference page
5. **Grid Layout Preservation**: Verify checkpoint grid layout continues to render correctly
6. **Toggle Switch Preservation**: Verify toggle switches continue to work on Settings page
7. **Toast Notification Preservation**: Verify error toasts continue to display correctly

### Unit Tests

- Test each API client function (trainingApi, checkpointsApi, settingsApi, inferenceApi)
- Test WebSocket URL construction in trainingApi.createLogStream()
- Test useEffect hooks call API functions on mount
- Test button onClick handlers call correct API functions
- Test error handling for API failures

### Property-Based Tests

- Generate random page load events and verify correct API calls are made
- Generate random button click events and verify correct API calls are made
- Generate random form inputs and verify validation continues to work
- Generate random API responses and verify UI updates correctly

### Integration Tests

- Test full page load flow: mount component → fetch data → display data
- Test full button click flow: click button → call API → update state → re-render
- Test full WebSocket flow: open connection → receive messages → display logs → close connection
- Test error scenarios: API failures, network errors, invalid responses
