# Frontend-Backend Connection Fix Design

## Overview

The NeMo Developer Hub frontend has four critical connection issues preventing real-time data display. This bugfix replaces incorrect WebSocket endpoints with proper polling and WebSocket connections to the backend API at http://localhost:8000. The fix ensures GPU monitoring, system health metrics, and job activity display correctly while preserving all existing UI components and state management.

## Glossary

- **Bug_Condition (C)**: The condition that triggers connection failures - when frontend attempts to fetch data using incorrect endpoints or protocols
- **Property (P)**: The desired behavior when data is requested - successful connection to correct backend endpoints with proper data display
- **Preservation**: Existing UI components (GPUCard, ErrorBoundary), state management (useGPUStore), and layout structure that must remain unchanged
- **useGPUStream**: The hook in `nemo-ui/frontend/src/hooks/useGPUStream.ts` that currently attempts WebSocket connection to `/ws/gpu` (incorrect)
- **Overview**: The page component in `nemo-ui/frontend/src/pages/dashboard/Overview.tsx` that displays GPU cards and placeholder sections
- **useGPUStore**: The Zustand store in `nemo-ui/frontend/src/store/useGPUStore.ts` that manages GPU state with throttling (500ms) and debouncing (50ms)
- **Polling**: HTTP POST requests repeated at regular intervals (5s for GPU, 10s for system status)
- **SystemStatus**: Backend model with cpu_percent, memory_percent, disk_percent, and services dictionary
- **GPUInfo**: Backend model with index, name, memory_total_mb, memory_used_mb, memory_free_mb, utilization_percent, temperature_c

## Bug Details

### Bug Condition

The bug manifests when the frontend attempts to fetch real-time data from the backend. The system uses incorrect endpoints or protocols, resulting in 404 errors for WebSocket connections and placeholder text display instead of real data.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type DataFetchRequest
  OUTPUT: boolean
  
  RETURN (input.endpoint == '/ws/gpu' AND input.protocol == 'WebSocket')
         OR (input.component == 'SystemHealth' AND input.dataSource == 'placeholder')
         OR (input.component == 'RecentActivity' AND input.dataSource == 'placeholder')
         OR (input.endpoint == '/api/system/status' AND NOT input.isPolling)
         OR (input.endpoint == '/ws/jobs/overview' AND NOT input.isConnected)
END FUNCTION
```

### Examples

- **GPU WebSocket 404**: Frontend calls `ws://localhost:8000/ws/gpu` → Backend returns 404 → UI shows "DISCONNECTED" status
- **System Health Placeholder**: Overview page renders System Health card → Displays "System health monitoring will be implemented in Phase 2" → No real data shown
- **Recent Activity Placeholder**: Overview page renders Recent Activity card → Displays "Activity logs will be implemented in Phase 2" → No real data shown
- **Missing Polling**: Frontend needs GPU data → No polling mechanism exists for `POST /api/system/gpu` → Data never updates

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- GPUCard component must continue to render with existing props (gpu, lastUpdated)
- ErrorBoundary wrapping of GPU cards must remain unchanged
- useGPUStore state management with throttling (500ms) and debouncing (50ms) must continue working
- Overview page grid layout and styling must remain unchanged
- Connection status indicator logic (green "LIVE" vs red "DISCONNECTED") must continue working
- Development mode warning banner must continue displaying when devMode is true
- Timer and WebSocket cleanup on component unmount must continue working

**Scope:**
All inputs that do NOT involve the four specific connection issues should be completely unaffected by this fix. This includes:
- GPU card rendering and display logic
- State management update mechanisms
- UI layout and styling
- Error boundary behavior
- Development mode detection

## Hypothesized Root Cause

Based on the bug description, the most likely issues are:

1. **Incorrect GPU Endpoint Protocol**: The `useGPUStream` hook uses WebSocket protocol for `/ws/gpu` endpoint, but the backend only provides `POST /api/system/gpu` for polling
   - Current: `useWebSocket({ url: '${WS_URL}/ws/gpu' })`
   - Backend reality: Only `@router.post("/api/system/gpu")` exists
   - No WebSocket endpoint at `/ws/gpu` in backend routers

2. **Placeholder Text Not Replaced**: The Overview component hardcodes placeholder text for System Health and Recent Activity sections
   - Current: `<p className="text-text-2 text-sm">System health monitoring will be implemented in Phase 2.</p>`
   - No data fetching logic exists for these sections

3. **Missing Polling Implementation**: No polling mechanism exists to call `POST /api/system/status` at regular intervals
   - Backend provides `@router.post("/api/system/status")` returning SystemStatus model
   - Frontend has no hook or service to poll this endpoint

4. **Missing WebSocket for Job Overview**: No WebSocket connection exists for job activity monitoring
   - Requirements specify `ws://localhost:8000/ws/jobs/overview` endpoint
   - Backend has `/ws/jobs/{job_id}` but no `/ws/jobs/overview` endpoint (may need backend implementation)

## Correctness Properties

Property 1: Bug Condition - Correct Backend Connections

_For any_ data fetch request where the bug condition holds (incorrect endpoint or missing connection), the fixed code SHALL establish correct connections using polling for GPU/system status (POST /api/system/gpu every 5s, POST /api/system/status every 10s) and WebSocket for job activity (ws://localhost:8000/ws/jobs/overview), displaying real data with proper LIVE/DISCONNECTED indicators.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8**

Property 2: Preservation - UI Components and State Management

_For any_ UI rendering or state update that does NOT involve the four connection issues, the fixed code SHALL produce exactly the same behavior as the original code, preserving GPUCard rendering, ErrorBoundary wrapping, useGPUStore throttling/debouncing, grid layout, connection indicators, and cleanup logic.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File 1**: `nemo-ui/frontend/src/hooks/useGPUStream.ts`

**Function**: `useGPUStream`

**Specific Changes**:
1. **Replace WebSocket with Polling**: Remove `useWebSocket` hook call and replace with polling logic using `setInterval`
   - Create polling interval that calls `POST /api/system/gpu` every 5 seconds
   - Use fetch API with POST method to call endpoint
   - Parse response and map backend GPUInfo model to frontend GPUStats model
   - Update connection status to 'connected' on success, 'disconnected' on failure

2. **Add Cleanup Logic**: Ensure interval is cleared on unmount or when enabled changes to false

3. **Map Backend to Frontend Models**: Transform GPUInfo (backend) to GPUStats (frontend)
   - `index` → `id`
   - `memory_used_mb / 1024` → `vram_used_gb`
   - `memory_total_mb / 1024` → `vram_total_gb`
   - `utilization_percent` → `utilization_pct`
   - Calculate `vram_used_pct` from memory values
   - Add `dev_mode: false` (real data)

**File 2**: `nemo-ui/frontend/src/pages/dashboard/Overview.tsx`

**Component**: `Overview`

**Specific Changes**:
1. **Add System Health Hook**: Create and call `useSystemHealth` hook to poll `POST /api/system/status` every 10 seconds

2. **Add Recent Activity Hook**: Create and call `useJobActivity` hook to connect to `ws://localhost:8000/ws/jobs/overview` WebSocket

3. **Replace System Health Placeholder**: Replace placeholder `<p>` tag with real data display
   - Show CPU%, memory used/total GB, disk%, NeMo service status
   - Use data from `useSystemHealth` hook

4. **Replace Recent Activity Placeholder**: Replace placeholder `<p>` tag with real event list
   - Show timestamp + event_type + payload summary for each event
   - Use data from `useJobActivity` hook
   - Fallback to last 5 health check timestamps if WebSocket fails

5. **Update Connection Indicator Logic**: Ensure "LIVE" shows green when GPU data successfully arrives, "DISCONNECTED" shows red when fetch fails

**File 3**: `nemo-ui/frontend/src/hooks/useSystemHealth.ts` (NEW)

**Function**: `useSystemHealth`

**Specific Changes**:
1. **Create Polling Hook**: Implement hook that polls `POST /api/system/status` every 10 seconds
   - Return state with cpu_percent, memory_percent, disk_percent, services
   - Handle loading and error states
   - Cleanup interval on unmount

**File 4**: `nemo-ui/frontend/src/hooks/useJobActivity.ts` (NEW)

**Function**: `useJobActivity`

**Specific Changes**:
1. **Create WebSocket Hook**: Implement hook that connects to `ws://localhost:8000/ws/jobs/overview`
   - Return array of recent job events (timestamp, event_type, payload)
   - Handle connection status
   - Fallback to health check timestamps if connection fails
   - Cleanup WebSocket on unmount

**File 5**: `nemo-ui/frontend/src/types/api.ts`

**Specific Changes**:
1. **Add SystemStatus Interface**: Define interface matching backend SystemStatus model
   ```typescript
   export interface SystemStatus {
     cpu_percent: number;
     memory_percent: number;
     disk_percent: number;
     services: Record<string, boolean>;
   }
   ```

2. **Add JobEvent Interface**: Define interface for job activity events
   ```typescript
   export interface JobEvent {
     timestamp: number;
     event_type: string;
     payload: any;
   }
   ```

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the connection bugs on unfixed code, then verify the fix works correctly and preserves existing UI behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bugs BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that attempt to connect to the incorrect endpoints and observe failures. Run these tests on the UNFIXED code to confirm 404 errors and placeholder text display.

**Test Cases**:
1. **GPU WebSocket 404 Test**: Attempt WebSocket connection to `/ws/gpu` → Expect 404 error (will fail on unfixed code)
2. **System Health Placeholder Test**: Render Overview component → Assert placeholder text exists (will fail on unfixed code)
3. **Recent Activity Placeholder Test**: Render Overview component → Assert placeholder text exists (will fail on unfixed code)
4. **Missing Polling Test**: Monitor network requests for 10 seconds → Assert no POST to `/api/system/gpu` or `/api/system/status` (will fail on unfixed code)

**Expected Counterexamples**:
- WebSocket connection to `/ws/gpu` returns 404 Not Found
- System Health card displays "Phase 2 placeholder" text
- Recent Activity card displays "Phase 2 placeholder" text
- No polling requests are made to backend endpoints
- Possible causes: incorrect endpoint paths, missing polling implementation, hardcoded placeholder text

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL request WHERE isBugCondition(request) DO
  result := handleDataFetch_fixed(request)
  ASSERT expectedBehavior(result)
  ASSERT result.usesCorrectEndpoint == true
  ASSERT result.displaysRealData == true
  ASSERT result.connectionStatus IN ['connected', 'disconnected']
  ASSERT result.noPlaceholderText == true
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT renderUI_original(input) = renderUI_fixed(input)
  ASSERT stateManagement_original(input) = stateManagement_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that UI behavior is unchanged for all non-connection-related interactions

**Test Plan**: Observe behavior on UNFIXED code first for GPU card rendering, state updates, and layout, then write property-based tests capturing that behavior.

**Test Cases**:
1. **GPU Card Rendering Preservation**: Observe that GPUCard renders correctly with mock data on unfixed code, then verify this continues after fix
2. **State Management Preservation**: Observe that useGPUStore throttling and debouncing work correctly on unfixed code, then verify this continues after fix
3. **Layout Preservation**: Observe that grid layout and styling render correctly on unfixed code, then verify this continues after fix
4. **Error Boundary Preservation**: Observe that ErrorBoundary wraps GPU cards correctly on unfixed code, then verify this continues after fix

### Unit Tests

- Test polling logic in useGPUStream with mocked fetch responses
- Test data transformation from backend GPUInfo to frontend GPUStats
- Test connection status updates (connected/disconnected) based on fetch success/failure
- Test System Health data display with mocked SystemStatus data
- Test Recent Activity WebSocket connection and event handling
- Test fallback behavior when WebSocket connection fails
- Test cleanup of intervals and WebSocket connections on unmount

### Property-Based Tests

- Generate random GPUInfo responses and verify correct transformation to GPUStats
- Generate random SystemStatus responses and verify correct display formatting
- Generate random job events and verify correct display in Recent Activity
- Test that all UI components render correctly across many random data scenarios
- Test that state management throttling/debouncing works correctly across many update patterns

### Integration Tests

- Test full Overview page with real backend connections (requires backend running)
- Test GPU polling updates every 5 seconds with real data
- Test System Health polling updates every 10 seconds with real data
- Test Recent Activity WebSocket receives and displays job events
- Test connection status indicators update correctly based on backend availability
- Test cleanup when navigating away from Overview page
