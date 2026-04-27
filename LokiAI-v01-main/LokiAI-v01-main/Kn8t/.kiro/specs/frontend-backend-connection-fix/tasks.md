# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Incorrect Backend Connections
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the connection bugs exist
  - **Scoped PBT Approach**: Test the four specific connection issues (GPU WebSocket 404, System Health placeholder, Recent Activity placeholder, missing polling)
  - Test that GPU endpoint uses `/ws/gpu` WebSocket (incorrect) instead of polling `POST /api/system/gpu`
  - Test that System Health card displays placeholder text instead of real data
  - Test that Recent Activity card displays placeholder text instead of real data
  - Test that no polling requests are made to `POST /api/system/status` or `POST /api/system/gpu`
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bugs exist)
  - Document counterexamples found:
    - WebSocket connection to `/ws/gpu` returns 404 Not Found
    - System Health displays "Phase 2 placeholder" text
    - Recent Activity displays "Phase 2 placeholder" text
    - No polling requests detected in network traffic
  - Mark task complete when test is written, run, and failures are documented
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - UI Components and State Management
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for non-connection-related UI:
    - GPUCard component renders correctly with mock data
    - ErrorBoundary wraps GPU cards properly
    - useGPUStore throttling (500ms) and debouncing (50ms) work correctly
    - Grid layout and styling render correctly
    - Connection status indicator logic works (green "LIVE" vs red "DISCONNECTED")
    - Development mode warning banner displays when devMode is true
    - Timer and WebSocket cleanup on unmount works correctly
  - Write property-based tests capturing observed behavior patterns:
    - Test GPUCard rendering with various GPU data inputs
    - Test state management updates with various timing patterns
    - Test layout rendering with various viewport sizes
    - Test error boundary behavior with various error scenarios
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [x] 3. Fix for frontend-backend connection issues

  - [x] 3.1 Replace GPU WebSocket with polling in useGPUStream hook
    - Open `nemo-ui/frontend/src/hooks/useGPUStream.ts`
    - Remove `useWebSocket` hook call
    - Implement polling logic using `setInterval` to call `POST /api/system/gpu` every 5 seconds
    - Use fetch API with POST method to call endpoint
    - Parse response and map backend GPUInfo model to frontend GPUStats model:
      - `index` → `id`
      - `memory_used_mb / 1024` → `vram_used_gb`
      - `memory_total_mb / 1024` → `vram_total_gb`
      - `utilization_percent` → `utilization_pct`
      - Calculate `vram_used_pct` from memory values
      - Add `dev_mode: false` (real data)
    - Update connection status to 'connected' on success, 'disconnected' on failure
    - Add cleanup logic to clear interval on unmount or when enabled changes to false
    - _Bug_Condition: isBugCondition(input) where input.endpoint == '/ws/gpu' AND input.protocol == 'WebSocket'_
    - _Expected_Behavior: Polling POST /api/system/gpu every 5s with proper data display_
    - _Preservation: GPUCard rendering, ErrorBoundary wrapping, useGPUStore state management must remain unchanged_
    - _Requirements: 1.1, 1.2, 2.1, 2.2, 2.3, 3.1, 3.3, 3.4, 3.5_

  - [x] 3.2 Create useSystemHealth hook for system status polling
    - Create new file `nemo-ui/frontend/src/hooks/useSystemHealth.ts`
    - Implement hook that polls `POST /api/system/status` every 10 seconds
    - Return state with cpu_percent, memory_percent, disk_percent, services
    - Handle loading and error states
    - Cleanup interval on unmount
    - _Bug_Condition: isBugCondition(input) where input.component == 'SystemHealth' AND input.dataSource == 'placeholder'_
    - _Expected_Behavior: Polling POST /api/system/status every 10s with real data display_
    - _Preservation: Existing hooks and state management patterns must remain unchanged_
    - _Requirements: 1.3, 1.6, 2.4, 2.5, 3.4_

  - [x] 3.3 Create useJobActivity hook for job events WebSocket
    - Create new file `nemo-ui/frontend/src/hooks/useJobActivity.ts`
    - Implement hook that connects to `ws://localhost:8000/ws/jobs/overview`
    - Return array of recent job events (timestamp, event_type, payload)
    - Handle connection status
    - Fallback to health check timestamps if connection fails
    - Cleanup WebSocket on unmount
    - _Bug_Condition: isBugCondition(input) where input.component == 'RecentActivity' AND input.dataSource == 'placeholder'_
    - _Expected_Behavior: WebSocket connection to ws://localhost:8000/ws/jobs/overview with event display_
    - _Preservation: Existing WebSocket cleanup patterns must remain unchanged_
    - _Requirements: 1.4, 1.7, 2.6, 2.7, 3.4_

  - [x] 3.4 Add type definitions for SystemStatus and JobEvent
    - Open `nemo-ui/frontend/src/types/api.ts`
    - Add SystemStatus interface matching backend model:
      ```typescript
      export interface SystemStatus {
        cpu_percent: number;
        memory_percent: number;
        disk_percent: number;
        services: Record<string, boolean>;
      }
      ```
    - Add JobEvent interface for job activity events:
      ```typescript
      export interface JobEvent {
        timestamp: number;
        event_type: string;
        payload: any;
      }
      ```
    - _Bug_Condition: Missing type definitions for backend models_
    - _Expected_Behavior: Type-safe interfaces for SystemStatus and JobEvent_
    - _Preservation: Existing type definitions must remain unchanged_
    - _Requirements: 2.4, 2.6_

  - [x] 3.5 Wire Overview page to real data sources
    - Open `nemo-ui/frontend/src/pages/dashboard/Overview.tsx`
    - Import and call `useSystemHealth` hook
    - Import and call `useJobActivity` hook
    - Replace System Health placeholder `<p>` tag with real data display:
      - Show CPU%, memory used/total GB, disk%, NeMo service status
      - Use data from `useSystemHealth` hook
    - Replace Recent Activity placeholder `<p>` tag with real event list:
      - Show timestamp + event_type + payload summary for each event
      - Use data from `useJobActivity` hook
      - Fallback to last 5 health check timestamps if WebSocket fails
    - Ensure "LIVE" shows green when GPU data successfully arrives
    - Ensure "DISCONNECTED" shows red when fetch fails
    - _Bug_Condition: isBugCondition(input) where input.dataSource == 'placeholder'_
    - _Expected_Behavior: Real data display with no placeholder text_
    - _Preservation: Grid layout, styling, GPUCard components, ErrorBoundary wrapping must remain unchanged_
    - _Requirements: 1.2, 1.3, 1.4, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 3.1, 3.2, 3.6, 3.7_

  - [x] 3.6 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Correct Backend Connections
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bugs are fixed)
    - Verify GPU endpoint now polls `POST /api/system/gpu` every 5 seconds
    - Verify System Health displays real data from `POST /api/system/status`
    - Verify Recent Activity displays real events from WebSocket
    - Verify no placeholder text is displayed
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8_

  - [x] 3.7 Verify preservation tests still pass
    - **Property 2: Preservation** - UI Components and State Management
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm GPUCard rendering still works correctly
    - Confirm ErrorBoundary wrapping still works correctly
    - Confirm useGPUStore throttling/debouncing still works correctly
    - Confirm grid layout and styling still render correctly
    - Confirm connection status indicators still work correctly
    - Confirm development mode warning still displays correctly
    - Confirm cleanup logic still works correctly
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [x] 4. Checkpoint - Ensure all tests pass
  - Run all tests (bug condition exploration + preservation property tests)
  - Verify GPU polling works with real backend at http://localhost:8000
  - Verify System Health displays real metrics
  - Verify Recent Activity displays real job events
  - Verify no placeholder text is displayed anywhere
  - Verify all UI components and state management work correctly
  - Ask the user if questions arise
