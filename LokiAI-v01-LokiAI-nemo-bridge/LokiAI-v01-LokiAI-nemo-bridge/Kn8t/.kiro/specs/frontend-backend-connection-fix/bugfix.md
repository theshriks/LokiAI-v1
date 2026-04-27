# Bugfix Requirements Document

## Introduction

The NeMo Developer Hub frontend is not properly connected to the backend API running at http://localhost:8000. Four critical connection issues prevent real-time data from displaying:

1. GPU endpoint uses incorrect WebSocket path `/ws/gpu` (returns 404) instead of polling `POST /api/system/gpu`
2. Overview page shows "DISCONNECTED" status instead of live GPU data
3. System Health card displays "Phase 2 placeholder" text instead of real system metrics
4. Recent Activity card displays "Phase 2 placeholder" text instead of live job events

These issues prevent users from monitoring GPU resources, system health, and job activity in real-time, rendering the dashboard non-functional despite a fully operational backend.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN the frontend attempts to connect to GPU data THEN the system calls `/ws/gpu` WebSocket endpoint which returns 404 error

1.2 WHEN the Overview page loads THEN the system displays "DISCONNECTED" status for GPU resources regardless of backend availability

1.3 WHEN the Overview page renders the System Health card THEN the system displays placeholder text "System health monitoring will be implemented in Phase 2" instead of real data

1.4 WHEN the Overview page renders the Recent Activity card THEN the system displays placeholder text "Activity logs will be implemented in Phase 2" instead of real data

1.5 WHEN GPU data fetch fails THEN the system shows "DISCONNECTED" without distinguishing between connection failure and missing data

1.6 WHEN system status data is needed THEN the system does not poll the `POST /api/system/status` endpoint

1.7 WHEN job activity data is needed THEN the system does not connect to the `ws://localhost:8000/ws/jobs/overview` WebSocket

### Expected Behavior (Correct)

2.1 WHEN the frontend needs GPU data THEN the system SHALL poll `POST /api/system/gpu` endpoint every 5 seconds using fetch

2.2 WHEN GPU data successfully arrives THEN the system SHALL display green "LIVE" indicator with GPU name, utilization %, memory used/total, and temperature

2.3 WHEN GPU data fetch actually fails THEN the system SHALL display red "DISCONNECTED" indicator

2.4 WHEN the System Health card renders THEN the system SHALL display real data from `POST /api/system/status` including CPU%, memory used/total GB, disk%, and NeMo service status

2.5 WHEN the System Health card is visible THEN the system SHALL poll `POST /api/system/status` every 10 seconds

2.6 WHEN the Recent Activity card renders THEN the system SHALL connect to WebSocket at `ws://localhost:8000/ws/jobs/overview` and display timestamp + event_type + payload summary for each event

2.7 WHEN the Recent Activity WebSocket fails THEN the system SHALL display last 5 health check timestamps instead of placeholder text

2.8 WHEN any data fetch succeeds THEN the system SHALL never display "Phase 2 placeholder" text

### Unchanged Behavior (Regression Prevention)

3.1 WHEN GPU data is displayed THEN the system SHALL CONTINUE TO use the existing GPUCard component for rendering

3.2 WHEN the Overview page layout renders THEN the system SHALL CONTINUE TO maintain the current grid structure and styling

3.3 WHEN connection status changes THEN the system SHALL CONTINUE TO update the useGPUStore state management

3.4 WHEN the page unmounts THEN the system SHALL CONTINUE TO cleanup timers and WebSocket connections properly

3.5 WHEN GPU data updates THEN the system SHALL CONTINUE TO use the existing debounce mechanism (50ms) for update throttling

3.6 WHEN development mode is active THEN the system SHALL CONTINUE TO display the development mode warning banner

3.7 WHEN error boundaries are present THEN the system SHALL CONTINUE TO wrap GPU cards with ErrorBoundary components
