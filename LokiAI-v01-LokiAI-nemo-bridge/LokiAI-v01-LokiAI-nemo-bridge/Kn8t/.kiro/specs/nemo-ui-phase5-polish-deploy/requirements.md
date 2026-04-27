# Requirements Document

## Introduction

Phase 5 of the NeMo UI project delivers production-ready functionality by replacing all simulated behaviors with real backend integrations. This phase ensures that every UI component interacts with actual filesystem operations, external API calls, and backend services. The system must achieve zero dead buttons, complete type safety, full test coverage for critical paths, and pass a comprehensive 12-point smoke test before deployment.

## Glossary

- **NeMo_UI**: The web-based user interface for managing NVIDIA NeMo framework operations
- **Backend_API**: The FastAPI-based REST API server that handles all business logic
- **Frontend**: The React TypeScript application that provides the user interface
- **Checkpoint_Manager**: The backend service responsible for managing .nemo and .ckpt model files
- **Settings_Service**: The backend service that persists and validates application configuration
- **NGC**: NVIDIA GPU Cloud, the external service for downloading pre-trained models
- **System_Terminal**: The UI component that executes system commands via backend API
- **Docker_Container**: The containerized deployment unit for frontend or backend services
- **Smoke_Test**: The automated verification suite that validates all critical functionality
- **Dead_Button**: A UI button that does not trigger any backend action or produces fake data
- **Health_Check**: An endpoint that reports the operational status of a service
- **Log_Parser**: The backend service that processes and streams NeMo training logs
- **NeMo_Curator**: The data curation tool integrated into the NeMo UI workflow
- **DataDesigner**: The data preparation tool integrated into the NeMo UI workflow
- **Nginx_Proxy**: The reverse proxy server that routes requests to backend services
- **Environment_File**: The .env file that stores persistent configuration settings
- **API_Key_Verification**: The process of validating external service credentials by making real API calls
- **Filesystem_Scan**: The operation that reads actual directory contents from disk
- **Progress_Stream**: Real-time updates sent from backend to frontend during long operations
- **Multi_Stage_Build**: Docker build process that separates build and runtime dependencies

## Requirements

### Requirement 1: Checkpoint Filesystem Discovery

**User Story:** As a user, I want to see all available model checkpoints from the actual filesystem, so that I can work with real model files.

#### Acceptance Criteria

1. WHEN the checkpoints page loads, THE Checkpoint_Manager SHALL scan the /checkpoints directory for .nemo and .ckpt files
2. THE Checkpoint_Manager SHALL return file metadata including name, size, modification date, and full path
3. THE Frontend SHALL display each discovered checkpoint as a card in the UI
4. IF the /checkpoints directory does not exist, THEN THE Checkpoint_Manager SHALL create it and return an empty list
5. THE Checkpoint_Manager SHALL NOT return simulated or hardcoded checkpoint data

### Requirement 2: Checkpoint Deletion

**User Story:** As a user, I want to delete unwanted checkpoints, so that I can free up disk space and manage my models.

#### Acceptance Criteria

1. WHEN a user clicks the delete button on a checkpoint card, THE Frontend SHALL display a confirmation dialog
2. WHEN the user confirms deletion, THE Frontend SHALL send a DELETE request to the Backend_API
3. THE Checkpoint_Manager SHALL remove the physical file from the filesystem
4. WHEN the file is successfully deleted, THE Backend_API SHALL return a success response
5. THE Frontend SHALL remove the checkpoint card from the UI immediately after receiving success response
6. IF the file deletion fails, THEN THE Backend_API SHALL return an error message and THE Frontend SHALL display it to the user

### Requirement 3: NGC Model Download

**User Story:** As a user, I want to download pre-trained models from NGC, so that I can use them for training or inference.

#### Acceptance Criteria

1. WHEN a user initiates an NGC download with a valid model identifier, THE Backend_API SHALL authenticate using the NGC_API_KEY from settings
2. THE Backend_API SHALL stream download progress updates to the Frontend via websocket or SSE
3. THE Progress_Stream SHALL include bytes downloaded, total size, and percentage complete
4. WHEN the download completes, THE Checkpoint_Manager SHALL save the file to the /checkpoints directory
5. THE Frontend SHALL refresh the checkpoints list to display the newly downloaded file
6. IF the NGC_API_KEY is invalid or missing, THEN THE Backend_API SHALL return an authentication error
7. IF the download fails, THEN THE Backend_API SHALL return a descriptive error message

### Requirement 4: Checkpoint Comparison

**User Story:** As a user, I want to compare two checkpoints, so that I can understand differences in model architecture or performance.

#### Acceptance Criteria

1. WHEN a user selects two checkpoints for comparison, THE Frontend SHALL send both checkpoint paths to the Backend_API
2. THE Checkpoint_Manager SHALL load metadata from both checkpoint files
3. THE Backend_API SHALL return comparable attributes including model architecture, hyperparameters, and training metrics
4. THE Frontend SHALL display the comparison in a side-by-side view
5. IF a checkpoint file cannot be read, THEN THE Backend_API SHALL return an error indicating which file failed

### Requirement 5: Settings Persistence

**User Story:** As a developer, I want all settings changes to persist to the .env file, so that configuration survives application restarts.

#### Acceptance Criteria

1. WHEN a user toggles any setting in the UI, THE Frontend SHALL send a PATCH request to /api/settings
2. THE Settings_Service SHALL update the corresponding value in the Environment_File
3. THE Settings_Service SHALL validate the new value before persisting
4. WHEN the update succeeds, THE Backend_API SHALL return the updated settings object
5. THE Frontend SHALL update the UI to reflect the persisted value
6. WHEN the application restarts, THE Settings_Service SHALL load all settings from the Environment_File
7. IF the Environment_File does not exist, THEN THE Settings_Service SHALL create it with default values

### Requirement 6: API Key Verification

**User Story:** As a user, I want to verify my API keys, so that I know they are valid before attempting operations.

#### Acceptance Criteria

1. WHEN a user clicks the Verify button for NGC API key, THE Backend_API SHALL make a real authentication request to NGC API
2. WHEN a user clicks the Verify button for HuggingFace token, THE Backend_API SHALL make a real request to HuggingFace API to retrieve the username
3. WHEN a user clicks the Verify button for Weights & Biases key, THE Backend_API SHALL make a real authentication request to W&B API
4. THE Backend_API SHALL return the verification result including success status and username or error message
5. THE Frontend SHALL display the verification result to the user
6. IF the API key is invalid, THEN THE Backend_API SHALL return the specific error message from the external service
7. THE API_Key_Verification SHALL NOT use simulated or cached responses

### Requirement 7: Path Validation

**User Story:** As a user, I want to validate filesystem paths in settings, so that I know the paths exist and are accessible.

#### Acceptance Criteria

1. WHEN a user enters a path in the settings form, THE Frontend SHALL send a validation request to the Backend_API
2. THE Settings_Service SHALL check if the path exists on the filesystem
3. THE Settings_Service SHALL verify the application has read/write permissions for the path
4. THE Backend_API SHALL return validation status including exists, readable, and writable flags
5. THE Frontend SHALL display validation feedback to the user
6. IF the path does not exist, THEN THE Backend_API SHALL indicate whether the path could be created

### Requirement 8: System Terminal Status Command

**User Story:** As a user, I want to check system status, so that I can monitor the health of NeMo services.

#### Acceptance Criteria

1. WHEN a user executes the status command in System_Terminal, THE Frontend SHALL send a POST request to /api/system/status
2. THE Backend_API SHALL collect real system metrics including CPU usage, memory usage, and disk space
3. THE Backend_API SHALL check the status of all NeMo services
4. THE Backend_API SHALL return a JSON response with all collected metrics
5. THE Frontend SHALL display the status information in the terminal output
6. THE System_Terminal SHALL NOT display simulated or hardcoded status data

### Requirement 9: System Terminal GPU Command

**User Story:** As a user, I want to view GPU information, so that I can verify GPU availability and utilization.

#### Acceptance Criteria

1. WHEN a user executes the gpu command in System_Terminal, THE Frontend SHALL send a POST request to /api/system/gpu
2. THE Backend_API SHALL execute nvidia-smi or equivalent to gather real GPU data
3. THE Backend_API SHALL return GPU information including model, memory, utilization, and temperature
4. THE Frontend SHALL display the GPU information in the terminal output
5. IF no GPUs are available, THEN THE Backend_API SHALL return a message indicating no GPUs detected

### Requirement 10: System Terminal List Models Command

**User Story:** As a user, I want to list available models, so that I can see what models are ready for use.

#### Acceptance Criteria

1. WHEN a user executes the list-models command in System_Terminal, THE Frontend SHALL send a POST request to /api/system/list-models
2. THE Backend_API SHALL scan the /checkpoints directory for model files
3. THE Backend_API SHALL return a list of model names with metadata
4. THE Frontend SHALL display the model list in the terminal output

### Requirement 11: System Terminal Version Command

**User Story:** As a user, I want to check the NeMo version, so that I can verify the installed framework version.

#### Acceptance Criteria

1. WHEN a user executes the version command in System_Terminal, THE Frontend SHALL send a POST request to /api/system/version
2. THE Backend_API SHALL retrieve the installed NeMo framework version
3. THE Backend_API SHALL return version information including NeMo, PyTorch, and CUDA versions
4. THE Frontend SHALL display the version information in the terminal output

### Requirement 12: NeMo Curator Integration

**User Story:** As a user, I want to trigger NeMo Curator jobs from the UI, so that I can prepare datasets for training.

#### Acceptance Criteria

1. WHEN a user initiates a curator job, THE Frontend SHALL send job parameters to the Backend_API
2. THE Backend_API SHALL execute the NeMo Curator command with provided parameters
3. THE Backend_API SHALL stream job output to the Frontend in real-time
4. THE Frontend SHALL display the streaming output in a job console
5. WHEN the job completes, THE Backend_API SHALL return the final status and any output files
6. IF the job fails, THEN THE Backend_API SHALL return the error output and exit code

### Requirement 13: DataDesigner Integration

**User Story:** As a user, I want to trigger DataDesigner jobs from the UI, so that I can design and prepare training data.

#### Acceptance Criteria

1. WHEN a user initiates a DataDesigner job, THE Frontend SHALL send job parameters to the Backend_API
2. THE Backend_API SHALL execute the DataDesigner command with provided parameters
3. THE Backend_API SHALL stream job output to the Frontend in real-time
4. THE Frontend SHALL display the streaming output in a job console
5. WHEN the job completes, THE Backend_API SHALL return the final status and any output files
6. IF the job fails, THEN THE Backend_API SHALL return the error output and exit code

### Requirement 14: Multi-Stage Docker Build

**User Story:** As a developer, I want optimized Docker images, so that deployment is fast and images are minimal.

#### Acceptance Criteria

1. THE Frontend Dockerfile SHALL use a multi-stage build with separate build and runtime stages
2. THE Backend Dockerfile SHALL use a multi-stage build with separate dependency and runtime stages
3. THE build stage SHALL install all build dependencies and compile assets
4. THE runtime stage SHALL copy only necessary artifacts from the build stage
5. THE runtime stage SHALL use a minimal base image
6. THE Docker_Container SHALL start successfully with the multi-stage build

### Requirement 15: Nginx Reverse Proxy Configuration

**User Story:** As a developer, I want a reverse proxy, so that frontend and backend are accessible through a single port.

#### Acceptance Criteria

1. THE Nginx_Proxy SHALL route requests to /api/* to the Backend_API container
2. THE Nginx_Proxy SHALL route all other requests to the Frontend container
3. THE Nginx_Proxy SHALL serve static frontend assets with appropriate caching headers
4. THE Nginx_Proxy SHALL proxy websocket connections for real-time features
5. THE docker-compose configuration SHALL define the Nginx_Proxy service with proper networking

### Requirement 16: Health Check Endpoints

**User Story:** As a developer, I want health check endpoints, so that orchestration tools can monitor service health.

#### Acceptance Criteria

1. THE Backend_API SHALL expose a /health endpoint that returns 200 when healthy
2. THE Health_Check endpoint SHALL verify database connectivity if applicable
3. THE Health_Check endpoint SHALL verify filesystem access to critical directories
4. THE docker-compose configuration SHALL define healthcheck directives for all services
5. WHEN a service is unhealthy, THE Docker_Container SHALL restart automatically

### Requirement 17: Backend Service Tests

**User Story:** As a developer, I want comprehensive tests for critical services, so that I can catch bugs before deployment.

#### Acceptance Criteria

1. THE test suite SHALL include pytest tests for Checkpoint_Manager operations
2. THE test suite SHALL include pytest tests for Log_Parser functionality
3. THE test suite SHALL include pytest tests for Settings_Service operations
4. THE test suite SHALL achieve at least 80% code coverage for tested services
5. ALL tests SHALL use real filesystem operations with temporary directories
6. ALL tests SHALL pass when executed with pytest -v
7. THE tests SHALL NOT rely on external services or network connectivity

### Requirement 18: TypeScript Type Safety

**User Story:** As a developer, I want zero TypeScript errors, so that the frontend code is type-safe and maintainable.

#### Acceptance Criteria

1. WHEN npm run tsc --noEmit is executed, THE TypeScript compiler SHALL report zero errors
2. ALL React components SHALL have proper type definitions for props
3. ALL API response types SHALL be defined in TypeScript interfaces
4. ALL event handlers SHALL have proper type annotations
5. THE tsconfig.json SHALL enforce strict type checking

### Requirement 19: Smoke Test Automation

**User Story:** As a developer, I want an automated smoke test, so that I can verify all critical functionality before release.

#### Acceptance Criteria

1. THE Smoke_Test SHALL verify docker-compose up --build starts all services with green healthchecks
2. THE Smoke_Test SHALL verify /docs endpoint returns complete Swagger documentation
3. THE Smoke_Test SHALL verify checkpoints page lists real files from filesystem
4. THE Smoke_Test SHALL verify checkpoint deletion removes file from disk and UI
5. THE Smoke_Test SHALL verify NGC pull creates real file in /checkpoints directory
6. THE Smoke_Test SHALL verify settings toggle sends PATCH request and persists change
7. THE Smoke_Test SHALL verify HuggingFace token verification returns real username or error
8. THE Smoke_Test SHALL verify system terminal status command returns real JSON
9. THE Smoke_Test SHALL verify system terminal gpu command returns real GPU data
10. THE Smoke_Test SHALL verify npm run tsc --noEmit produces zero errors
11. THE Smoke_Test SHALL verify pytest backend/tests/ -v passes all tests
12. THE Smoke_Test SHALL verify zero dead buttons exist in the application
13. ALL 12 smoke test checks MUST pass without manual intervention

### Requirement 20: Zero Dead Buttons Policy

**User Story:** As a user, I want every button to perform a real action, so that the UI is fully functional and trustworthy.

#### Acceptance Criteria

1. THE Frontend SHALL NOT contain any buttons that produce simulated data
2. THE Frontend SHALL NOT contain any buttons that do not trigger backend API calls
3. WHEN a button is clicked, THE Frontend SHALL send a request to the Backend_API or perform a valid client-side action
4. THE Frontend SHALL display loading states during API requests
5. THE Frontend SHALL display error messages when API requests fail
6. ALL toggle switches SHALL persist state via PATCH requests to /api/settings

### Requirement 21: Log Parser Real-Time Streaming

**User Story:** As a user, I want to see training logs in real-time, so that I can monitor training progress as it happens.

#### Acceptance Criteria

1. WHEN a training job is running, THE Log_Parser SHALL read log files from the filesystem
2. THE Log_Parser SHALL parse NeMo log format to extract metrics and progress
3. THE Backend_API SHALL stream parsed log entries to the Frontend via websocket or SSE
4. THE Frontend SHALL display log entries in real-time as they arrive
5. THE Log_Parser SHALL handle log file rotation and continuation
6. IF the log file does not exist, THEN THE Backend_API SHALL return an appropriate error

### Requirement 22: Configuration Parser and Pretty Printer

**User Story:** As a developer, I want to parse and format configuration files, so that settings can be reliably loaded and saved.

#### Acceptance Criteria

1. WHEN the Environment_File is read, THE Settings_Service SHALL parse it into a Settings object
2. WHEN settings are updated, THE Settings_Service SHALL format the Settings object back into valid .env format
3. THE Settings_Service SHALL preserve comments and formatting where possible
4. FOR ALL valid Settings objects, parsing then printing then parsing SHALL produce an equivalent object
5. IF the Environment_File contains invalid syntax, THEN THE Settings_Service SHALL return a descriptive parse error

### Requirement 23: Docker Compose Orchestration

**User Story:** As a developer, I want a single command to start all services, so that deployment is simple and reproducible.

#### Acceptance Criteria

1. WHEN docker-compose up --build is executed, THE system SHALL build all Docker images
2. THE docker-compose configuration SHALL start Frontend, Backend_API, and Nginx_Proxy services
3. THE docker-compose configuration SHALL create necessary volumes for persistent data
4. THE docker-compose configuration SHALL configure networking between services
5. THE docker-compose configuration SHALL expose only the Nginx_Proxy port to the host
6. WHEN all services are healthy, THE system SHALL be accessible at http://localhost:8000

### Requirement 24: Error Handling and User Feedback

**User Story:** As a user, I want clear error messages, so that I can understand and resolve issues.

#### Acceptance Criteria

1. WHEN a Backend_API operation fails, THE Backend_API SHALL return a descriptive error message
2. THE Frontend SHALL display error messages to the user in a visible notification or dialog
3. THE error message SHALL include actionable information when possible
4. THE Backend_API SHALL log detailed error information for debugging
5. THE Frontend SHALL NOT display raw stack traces to end users

### Requirement 25: Production Readiness

**User Story:** As a developer, I want production-ready deployment artifacts, so that the application can be deployed to production environments.

#### Acceptance Criteria

1. THE Docker images SHALL use production-optimized settings
2. THE Frontend SHALL be built with production optimizations enabled
3. THE Backend_API SHALL use production ASGI server configuration
4. THE system SHALL include proper logging configuration for production
5. THE system SHALL include environment-based configuration for different deployment targets
6. ALL sensitive credentials SHALL be loaded from environment variables, not hardcoded
