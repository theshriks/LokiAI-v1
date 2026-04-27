2# Implementation Plan: NeMo UI Phase 5 - Polish & Deploy

## Overview

This implementation plan transforms the NeMo UI from prototype to production by replacing all simulated behaviors with real backend integrations. The system uses Python FastAPI for the backend, React TypeScript for the frontend, and Docker Compose for orchestration. All 42 correctness properties will be validated through property-based testing with Hypothesis.

## Tasks

- [x] 1. Set up project structure and core backend services
  - Create backend directory structure with services, models, and tests
  - Set up FastAPI application with CORS and middleware
  - Configure logging and error handling infrastructure
  - Create Pydantic models for all API request/response types
  - Set up pytest with Hypothesis for property-based testing
  - _Requirements: 25.1, 25.2, 25.3, 25.4, 24.4_

- [ ] 2. Implement Checkpoint Manager Service
  - [x] 2.1 Create CheckpointManager class with filesystem scanning
    - Implement scan_checkpoints() to find .nemo and .ckpt files
    - Return CheckpointMetadata with name, size, path, modified_at
    - Create checkpoint directory if it doesn't exist
    - _Requirements: 1.1, 1.2, 1.3, 1.4_
  
  - [x] 2.2 Write property test for filesystem scan completeness
    - **Property 1: Filesystem Scan Completeness**
    - **Validates: Requirements 1.1, 1.2, 10.2**
  
  - [x] 2.3 Write property test for checkpoint metadata structure
    - **Property 3: Checkpoint Metadata Structure**
    - **Validates: Requirements 1.2**
  
  - [x] 2.4 Implement checkpoint deletion functionality
    - Implement delete_checkpoint() to remove files from disk
    - Raise FilesystemError if file doesn't exist or can't be deleted
    - _Requirements: 2.3, 2.4_
  
  - [x] 2.5 Write property test for checkpoint deletion
    - **Property 2: Checkpoint Deletion Removes File**
    - **Validates: Requirements 2.3, 2.4**
  
  - [x] 2.6 Implement NGC model download with progress streaming
    - Implement download_from_ngc() using httpx with streaming
    - Stream DownloadProgress updates via callback
    - Save downloaded file to checkpoint directory
    - Handle authentication errors and network failures
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.6, 3.7_
  
  - [x] 2.7 Write property tests for NGC download
    - **Property 12: Download Progress Streaming**
    - **Property 13: Download Completion Creates File**
    - **Property 14: Download Uses Configured API Key**
    - **Validates: Requirements 3.1, 3.2, 3.3, 3.4**
  
  - [x] 2.8 Implement checkpoint comparison functionality
    - Implement compare_checkpoints() to load and compare two files
    - Extract architecture, hyperparameters, and metrics
    - Return CheckpointComparison with diff information
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_
  
  - [x] 2.9 Write property test for checkpoint comparison
    - **Property 4: Comparison Loads Both Checkpoints**
    - **Validates: Requirements 4.2, 4.3**

- [x] 3. Implement Settings Service
  - [x] 3.1 Create SettingsService class with .env file operations
    - Implement load_settings() using python-dotenv
    - Implement save_settings() with atomic writes
    - Create .env file with defaults if it doesn't exist
    - _Requirements: 5.1, 5.2, 5.6, 5.7_
  
  - [x] 3.2 Write property test for settings round-trip preservation
    - **Property 5: Settings Round-Trip Preservation**
    - **Validates: Requirements 22.4**
  
  - [x] 3.3 Write property test for settings update persistence
    - **Property 6: Settings Update Persistence**
    - **Validates: Requirements 5.2, 5.6**
  
  - [x] 3.4 Implement path validation functionality
    - Implement validate_path() to check existence and permissions
    - Return PathValidation with exists, readable, writable, can_create flags
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_
  
  - [x] 3.5 Write property test for path validation structure
    - **Property 7: Path Validation Structure**
    - **Validates: Requirements 7.2, 7.3, 7.4**
  
  - [x] 3.6 Implement API key verification for NGC
    - Implement verify_api_key() for NGC with real API call
    - Make authentication request to NGC API
    - Return VerificationResult with valid flag and username or error
    - _Requirements: 6.1, 6.4, 6.6, 6.7_
  
  - [x] 3.7 Write property test for NGC verification
    - **Property 8: NGC Verification Makes Real API Call**
    - **Validates: Requirements 6.1**
  
  - [x] 3.8 Implement API key verification for HuggingFace
    - Make real request to HuggingFace API to retrieve username
    - Return VerificationResult with username or error message
    - _Requirements: 6.2, 6.4, 6.6, 6.7_
  
  - [x] 3.9 Write property test for HuggingFace verification
    - **Property 9: HuggingFace Verification Makes Real API Call**
    - **Validates: Requirements 6.2**
  
  - [x] 3.10 Implement API key verification for Weights & Biases
    - Make real authentication request to W&B API
    - Return VerificationResult with valid flag and error if invalid
    - _Requirements: 6.3, 6.4, 6.6, 6.7_
  
  - [x] 3.11 Write property test for W&B verification
    - **Property 10: Weights & Biases Verification Makes Real API Call**
    - **Validates: Requirements 6.3**
  
  - [x] 3.12 Write property test for verification result structure
    - **Property 11: Verification Result Structure**
    - **Validates: Requirements 6.4**

- [x] 4. Implement System Command Service
  - [x] 4.1 Create SystemCommandService class with system metrics
    - Implement get_status() using psutil for CPU, memory, disk
    - Check status of all NeMo services
    - Return SystemStatus with all metrics
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.6_
  
  - [x] 4.2 Write property test for system status metrics
    - **Property 15: System Status Returns Required Metrics**
    - **Validates: Requirements 8.2, 8.3, 8.4**
  
  - [x] 4.3 Implement GPU information gathering
    - Implement get_gpu_info() using pynvml
    - Execute nvidia-smi as fallback if pynvml unavailable
    - Return list of GPUInfo with model, memory, utilization, temperature
    - Handle case when no GPUs are available
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_
  
  - [x] 4.4 Write property test for GPU command
    - **Property 16: GPU Command Returns GPU Information**
    - **Validates: Requirements 9.2, 9.3**
  
  - [x] 4.5 Implement model listing functionality
    - Implement list_models() to scan checkpoint directory
    - Return list of ModelInfo with name, path, size, type
    - _Requirements: 10.1, 10.2, 10.3, 10.4_
  
  - [x] 4.6 Write property test for list models command
    - **Property 18: List Models Scans Checkpoint Directory**
    - **Validates: Requirements 10.2, 10.3**
  
  - [x] 4.7 Implement version information retrieval
    - Implement get_version_info() to get NeMo, PyTorch, CUDA versions
    - Cache version info (immutable during runtime)
    - Return VersionInfo with all version strings
    - _Requirements: 11.1, 11.2, 11.3, 11.4_
  
  - [x] 4.8 Write property test for version command
    - **Property 17: Version Command Returns All Versions**
    - **Validates: Requirements 11.2, 11.3**

- [x] 5. Implement Job Execution Service
  - [x] 5.1 Create JobExecutionService class with async subprocess execution
    - Implement execute_curator_job() using asyncio.create_subprocess_exec
    - Stream stdout/stderr in real-time via callbacks
    - Capture exit codes and final output
    - Implement timeout handling and process cleanup
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6_
  
  - [x] 5.2 Write property tests for curator job execution
    - **Property 19: Job Execution Streams Output**
    - **Property 20: Job Completion Returns Status and Files**
    - **Property 21: Job Execution Uses Provided Parameters**
    - **Validates: Requirements 12.2, 12.3, 12.5**
  
  - [x] 5.3 Implement DataDesigner job execution
    - Implement execute_datadesigner_job() with same pattern as curator
    - Stream output, capture exit codes, handle timeouts
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6_
  
  - [x] 5.4 Write property tests for DataDesigner job execution
    - **Property 19: Job Execution Streams Output**
    - **Property 20: Job Completion Returns Status and Files**
    - **Property 21: Job Execution Uses Provided Parameters**
    - **Validates: Requirements 13.2, 13.3, 13.5**

- [x] 6. Implement Log Parser Service
  - [x] 6.1 Create LogParserService class with async file streaming
    - Implement stream_logs() using aiofiles for async I/O
    - Implement tail-like behavior for real-time streaming
    - Handle log rotation gracefully
    - _Requirements: 21.1, 21.3, 21.4, 21.5, 21.6_
  
  - [x] 6.2 Write property test for log parser filesystem reading
    - **Property 22: Log Parser Reads From Filesystem**
    - **Validates: Requirements 21.1**
  
  - [x] 6.3 Implement NeMo log format parsing
    - Implement parse_log_line() to extract timestamp, level, message, metrics
    - Return None for unparseable lines (skip silently)
    - _Requirements: 21.2_
  
  - [x] 6.4 Write property tests for log entry parsing
    - **Property 23: Log Entry Parsing Extracts Metrics**
    - **Property 24: Log Entries Stream in Real-Time**
    - **Validates: Requirements 21.2, 21.3**

- [x] 7. Implement FastAPI endpoints and error handling
  - [x] 7.1 Create checkpoint API endpoints
    - Implement GET /api/checkpoints to scan and return checkpoint list
    - Implement DELETE /api/checkpoints/{checkpoint_id} to delete file
    - Implement POST /api/checkpoints/download for NGC downloads with SSE
    - Implement POST /api/checkpoints/compare for checkpoint comparison
    - _Requirements: 1.1, 2.2, 3.1, 4.1_
  
  - [x] 7.2 Create settings API endpoints
    - Implement GET /api/settings to load from .env file
    - Implement PATCH /api/settings to update and persist settings
    - Implement POST /api/settings/validate-path for path validation
    - Implement POST /api/settings/verify-api-key for API key verification
    - _Requirements: 5.1, 5.2, 7.1, 6.1_
  
  - [x] 7.3 Create system command API endpoints
    - Implement POST /api/system/status for system metrics
    - Implement POST /api/system/gpu for GPU information
    - Implement POST /api/system/list-models for model listing
    - Implement POST /api/system/version for version information
    - _Requirements: 8.1, 9.1, 10.1, 11.1_
  
  - [x] 7.4 Create job execution API endpoints with WebSocket
    - Implement POST /api/jobs/curator with WebSocket streaming
    - Implement POST /api/jobs/datadesigner with WebSocket streaming
    - _Requirements: 12.1, 13.1_
  
  - [x] 7.5 Create health check endpoint
    - Implement GET /health with filesystem and service checks
    - Return 200 when healthy with check details
    - _Requirements: 16.1, 16.2, 16.3_
  
   - [x] 7.6 Write property test for health endpoint
    - **Property 35: Health Endpoint Returns 200 When Healthy**
    - **Property 36: Health Check Verifies Filesystem Access**
    - **Validates: Requirements 16.1, 16.3**
 
  - [x] 7.7 Implement custom exception classes and handlers
    - Create NeMoUIException base class and subclasses
    - Implement FastAPI exception handlers for consistent error responses
    - Log all errors with detailed information
    - _Requirements: 24.1, 24.4_
  
  - [x] 7.8 Write property tests for error handling
    - **Property 37: Failed Operations Return Descriptive Errors**
    - **Property 38: Errors Are Logged**
    - **Validates: Requirements 24.1, 24.4**

- [x] 8. Checkpoint - Backend services complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 9. Set up frontend project structure and TypeScript configuration
  - Create React TypeScript project with Vite
  - Configure tsconfig.json with strict mode enabled
  - Set up Zustand store structure with all slices
  - Create TypeScript interfaces mirroring backend Pydantic models
  - Set up API client with error interceptor
  - _Requirements: 18.1, 18.2, 18.3, 18.4, 18.5_

- [x] 10. Implement frontend API client and state management
  - [x] 10.1 Create API client functions for all endpoints
    - Implement checkpoint API calls (list, delete, download, compare)
    - Implement settings API calls (get, update, validate, verify)
    - Implement system command API calls (status, gpu, list-models, version)
    - Implement job execution WebSocket connections
    - Add error handling and loading state management
    - _Requirements: 20.3, 20.4, 20.5_
  
  - [x] 10.2 Write property test for API requests show loading states
    - **Property 26: API Requests Show Loading States**
    - **Validates: Requirements 20.4**
  
  - [x] 10.3 Write property test for failed requests display errors
    - **Property 27: Failed Requests Display Errors**
    - **Validates: Requirements 20.5, 24.2**
  
  - [x] 10.4 Create Zustand store with all state slices
    - Implement checkpoints state and actions
    - Implement settings state and actions
    - Implement terminal state and actions
    - Implement jobs state and actions
    - Implement UI state (loading, errors)
    - _Requirements: 20.3, 20.4, 20.5_

- [x] 11. Implement Checkpoints page components
  - [x] 11.1 Create CheckpointCard component
    - Display checkpoint metadata (name, size, date)
    - Add delete button that triggers confirmation dialog
    - Add compare button for multi-select mode
    - Call DELETE endpoint on confirmation
    - _Requirements: 1.3, 2.1, 2.2_
  
  - [x] 11.2 Write property tests for checkpoint card
    - **Property 29: Checkpoint Cards Display Metadata**
    - **Property 30: Delete Confirmation Before Removal**
    - **Validates: Requirements 1.3, 2.1**
  
  - [x] 11.3 Create CheckpointCardList component
    - Fetch and display all checkpoints on mount
    - Handle loading and error states
    - Refresh list after delete or download
    - _Requirements: 1.1, 1.3_
  
  - [x] 11.4 Create NGC Download Dialog component
    - Input for model identifier
    - Display progress bar with streaming updates
    - Show download speed and percentage
    - Handle authentication errors
    - _Requirements: 3.1, 3.2, 3.3, 3.6, 3.7_
  
  - [x] 11.5 Create Checkpoint Comparison Dialog component
    - Display side-by-side comparison of two checkpoints
    - Show architecture, hyperparameters, and metrics diffs
    - Handle comparison errors
    - _Requirements: 4.1, 4.3, 4.4, 4.5_

- [x] 12. Implement Settings page components
  - [x] 12.1 Create SettingsForm component
    - Controlled inputs for all settings fields
    - Auto-save on blur with debouncing
    - Real-time path validation
    - Display validation feedback
    - _Requirements: 5.1, 5.2, 5.5, 7.1, 7.5_
  
  - [x] 12.2 Write property test for toggle switches persist via API
    - **Property 28: Toggle Switches Persist Via API**
    - **Validates: Requirements 20.6**
  
  - [x] 12.3 Create API Key Verification buttons
    - Verify button for NGC API key
    - Verify button for HuggingFace token
    - Verify button for Weights & Biases key
    - Display verification results (username or error)
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 13. Implement Terminal page components
  - [x] 13.1 Create TerminalConsole component
    - Display command history and output
    - Syntax highlighting for JSON output
    - Scroll to bottom on new output
    - _Requirements: 8.5, 9.4, 10.4, 11.4_
  
  - [x] 13.2 Create CommandInput component
    - Input field with command history (up/down arrows)
    - Execute commands via POST to /api/system/{command}
    - Display structured JSON responses
    - Handle command errors
    - _Requirements: 8.1, 9.1, 10.1, 11.1_
  
  - [x] 13.3 Write property test for button clicks trigger actions
    - **Property 25: Button Clicks Trigger Actions**
    - **Validates: Requirements 20.3**

- [x] 14. Implement Jobs page components
  - [x] 14.1 Create JobConsole component
    - Display real-time streaming output via WebSocket
    - Show progress indicators
    - Cancel button to terminate job
    - Display final status and output files
    - _Requirements: 12.3, 12.4, 12.5, 13.3, 13.4, 13.5_
  
  - [x] 14.2 Create JobList component
    - Display active and completed jobs
    - Show job status and timestamps
    - Click to view job details in console
    - _Requirements: 12.1, 13.1_

- [x] 15. Implement error handling and user feedback components
  - [x] 15.1 Create ErrorNotification component
    - Display error messages in visible notification
    - Auto-dismiss after timeout
    - Manual dismiss button
    - _Requirements: 24.2, 24.3_
  
  - [x] 15.2 Write property test for frontend sanitizes error display
    - **Property 39: Frontend Sanitizes Error Display**
    - **Validates: Requirements 24.5**
  
  - [x] 15.3 Create LoadingSpinner component
    - Display during API requests
    - Overlay for full-page loading
    - Inline for component-level loading
    - _Requirements: 20.4_

- [x] 16. Checkpoint - Frontend components complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 17. Create Docker multi-stage builds
  - [x] 17.1 Create frontend Dockerfile with multi-stage build
    - Build stage: install dependencies and build production bundle
    - Runtime stage: serve with nginx alpine
    - Include health check directive
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5, 14.6_
  
  - [x] 17.2 Create backend Dockerfile with multi-stage build
    - Build stage: install build dependencies and Python packages
    - Runtime stage: copy packages and run with uvicorn
    - Include health check directive
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5, 14.6_
  
  - [x] 17.3 Create production-optimized Vite configuration
    - Enable minification with terser
    - Configure code splitting for vendor and state chunks
    - Drop console and debugger statements
    - _Requirements: 25.2_
  
  - [x] 17.4 Configure backend production settings
    - Set up CORS middleware
    - Add Gzip compression middleware
    - Configure production logging
    - Set uvicorn workers to 4
    - _Requirements: 25.3_

- [x] 18. Create Nginx reverse proxy configuration
  - [x] 18.1 Create nginx.conf with routing rules
    - Route /api/* to backend service
    - Route /ws/* to backend with WebSocket upgrade
    - Route /docs to backend Swagger
    - Route /* to frontend service
    - _Requirements: 15.1, 15.2, 15.4, 15.5_
  
  - [x] 18.2 Write property tests for nginx routing
    - **Property 31: API Routes Proxy to Backend**
    - **Property 32: Non-API Routes Proxy to Frontend**
    - **Property 33: WebSocket Connections Proxy Correctly**
    - **Validates: Requirements 15.1, 15.2, 15.4**
  
  - [x] 18.3 Configure static asset caching
    - Add cache-control headers for js, css, images
    - Set far-future expires for immutable assets
    - _Requirements: 15.3_
  
  - [x] 18.4 Write property test for static asset cache headers
    - **Property 34: Static Assets Include Cache Headers**
    - **Validates: Requirements 15.3**

- [x] 19. Create Docker Compose orchestration
  - [x] 19.1 Create docker-compose.yml with all services
    - Define backend service with volumes and health checks
    - Define frontend service with health checks
    - Define nginx service with port mapping and dependencies
    - Configure bridge network for service communication
    - _Requirements: 23.1, 23.2, 23.3, 23.4, 23.5, 23.6_
  
  - [x] 19.2 Configure service health checks and dependencies
    - Add health check directives for all services
    - Configure nginx to depend on backend and frontend health
    - Set restart policies to unless-stopped
    - _Requirements: 16.4, 16.5_
  
  - [x] 19.3 Create volume mounts for persistent data
    - Mount /checkpoints directory
    - Mount /logs directory
    - Mount .env file to backend
    - _Requirements: 23.3_

- [x] 20. Create environment configuration files
  - [x] 20.1 Create backend .env template
    - Add API key placeholders (NGC, HuggingFace, W&B)
    - Add path configuration (checkpoint_dir, log_dir)
    - Add server configuration (host, port, workers)
    - Add feature flags (enable_gpu, max_concurrent_jobs)
    - _Requirements: 25.6_
  
  - [x] 20.2 Create frontend .env template
    - Add VITE_API_BASE_URL
    - Add VITE_WS_BASE_URL
    - _Requirements: 25.6_
  
  - [x] 20.3 Write property tests for settings validation
    - **Property 40: Settings Validated Before Persistence**
    - **Property 41: Settings Update Returns Full Settings**
    - **Property 42: Comment Preservation in .env File**
    - **Validates: Requirements 5.3, 5.4, 22.3**

- [x] 21. Implement comprehensive backend test suite
  - [x] 21.1 Create pytest configuration and fixtures
    - Set up conftest.py with shared fixtures
    - Configure Hypothesis with minimum 100 iterations
    - Create temp directory fixtures for filesystem tests
    - Create temp .env file fixtures for settings tests
    - _Requirements: 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7_
  
  - [x] 21.2 Write unit tests for CheckpointManager
    - Test scan_empty_directory returns empty list
    - Test scan_with_checkpoints finds all files
    - Test delete_checkpoint_removes_file
    - Test delete_nonexistent_checkpoint_raises_error
    - Test comparison loads both files
    - _Requirements: 17.1, 17.5_
  
  - [x] 21.3 Write unit tests for SettingsService
    - Test load_settings parses .env correctly
    - Test save_settings persists to file
    - Test update_setting modifies and persists
    - Test validate_path checks existence and permissions
    - Test verify_api_key makes real external calls
    - _Requirements: 17.1, 17.5_
  
  - [x] 21.4 Write unit tests for LogParser
    - Test stream_logs reads from filesystem
    - Test parse_log_line extracts metrics
    - Test log rotation handling
    - _Requirements: 17.1, 17.2, 17.5_
  
  - [x] 21.5 Write API integration tests
    - Test GET /api/checkpoints returns list
    - Test DELETE /api/checkpoints/{id} removes file
    - Test PATCH /api/settings persists to .env
    - Test POST /api/system/status returns metrics
    - Test POST /api/settings/verify-api-key makes real call
    - _Requirements: 17.1, 17.5_
  
  - [x] 21.6 Verify test coverage meets 80% threshold
    - Run pytest with coverage report
    - Ensure CheckpointManager, SettingsService, LogParser meet 80%
    - _Requirements: 17.4_

- [x] 22. Verify TypeScript type safety
  - [x] 22.1 Run TypeScript compiler in strict mode
    - Execute npm run tsc --noEmit
    - Verify zero errors reported
    - _Requirements: 18.1, 18.5_
  
  - [x] 22.2 Fix any TypeScript errors found
    - Add proper type annotations for all props
    - Define interfaces for all API responses
    - Add type annotations for event handlers
    - _Requirements: 18.2, 18.3, 18.4_

- [-] 23. Create automated smoke test suite
  - [x] 23.1 Create smoke_test.py script
    - Check 1: docker-compose up --build starts all services
    - Check 2: /docs endpoint returns Swagger documentation
    - Check 3: Checkpoints page lists real files from filesystem
    - Check 4: Checkpoint deletion removes file from disk and UI
    - Check 5: NGC pull creates real file in /checkpoints directory (optional if NGC key available)
    - Check 6: Settings toggle sends PATCH request and persists change
    - Check 7: HuggingFace token verification returns real username or error
    - Check 8: System terminal status command returns real JSON
    - Check 9: System terminal gpu command returns real GPU data
    - Check 10: npm run tsc --noEmit produces zero errors
    - Check 11: pytest backend/tests/ -v passes all tests
    - Check 12: All services have green health checks
    - _Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 19.7, 19.8, 19.9, 19.10, 19.11, 19.12, 19.13_
  
  - [x] 23.2 Run smoke test and verify all checks pass
    - Execute python smoke_test.py
    - Verify all 12 checks pass without manual intervention
    - _Requirements: 19.13_

- [x] 24. Verify zero dead buttons policy
  - [x] 24.1 Audit all UI buttons for real actions
    - Verify every button triggers backend API call or valid client action
    - Verify no buttons produce simulated data
    - Verify all toggle switches persist via PATCH requests
    - _Requirements: 20.1, 20.2, 20.3, 20.6_
  
  - [x] 24.2 Test all buttons manually
    - Click each button and verify backend request in network tab
    - Verify loading states appear during requests
    - Verify error messages display on failures
    - _Requirements: 20.4, 20.5, 19.12_

- [x] 25. Final integration and deployment verification
  - [x] 25.1 Start all services with docker-compose
    - Run docker-compose up --build
    - Verify all services start and become healthy
    - Verify nginx accessible at http://localhost:8000
    - _Requirements: 23.1, 23.6_
  
  - [x] 25.2 Test end-to-end workflows
    - Test checkpoint discovery and deletion workflow
    - Test settings update and persistence workflow
    - Test API key verification workflow
    - Test system terminal commands workflow
    - _Requirements: 1.1, 2.2, 5.2, 6.1, 8.1_
  
  - [x] 25.3 Verify production readiness
    - Verify Docker images use production settings
    - Verify frontend built with production optimizations
    - Verify backend uses production ASGI configuration
    - Verify logging configured for production
    - Verify all credentials loaded from environment variables
    - _Requirements: 25.1, 25.2, 25.3, 25.4, 25.5, 25.6_

- [ ] 26. Final checkpoint - All tests pass and system is production-ready
  - Ensure all tests pass, ask the user if questions arise.


## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties using Hypothesis
- Unit tests validate specific examples and edge cases
- All backend services must achieve minimum 80% test coverage
- TypeScript must compile with zero errors in strict mode
- All 12 smoke test checks must pass before deployment
- Zero dead buttons policy: every button must trigger real backend action
- Settings must persist to .env file and survive application restarts
- All API key verifications must make real external API calls
