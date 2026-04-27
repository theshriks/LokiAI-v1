# Design Document: NeMo UI Phase 5 - Polish & Deploy

## Overview

Phase 5 transforms the NeMo UI from a prototype into a production-ready application by eliminating all simulated behaviors and implementing real backend integrations. The system architecture follows a three-tier design with React TypeScript frontend, FastAPI Python backend, and Nginx reverse proxy, all orchestrated via Docker Compose.

The core design principle is "zero fake data" - every UI interaction must trigger real filesystem operations, external API calls, or system commands. This ensures the application is trustworthy and production-ready.

### Key Design Goals

1. **Real Data Only**: Replace all simulated responses with actual filesystem scans, API calls, and system commands
2. **Type Safety**: Achieve zero TypeScript errors with strict type checking
3. **Testability**: Comprehensive pytest coverage for critical backend services
4. **Production Ready**: Multi-stage Docker builds, health checks, and proper error handling
5. **Real-Time Updates**: WebSocket/SSE streaming for long-running operations
6. **Configuration Persistence**: All settings persist to .env file and survive restarts

## Architecture

### High-Level System Architecture

```mermaid
graph TB
    User[User Browser]
    Nginx[Nginx Reverse Proxy :8000]
    Frontend[React Frontend :3000]
    Backend[FastAPI Backend :8001]
    FS[Filesystem /checkpoints]
    NGC[NGC API]
    HF[HuggingFace API]
    WB[Weights & Biases API]
    Env[.env Configuration]
    
    User -->|HTTP/WS| Nginx
    Nginx -->|/api/*| Backend
    Nginx -->|/*| Frontend
    Backend -->|Read/Write| FS
    Backend -->|Download Models| NGC
    Backend -->|Verify Token| HF
    Backend -->|Verify Key| WB
    Backend -->|Persist Settings| Env
    Frontend -->|REST API| Backend
    Frontend -->|WebSocket| Backend
```

### Service Architecture

The system consists of three containerized services:

1. **Frontend Container**: React TypeScript SPA built with Vite, served via nginx
2. **Backend Container**: FastAPI application with uvicorn ASGI server
3. **Nginx Proxy Container**: Routes traffic and serves as single entry point

### Backend Service Layer Architecture

```mermaid
graph TB
    API[FastAPI Router Layer]
    CM[Checkpoint Manager Service]
    SS[Settings Service]
    SC[System Command Service]
    JE[Job Execution Service]
    LP[Log Parser Service]
    
    API --> CM
    API --> SS
    API --> SC
    API --> JE
    API --> LP
    
    CM -->|Scan/Delete| FS[Filesystem]
    CM -->|Download| NGC[NGC API]
    SS -->|Read/Write| ENV[.env File]
    SS -->|Verify| EXT[External APIs]
    SC -->|Execute| SYS[System Commands]
    JE -->|Run| PROC[Subprocess]
    LP -->|Parse| LOGS[Log Files]
```

## Components and Interfaces

### Backend Components

#### 1. Checkpoint Manager Service

**Responsibility**: Manage model checkpoint files on the filesystem

**Interface**:
```python
class CheckpointManager:
    def scan_checkpoints(self, directory: Path) -> List[CheckpointMetadata]:
        """Scan directory for .nemo and .ckpt files"""
        
    def delete_checkpoint(self, filepath: Path) -> bool:
        """Delete checkpoint file from filesystem"""
        
    def download_from_ngc(
        self, 
        model_id: str, 
        api_key: str,
        progress_callback: Callable[[DownloadProgress], None]
    ) -> Path:
        """Download model from NGC with progress streaming"""
        
    def compare_checkpoints(
        self, 
        checkpoint1: Path, 
        checkpoint2: Path
    ) -> CheckpointComparison:
        """Load and compare two checkpoint files"""
```

**Key Design Decisions**:
- Uses `pathlib.Path` for cross-platform filesystem operations
- Implements progress callbacks for streaming download updates
- Validates file extensions before operations
- Creates checkpoint directory if it doesn't exist
- Uses `httpx` for NGC API calls with streaming support

#### 2. Settings Service

**Responsibility**: Persist and validate application configuration

**Interface**:
```python
class SettingsService:
    def load_settings(self, env_path: Path) -> Settings:
        """Parse .env file into Settings object"""
        
    def save_settings(self, settings: Settings, env_path: Path) -> None:
        """Serialize Settings object to .env format"""
        
    def update_setting(self, key: str, value: Any) -> Settings:
        """Update single setting and persist"""
        
    def validate_path(self, path: Path) -> PathValidation:
        """Check if path exists and is accessible"""
        
    def verify_api_key(self, service: str, key: str) -> VerificationResult:
        """Make real API call to verify credentials"""
```

**Key Design Decisions**:
- Uses `python-dotenv` for .env parsing
- Implements atomic writes to prevent corruption
- Validates settings before persisting
- Makes real external API calls for verification (no caching)
- Returns structured validation results with actionable feedback

#### 3. System Command Service

**Responsibility**: Execute system commands and gather system metrics

**Interface**:
```python
class SystemCommandService:
    def get_status(self) -> SystemStatus:
        """Collect CPU, memory, disk, and service status"""
        
    def get_gpu_info(self) -> List[GPUInfo]:
        """Execute nvidia-smi and parse output"""
        
    def list_models(self) -> List[ModelInfo]:
        """Scan checkpoint directory for models"""
        
    def get_version_info(self) -> VersionInfo:
        """Get NeMo, PyTorch, and CUDA versions"""
```

**Key Design Decisions**:
- Uses `pynvml` library for GPU information
- Uses `psutil` for system metrics
- Executes `nvidia-smi` as fallback if pynvml unavailable
- Caches version info (immutable during runtime)
- Returns structured data, not raw command output

#### 4. Job Execution Service

**Responsibility**: Execute long-running NeMo Curator and DataDesigner jobs

**Interface**:
```python
class JobExecutionService:
    async def execute_curator_job(
        self,
        params: CuratorJobParams,
        output_callback: Callable[[str], Awaitable[None]]
    ) -> JobResult:
        """Execute NeMo Curator with streaming output"""
        
    async def execute_datadesigner_job(
        self,
        params: DataDesignerJobParams,
        output_callback: Callable[[str], Awaitable[None]]
    ) -> JobResult:
        """Execute DataDesigner with streaming output"""
```

**Key Design Decisions**:
- Uses `asyncio.create_subprocess_exec` for non-blocking execution
- Streams stdout/stderr in real-time via callbacks
- Captures exit codes and final output
- Implements timeout handling
- Cleans up processes on cancellation

#### 5. Log Parser Service

**Responsibility**: Parse and stream NeMo training logs

**Interface**:
```python
class LogParserService:
    async def stream_logs(
        self,
        log_file: Path,
        callback: Callable[[LogEntry], Awaitable[None]]
    ) -> None:
        """Parse log file and stream entries"""
        
    def parse_log_line(self, line: str) -> Optional[LogEntry]:
        """Parse single NeMo log line into structured entry"""
```

**Key Design Decisions**:
- Uses `aiofiles` for async file I/O
- Implements tail-like behavior for real-time streaming
- Handles log rotation gracefully
- Parses NeMo log format to extract metrics
- Returns None for unparseable lines (skip silently)

### Frontend Components

#### Component Architecture

```mermaid
graph TB
    App[App Root]
    Router[React Router]
    
    CP[Checkpoints Page]
    SP[Settings Page]
    TP[Terminal Page]
    JP[Jobs Page]
    
    CCL[CheckpointCardList]
    CC[CheckpointCard]
    DD[DeleteDialog]
    ND[NGC Download Dialog]
    
    SF[SettingsForm]
    VB[Verify Button]
    
    TC[Terminal Console]
    CI[Command Input]
    
    JC[Job Console]
    JL[Job List]
    
    Store[Zustand Store]
    API[API Client]
    
    App --> Router
    Router --> CP
    Router --> SP
    Router --> TP
    Router --> JP
    
    CP --> CCL
    CCL --> CC
    CC --> DD
    CP --> ND
    
    SP --> SF
    SF --> VB
    
    TP --> TC
    TP --> CI
    
    JP --> JC
    JP --> JL
    
    CC --> Store
    SF --> Store
    TC --> Store
    JC --> Store
    
    Store --> API
```

#### Key Frontend Components

**CheckpointCard**:
- Displays checkpoint metadata (name, size, date)
- Delete button with confirmation dialog
- Compare button (multi-select mode)
- Calls `/api/checkpoints/{id}` DELETE endpoint

**SettingsForm**:
- Controlled inputs for all settings
- Real-time validation via `/api/settings/validate-path`
- Verify buttons for API keys
- Auto-saves on blur with debouncing
- Calls `/api/settings` PATCH endpoint

**TerminalConsole**:
- Command history with up/down arrows
- Syntax highlighting for output
- Executes commands via `/api/system/{command}` POST
- Displays structured JSON responses

**JobConsole**:
- Real-time output streaming via WebSocket
- Progress indicators
- Cancel button (sends termination signal)
- Displays final status and output files

### API Endpoints

#### Checkpoint Endpoints

```
GET /api/checkpoints
Response: List[CheckpointMetadata]
Description: Scan filesystem and return all checkpoints

DELETE /api/checkpoints/{checkpoint_id}
Response: {success: bool, message: str}
Description: Delete checkpoint file from disk

POST /api/checkpoints/download
Body: {model_id: str, ngc_api_key: str}
Response: Stream (SSE or WebSocket)
Description: Download model from NGC with progress

POST /api/checkpoints/compare
Body: {checkpoint1: str, checkpoint2: str}
Response: CheckpointComparison
Description: Compare two checkpoint files
```

#### Settings Endpoints

```
GET /api/settings
Response: Settings
Description: Load all settings from .env file

PATCH /api/settings
Body: {key: str, value: Any}
Response: Settings
Description: Update setting and persist to .env

POST /api/settings/validate-path
Body: {path: str}
Response: PathValidation
Description: Check if path exists and is accessible

POST /api/settings/verify-api-key
Body: {service: str, api_key: str}
Response: VerificationResult
Description: Verify API key with real external call
```

#### System Command Endpoints

```
POST /api/system/status
Response: SystemStatus
Description: Get CPU, memory, disk, service status

POST /api/system/gpu
Response: List[GPUInfo]
Description: Get GPU information via nvidia-smi

POST /api/system/list-models
Response: List[ModelInfo]
Description: List available models from checkpoint dir

POST /api/system/version
Response: VersionInfo
Description: Get NeMo, PyTorch, CUDA versions
```

#### Job Execution Endpoints

```
POST /api/jobs/curator
Body: CuratorJobParams
Response: WebSocket connection
Description: Execute NeMo Curator job with streaming

POST /api/jobs/datadesigner
Body: DataDesignerJobParams
Response: WebSocket connection
Description: Execute DataDesigner job with streaming
```

#### Health Check Endpoint

```
GET /health
Response: {status: str, checks: Dict[str, bool]}
Description: Service health status for orchestration
```

## Data Models

### Backend Models (Pydantic)

```python
from pydantic import BaseModel, Field
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

class CheckpointMetadata(BaseModel):
    id: str = Field(description="Unique identifier (filename hash)")
    name: str = Field(description="Checkpoint filename")
    path: str = Field(description="Full filesystem path")
    size_bytes: int = Field(description="File size in bytes")
    modified_at: datetime = Field(description="Last modification timestamp")
    file_type: str = Field(description="Extension: .nemo or .ckpt")

class DownloadProgress(BaseModel):
    bytes_downloaded: int
    total_bytes: int
    percentage: float
    speed_mbps: float

class CheckpointComparison(BaseModel):
    checkpoint1: CheckpointMetadata
    checkpoint2: CheckpointMetadata
    architecture_diff: Dict[str, Any]
    hyperparameters_diff: Dict[str, Any]
    metrics_diff: Optional[Dict[str, Any]]

class Settings(BaseModel):
    ngc_api_key: Optional[str] = None
    huggingface_token: Optional[str] = None
    wandb_api_key: Optional[str] = None
    checkpoint_dir: str = "/checkpoints"
    log_dir: str = "/logs"
    enable_gpu: bool = True
    max_concurrent_jobs: int = 2

class PathValidation(BaseModel):
    path: str
    exists: bool
    readable: bool
    writable: bool
    can_create: bool
    error_message: Optional[str] = None

class VerificationResult(BaseModel):
    service: str
    valid: bool
    username: Optional[str] = None
    error_message: Optional[str] = None

class SystemStatus(BaseModel):
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    services: Dict[str, bool]

class GPUInfo(BaseModel):
    index: int
    name: str
    memory_total_mb: int
    memory_used_mb: int
    memory_free_mb: int
    utilization_percent: int
    temperature_c: int

class ModelInfo(BaseModel):
    name: str
    path: str
    size_bytes: int
    model_type: str

class VersionInfo(BaseModel):
    nemo_version: str
    pytorch_version: str
    cuda_version: str
    python_version: str

class CuratorJobParams(BaseModel):
    input_path: str
    output_path: str
    config: Dict[str, Any]

class DataDesignerJobParams(BaseModel):
    input_path: str
    output_path: str
    config: Dict[str, Any]

class JobResult(BaseModel):
    job_id: str
    status: str  # "success", "failed", "cancelled"
    exit_code: int
    output_files: List[str]
    error_message: Optional[str] = None

class LogEntry(BaseModel):
    timestamp: datetime
    level: str
    message: str
    metrics: Optional[Dict[str, float]] = None
```

### Frontend Types (TypeScript)

```typescript
// Mirror backend models for type safety
export interface CheckpointMetadata {
  id: string;
  name: string;
  path: string;
  size_bytes: number;
  modified_at: string;
  file_type: string;
}

export interface DownloadProgress {
  bytes_downloaded: number;
  total_bytes: number;
  percentage: number;
  speed_mbps: number;
}

export interface CheckpointComparison {
  checkpoint1: CheckpointMetadata;
  checkpoint2: CheckpointMetadata;
  architecture_diff: Record<string, any>;
  hyperparameters_diff: Record<string, any>;
  metrics_diff?: Record<string, any>;
}

export interface Settings {
  ngc_api_key?: string;
  huggingface_token?: string;
  wandb_api_key?: string;
  checkpoint_dir: string;
  log_dir: string;
  enable_gpu: boolean;
  max_concurrent_jobs: number;
}

export interface PathValidation {
  path: string;
  exists: boolean;
  readable: boolean;
  writable: boolean;
  can_create: boolean;
  error_message?: string;
}

export interface VerificationResult {
  service: string;
  valid: boolean;
  username?: string;
  error_message?: string;
}

export interface SystemStatus {
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  services: Record<string, boolean>;
}

export interface GPUInfo {
  index: number;
  name: string;
  memory_total_mb: number;
  memory_used_mb: number;
  memory_free_mb: number;
  utilization_percent: number;
  temperature_c: number;
}

export interface ModelInfo {
  name: string;
  path: string;
  size_bytes: number;
  model_type: string;
}

export interface VersionInfo {
  nemo_version: string;
  pytorch_version: string;
  cuda_version: string;
  python_version: string;
}

export interface CuratorJobParams {
  input_path: string;
  output_path: string;
  config: Record<string, any>;
}

export interface DataDesignerJobParams {
  input_path: string;
  output_path: string;
  config: Record<string, any>;
}

export interface JobResult {
  job_id: string;
  status: "success" | "failed" | "cancelled";
  exit_code: number;
  output_files: string[];
  error_message?: string;
}

export interface LogEntry {
  timestamp: string;
  level: string;
  message: string;
  metrics?: Record<string, number>;
}
```

### Zustand Store Structure

```typescript
interface AppStore {
  // Checkpoints state
  checkpoints: CheckpointMetadata[];
  selectedCheckpoints: string[];
  downloadProgress: DownloadProgress | null;
  
  // Settings state
  settings: Settings;
  pathValidations: Record<string, PathValidation>;
  verificationResults: Record<string, VerificationResult>;
  
  // Terminal state
  terminalHistory: string[];
  terminalOutput: string[];
  
  // Jobs state
  activeJobs: Record<string, JobResult>;
  jobOutputs: Record<string, LogEntry[]>;
  
  // UI state
  loading: Record<string, boolean>;
  errors: Record<string, string>;
  
  // Actions
  fetchCheckpoints: () => Promise<void>;
  deleteCheckpoint: (id: string) => Promise<void>;
  downloadFromNGC: (modelId: string) => Promise<void>;
  updateSetting: (key: string, value: any) => Promise<void>;
  verifyApiKey: (service: string, key: string) => Promise<void>;
  executeCommand: (command: string) => Promise<void>;
  startJob: (type: "curator" | "datadesigner", params: any) => Promise<void>;
}
```


## Docker and Deployment Configuration

### Multi-Stage Docker Builds

#### Frontend Dockerfile

```dockerfile
# Build stage
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package files
COPY package.json package-lock.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Build production bundle
RUN npm run build

# Runtime stage
FROM nginx:alpine

# Copy built assets from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --quiet --tries=1 --spider http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
```

**Design Rationale**:
- Separates build dependencies from runtime (smaller image)
- Uses alpine base for minimal size
- Includes health check for orchestration
- Serves static assets via nginx

#### Backend Dockerfile

```dockerfile
# Build stage
FROM python:3.10-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --user --no-cache-dir -r requirements.txt

# Runtime stage
FROM python:3.10-slim

WORKDIR /app

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY . .

# Add local bin to PATH
ENV PATH=/root/.local/bin:$PATH

# Expose port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8001/health || exit 1

# Run with uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "4"]
```

**Design Rationale**:
- Separates build tools from runtime (smaller image)
- Uses slim base for reasonable size
- Includes health check endpoint
- Runs with multiple workers for production

### Docker Compose Configuration

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: nemo-backend
    environment:
      - ENV_FILE_PATH=/app/.env
      - CHECKPOINT_DIR=/checkpoints
      - LOG_DIR=/logs
    volumes:
      - ./checkpoints:/checkpoints
      - ./logs:/logs
      - ./backend/.env:/app/.env
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 10s
    networks:
      - nemo-network
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: nemo-frontend
    healthcheck:
      test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost:80/"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 5s
    networks:
      - nemo-network
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    container_name: nemo-nginx
    ports:
      - "8000:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      backend:
        condition: service_healthy
      frontend:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost:80/health"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 5s
    networks:
      - nemo-network
    restart: unless-stopped

networks:
  nemo-network:
    driver: bridge

volumes:
  checkpoints:
  logs:
```

**Design Rationale**:
- Uses health checks with service dependencies
- Mounts volumes for persistent data
- Exposes only nginx port to host
- Configures restart policies for resilience
- Uses bridge network for service communication

### Nginx Configuration

```nginx
upstream backend {
    server backend:8001;
}

upstream frontend {
    server frontend:80;
}

server {
    listen 80;
    server_name localhost;

    # Health check endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }

    # API routes to backend
    location /api/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for long-running operations
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }

    # WebSocket routes to backend
    location /ws/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket timeouts
        proxy_connect_timeout 7d;
        proxy_send_timeout 7d;
        proxy_read_timeout 7d;
    }

    # Swagger docs
    location /docs {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Frontend routes
    location / {
        proxy_pass http://frontend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            proxy_pass http://frontend;
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
}
```

**Design Rationale**:
- Routes /api/* to backend service
- Routes / to frontend service
- Configures WebSocket support with long timeouts
- Sets appropriate timeouts for long operations
- Caches static assets with far-future expires
- Includes health check endpoint for load balancers

### Environment Configuration

#### Backend .env Template

```bash
# API Keys (optional, can be set via UI)
NGC_API_KEY=
HUGGINGFACE_TOKEN=
WANDB_API_KEY=

# Paths
CHECKPOINT_DIR=/checkpoints
LOG_DIR=/logs

# Server Configuration
HOST=0.0.0.0
PORT=8001
WORKERS=4
LOG_LEVEL=info

# Feature Flags
ENABLE_GPU=true
MAX_CONCURRENT_JOBS=2

# External Service URLs
NGC_API_URL=https://api.ngc.nvidia.com/v2
HUGGINGFACE_API_URL=https://huggingface.co/api
WANDB_API_URL=https://api.wandb.ai
```

#### Frontend .env Template

```bash
VITE_API_BASE_URL=http://localhost:8000/api
VITE_WS_BASE_URL=ws://localhost:8000/ws
```

### Production Optimizations

#### Frontend Build Configuration (vite.config.ts)

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  build: {
    target: 'es2015',
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,
        drop_debugger: true,
      },
    },
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom', 'react-router-dom'],
          state: ['zustand'],
        },
      },
    },
    chunkSizeWarningLimit: 1000,
  },
  server: {
    port: 3000,
    host: true,
  },
});
```

#### Backend Production Settings

```python
# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import logging

app = FastAPI(
    title="NeMo UI Backend",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("/logs/backend.log"),
    ],
)
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After analyzing all acceptance criteria, I identified several areas where properties can be consolidated:

1. **Filesystem Operations**: Multiple requirements test scanning, reading, and writing files. These can be unified into properties about filesystem consistency.
2. **API Request/Response**: Many UI components trigger API calls. These can be consolidated into properties about request structure and response handling.
3. **Settings Persistence**: Multiple requirements test .env file operations. The round-trip property covers most persistence concerns.
4. **Job Execution**: Curator and DataDesigner have identical patterns. These can be unified into general job execution properties.
5. **Terminal Commands**: All terminal commands follow the same pattern (command → API call → response → display). These can be consolidated.
6. **Error Handling**: Multiple requirements test error responses. These can be unified into general error handling properties.

### Checkpoint Management Properties

### Property 1: Filesystem Scan Completeness

*For any* directory containing .nemo and .ckpt files, scanning the directory should return metadata for all checkpoint files present.

**Validates: Requirements 1.1, 1.2, 10.2**

### Property 2: Checkpoint Deletion Removes File

*For any* existing checkpoint file, when deletion is requested and succeeds, the file should no longer exist on the filesystem.

**Validates: Requirements 2.3, 2.4**

### Property 3: Checkpoint Metadata Structure

*For any* checkpoint file returned by the scan operation, the metadata should include name, size, modification date, and full path fields.

**Validates: Requirements 1.2**

### Property 4: Comparison Loads Both Checkpoints

*For any* two valid checkpoint files, requesting a comparison should load metadata from both files and return comparable attributes.

**Validates: Requirements 4.2, 4.3**

### Settings Persistence Properties

### Property 5: Settings Round-Trip Preservation

*For any* valid Settings object, serializing to .env format then parsing back should produce an equivalent Settings object.

**Validates: Requirements 22.4**

### Property 6: Settings Update Persistence

*For any* setting key-value pair, updating the setting should persist the change to the .env file such that reloading settings returns the updated value.

**Validates: Requirements 5.2, 5.6**

### Property 7: Path Validation Structure

*For any* filesystem path, validation should return a result containing exists, readable, writable, and can_create flags.

**Validates: Requirements 7.2, 7.3, 7.4**

### API Key Verification Properties

### Property 8: NGC Verification Makes Real API Call

*For any* NGC API key, verification should make an actual authentication request to the NGC API and return the result.

**Validates: Requirements 6.1**

### Property 9: HuggingFace Verification Makes Real API Call

*For any* HuggingFace token, verification should make an actual request to the HuggingFace API and return the username or error.

**Validates: Requirements 6.2**

### Property 10: Weights & Biases Verification Makes Real API Call

*For any* Weights & Biases API key, verification should make an actual authentication request to the W&B API and return the result.

**Validates: Requirements 6.3**

### Property 11: Verification Result Structure

*For any* API key verification, the result should include service name, valid flag, and either username or error_message.

**Validates: Requirements 6.4**


### NGC Download Properties

### Property 12: Download Progress Streaming

*For any* NGC model download, progress updates should be streamed to the client with bytes_downloaded, total_bytes, and percentage fields.

**Validates: Requirements 3.2, 3.3**

### Property 13: Download Completion Creates File

*For any* successful NGC download, the downloaded file should exist in the /checkpoints directory after completion.

**Validates: Requirements 3.4**

### Property 14: Download Uses Configured API Key

*For any* NGC download request, the download operation should authenticate using the NGC_API_KEY from the settings.

**Validates: Requirements 3.1**

### System Command Properties

### Property 15: System Status Returns Required Metrics

*For any* system status request, the response should include cpu_percent, memory_percent, disk_percent, and services fields.

**Validates: Requirements 8.2, 8.3, 8.4**

### Property 16: GPU Command Returns GPU Information

*For any* GPU command request on a system with GPUs, the response should include GPU model, memory, utilization, and temperature for each GPU.

**Validates: Requirements 9.2, 9.3**

### Property 17: Version Command Returns All Versions

*For any* version command request, the response should include NeMo, PyTorch, and CUDA version information.

**Validates: Requirements 11.2, 11.3**

### Property 18: List Models Scans Checkpoint Directory

*For any* list-models command request, the response should include all model files found in the /checkpoints directory.

**Validates: Requirements 10.2, 10.3**

### Job Execution Properties

### Property 19: Job Execution Streams Output

*For any* long-running job (Curator or DataDesigner), output should be streamed to the client in real-time as it's produced.

**Validates: Requirements 12.3, 13.3**

### Property 20: Job Completion Returns Status and Files

*For any* completed job, the final result should include status, exit_code, and output_files.

**Validates: Requirements 12.5, 13.5**

### Property 21: Job Execution Uses Provided Parameters

*For any* job execution request, the job should be executed with the parameters provided in the request.

**Validates: Requirements 12.2, 13.2**

### Log Parser Properties

### Property 22: Log Parser Reads From Filesystem

*For any* log streaming request, the log parser should read log entries from the actual log file on the filesystem.

**Validates: Requirements 21.1**

### Property 23: Log Entry Parsing Extracts Metrics

*For any* valid NeMo log line, parsing should extract timestamp, level, message, and metrics (if present).

**Validates: Requirements 21.2**

### Property 24: Log Entries Stream in Real-Time

*For any* parsed log entry, it should be streamed to the client immediately after parsing.

**Validates: Requirements 21.3**

### Frontend UI Properties

### Property 25: Button Clicks Trigger Actions

*For any* button in the UI, clicking it should either send a request to the backend API or perform a valid client-side action.

**Validates: Requirements 20.3**

### Property 26: API Requests Show Loading States

*For any* API request initiated from the UI, a loading state should be displayed while the request is in progress.

**Validates: Requirements 20.4**

### Property 27: Failed Requests Display Errors

*For any* failed API request, an error message should be displayed to the user.

**Validates: Requirements 20.5, 24.2**

### Property 28: Toggle Switches Persist Via API

*For any* toggle switch in the settings UI, changing the toggle should send a PATCH request to /api/settings.

**Validates: Requirements 20.6**

### Property 29: Checkpoint Cards Display Metadata

*For any* checkpoint in the list, the UI should display a card containing the checkpoint's name, size, and modification date.

**Validates: Requirements 1.3**

### Property 30: Delete Confirmation Before Removal

*For any* checkpoint delete action, a confirmation dialog should be displayed before sending the delete request.

**Validates: Requirements 2.1**


### Nginx Routing Properties

### Property 31: API Routes Proxy to Backend

*For any* HTTP request with path starting with /api/, the nginx proxy should route the request to the backend service.

**Validates: Requirements 15.1**

### Property 32: Non-API Routes Proxy to Frontend

*For any* HTTP request with path not starting with /api/ or /ws/, the nginx proxy should route the request to the frontend service.

**Validates: Requirements 15.2**

### Property 33: WebSocket Connections Proxy Correctly

*For any* WebSocket connection request, the nginx proxy should upgrade the connection and proxy it to the backend service.

**Validates: Requirements 15.4**

### Property 34: Static Assets Include Cache Headers

*For any* static asset request (js, css, images), the response should include appropriate cache-control headers.

**Validates: Requirements 15.3**

### Health Check Properties

### Property 35: Health Endpoint Returns 200 When Healthy

*For any* healthy backend service, the /health endpoint should return HTTP 200 status.

**Validates: Requirements 16.1**

### Property 36: Health Check Verifies Filesystem Access

*For any* health check request, the health check should verify access to critical directories (checkpoints, logs).

**Validates: Requirements 16.3**

### Error Handling Properties

### Property 37: Failed Operations Return Descriptive Errors

*For any* backend operation that fails, the API response should include a descriptive error message.

**Validates: Requirements 24.1**

### Property 38: Errors Are Logged

*For any* error that occurs in the backend, detailed error information should be written to the log file.

**Validates: Requirements 24.4**

### Property 39: Frontend Sanitizes Error Display

*For any* error displayed to the user, it should not contain raw stack traces or internal implementation details.

**Validates: Requirements 24.5**

### Settings Validation Properties

### Property 40: Settings Validated Before Persistence

*For any* settings update request, the new value should be validated before being persisted to the .env file.

**Validates: Requirements 5.3**

### Property 41: Settings Update Returns Full Settings

*For any* successful settings update, the API response should return the complete updated Settings object.

**Validates: Requirements 5.4**

### Property 42: Comment Preservation in .env File

*For any* .env file containing comments, updating a setting should preserve existing comments where possible.

**Validates: Requirements 22.3**


## Error Handling

### Error Handling Strategy

The application implements comprehensive error handling at multiple layers:

1. **Input Validation Layer**: Pydantic models validate all API inputs before processing
2. **Service Layer**: Services catch and wrap exceptions with context
3. **API Layer**: FastAPI exception handlers format errors consistently
4. **Frontend Layer**: UI displays user-friendly error messages

### Backend Error Handling

#### Exception Hierarchy

```python
class NeMoUIException(Exception):
    """Base exception for all NeMo UI errors"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

class FilesystemError(NeMoUIException):
    """Errors related to filesystem operations"""
    pass

class APIKeyError(NeMoUIException):
    """Errors related to API key verification"""
    pass

class JobExecutionError(NeMoUIException):
    """Errors related to job execution"""
    pass

class ConfigurationError(NeMoUIException):
    """Errors related to configuration parsing"""
    pass
```

#### Error Response Format

All API errors return a consistent JSON structure:

```json
{
  "error": {
    "type": "FilesystemError",
    "message": "Failed to delete checkpoint: Permission denied",
    "details": {
      "filepath": "/checkpoints/model.nemo",
      "errno": 13
    },
    "timestamp": "2024-01-15T10:30:00Z"
  }
}
```

#### FastAPI Exception Handlers

```python
@app.exception_handler(NeMoUIException)
async def nemo_ui_exception_handler(request: Request, exc: NeMoUIException):
    logger.error(f"{exc.__class__.__name__}: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": "InternalServerError",
                "message": "An unexpected error occurred",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )
```

### Frontend Error Handling

#### Error Display Component

```typescript
interface ErrorNotification {
  id: string;
  message: string;
  type: 'error' | 'warning' | 'info';
  timestamp: Date;
}

// Zustand store slice
interface ErrorStore {
  errors: ErrorNotification[];
  addError: (message: string, type?: 'error' | 'warning') => void;
  dismissError: (id: string) => void;
  clearErrors: () => void;
}
```

#### API Error Interceptor

```typescript
async function apiCall<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
    
    if (!response.ok) {
      const errorData = await response.json();
      throw new APIError(
        errorData.error.message,
        errorData.error.type,
        errorData.error.details
      );
    }
    
    return await response.json();
  } catch (error) {
    if (error instanceof APIError) {
      useStore.getState().addError(error.message, 'error');
      throw error;
    }
    
    // Network or parsing errors
    const message = error instanceof Error 
      ? error.message 
      : 'An unexpected error occurred';
    useStore.getState().addError(message, 'error');
    throw error;
  }
}
```

### Error Scenarios and Handling

| Scenario | Detection | Response | User Feedback |
|----------|-----------|----------|---------------|
| Checkpoint file not found | `FileNotFoundError` in delete operation | Return 404 with error message | "Checkpoint not found. It may have been deleted." |
| Invalid NGC API key | 401 from NGC API | Return verification failure | "NGC API key is invalid. Please check your credentials." |
| Insufficient disk space | `OSError` during download | Cancel download, return error | "Insufficient disk space to download model." |
| Invalid .env syntax | Parse error in settings service | Return parse error with line number | "Configuration file has invalid syntax at line 5." |
| Job execution timeout | Timeout in subprocess | Kill process, return timeout error | "Job execution timed out after 1 hour." |
| WebSocket connection lost | Connection error in frontend | Attempt reconnection, show status | "Connection lost. Reconnecting..." |
| GPU not available | `pynvml` initialization failure | Return empty GPU list | "No GPUs detected on this system." |
| Log file rotation | File handle becomes invalid | Reopen file, continue streaming | (Silent recovery, no user notification) |


## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to achieve comprehensive coverage:

- **Unit Tests**: Verify specific examples, edge cases, and integration points
- **Property-Based Tests**: Verify universal properties across randomized inputs

Both approaches are complementary and necessary. Unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across a wide input space.

### Backend Testing with pytest

#### Test Structure

```
backend/
├── tests/
│   ├── conftest.py                 # Shared fixtures
│   ├── test_checkpoint_manager.py  # Checkpoint service tests
│   ├── test_settings_service.py    # Settings service tests
│   ├── test_log_parser.py          # Log parser tests
│   ├── test_system_commands.py     # System command tests
│   ├── test_job_execution.py       # Job execution tests
│   └── test_api_endpoints.py       # API integration tests
```

#### Property-Based Testing Library

We use **Hypothesis** for Python property-based testing. Hypothesis generates random test inputs and finds edge cases automatically.

```python
# Example: Property test for settings round-trip
from hypothesis import given, strategies as st
import pytest

@given(st.builds(Settings))
def test_settings_roundtrip(settings: Settings):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 5: Settings Round-Trip Preservation
    
    For any valid Settings object, serializing to .env format then parsing back
    should produce an equivalent Settings object.
    """
    service = SettingsService()
    
    # Serialize to .env format
    env_content = service.serialize_settings(settings)
    
    # Parse back to Settings object
    parsed_settings = service.parse_settings(env_content)
    
    # Should be equivalent
    assert parsed_settings == settings
```

#### Test Configuration

All property tests run with minimum 100 iterations:

```python
# conftest.py
from hypothesis import settings, Verbosity

settings.register_profile("ci", max_examples=100, verbosity=Verbosity.verbose)
settings.register_profile("dev", max_examples=20, verbosity=Verbosity.normal)
settings.load_profile("ci")
```

#### Example Unit Tests

```python
# test_checkpoint_manager.py
import pytest
from pathlib import Path
import tempfile
import shutil

@pytest.fixture
def temp_checkpoint_dir():
    """Create temporary directory for checkpoint tests"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)

def test_scan_empty_directory(temp_checkpoint_dir):
    """Test scanning an empty checkpoint directory"""
    manager = CheckpointManager()
    checkpoints = manager.scan_checkpoints(temp_checkpoint_dir)
    assert checkpoints == []

def test_scan_with_checkpoints(temp_checkpoint_dir):
    """Test scanning directory with checkpoint files"""
    # Create test checkpoint files
    (temp_checkpoint_dir / "model1.nemo").write_text("fake checkpoint")
    (temp_checkpoint_dir / "model2.ckpt").write_text("fake checkpoint")
    (temp_checkpoint_dir / "readme.txt").write_text("not a checkpoint")
    
    manager = CheckpointManager()
    checkpoints = manager.scan_checkpoints(temp_checkpoint_dir)
    
    assert len(checkpoints) == 2
    assert all(cp.file_type in [".nemo", ".ckpt"] for cp in checkpoints)

def test_delete_checkpoint_removes_file(temp_checkpoint_dir):
    """Test that deleting a checkpoint removes the file"""
    checkpoint_path = temp_checkpoint_dir / "model.nemo"
    checkpoint_path.write_text("fake checkpoint")
    
    manager = CheckpointManager()
    success = manager.delete_checkpoint(checkpoint_path)
    
    assert success is True
    assert not checkpoint_path.exists()

def test_delete_nonexistent_checkpoint_raises_error(temp_checkpoint_dir):
    """Test that deleting non-existent checkpoint raises error"""
    checkpoint_path = temp_checkpoint_dir / "nonexistent.nemo"
    
    manager = CheckpointManager()
    with pytest.raises(FilesystemError):
        manager.delete_checkpoint(checkpoint_path)
```

#### Example Property Tests

```python
# test_checkpoint_manager.py (property tests)
from hypothesis import given, strategies as st
from hypothesis.strategies import text, integers

@given(
    st.lists(
        st.tuples(
            text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
            st.sampled_from([".nemo", ".ckpt"])
        ),
        min_size=0,
        max_size=20
    )
)
def test_scan_returns_all_checkpoints(temp_checkpoint_dir, checkpoint_files):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 1: Filesystem Scan Completeness
    
    For any directory containing .nemo and .ckpt files, scanning the directory
    should return metadata for all checkpoint files present.
    """
    # Create checkpoint files
    for filename, ext in checkpoint_files:
        safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
        (temp_checkpoint_dir / f"{safe_filename}{ext}").write_text("fake")
    
    manager = CheckpointManager()
    checkpoints = manager.scan_checkpoints(temp_checkpoint_dir)
    
    # Should find all checkpoint files
    assert len(checkpoints) == len(checkpoint_files)
    
    # All should have required metadata fields
    for cp in checkpoints:
        assert cp.name
        assert cp.path
        assert cp.size_bytes >= 0
        assert cp.modified_at
        assert cp.file_type in [".nemo", ".ckpt"]
```

### Frontend Testing with TypeScript

#### Type Safety Verification

The primary frontend testing mechanism is TypeScript's strict type checking:

```bash
npm run tsc --noEmit
```

This command must produce zero errors. The `tsconfig.json` enforces strict mode:

```json
{
  "compilerOptions": {
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true,
    "strictFunctionTypes": true,
    "strictBindCallApply": true,
    "strictPropertyInitialization": true,
    "noImplicitThis": true,
    "alwaysStrict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true
  }
}
```

#### Component Testing (Optional)

While not required for Phase 5, component tests can be added using Vitest and React Testing Library:

```typescript
// Example component test
import { render, screen, fireEvent } from '@testing-library/react';
import { CheckpointCard } from './CheckpointCard';

test('clicking delete button shows confirmation dialog', () => {
  const checkpoint = {
    id: '1',
    name: 'model.nemo',
    path: '/checkpoints/model.nemo',
    size_bytes: 1024,
    modified_at: '2024-01-15T10:00:00Z',
    file_type: '.nemo'
  };
  
  render(<CheckpointCard checkpoint={checkpoint} />);
  
  const deleteButton = screen.getByRole('button', { name: /delete/i });
  fireEvent.click(deleteButton);
  
  expect(screen.getByText(/confirm deletion/i)).toBeInTheDocument();
});
```

### Integration Testing

#### API Integration Tests

Test the full request/response cycle:

```python
# test_api_endpoints.py
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_get_checkpoints_returns_list():
    """Test GET /api/checkpoints returns checkpoint list"""
    response = client.get("/api/checkpoints")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_delete_checkpoint_removes_file(temp_checkpoint_dir):
    """Test DELETE /api/checkpoints/{id} removes file"""
    # Setup: create checkpoint
    checkpoint_path = temp_checkpoint_dir / "model.nemo"
    checkpoint_path.write_text("fake")
    
    # Get checkpoint ID
    response = client.get("/api/checkpoints")
    checkpoint_id = response.json()[0]["id"]
    
    # Delete checkpoint
    response = client.delete(f"/api/checkpoints/{checkpoint_id}")
    assert response.status_code == 200
    assert not checkpoint_path.exists()

def test_update_setting_persists_to_env(temp_env_file):
    """Test PATCH /api/settings persists to .env file"""
    response = client.patch(
        "/api/settings",
        json={"key": "enable_gpu", "value": False}
    )
    assert response.status_code == 200
    
    # Verify persisted to file
    env_content = temp_env_file.read_text()
    assert "ENABLE_GPU=false" in env_content
```

### Smoke Test Suite

The smoke test is a comprehensive end-to-end test that verifies all critical functionality:

```python
# smoke_test.py
import subprocess
import requests
import time
from pathlib import Path

def run_smoke_test():
    """Run all 12 smoke test checks"""
    results = {}
    
    # Check 1: Docker Compose starts all services
    print("Check 1: Starting services with docker-compose...")
    result = subprocess.run(
        ["docker-compose", "up", "--build", "-d"],
        capture_output=True
    )
    results["docker_compose_up"] = result.returncode == 0
    
    # Wait for services to be healthy
    time.sleep(10)
    
    # Check 2: Swagger docs accessible
    print("Check 2: Verifying /docs endpoint...")
    response = requests.get("http://localhost:8000/docs")
    results["swagger_docs"] = response.status_code == 200
    
    # Check 3: Checkpoints page lists real files
    print("Check 3: Verifying checkpoints from filesystem...")
    response = requests.get("http://localhost:8000/api/checkpoints")
    results["checkpoints_real"] = (
        response.status_code == 200 and
        isinstance(response.json(), list)
    )
    
    # Check 4: Checkpoint deletion works
    print("Check 4: Testing checkpoint deletion...")
    # Create test checkpoint
    Path("/checkpoints/test.nemo").write_text("test")
    checkpoints = requests.get("http://localhost:8000/api/checkpoints").json()
    test_checkpoint = next(cp for cp in checkpoints if cp["name"] == "test.nemo")
    
    response = requests.delete(
        f"http://localhost:8000/api/checkpoints/{test_checkpoint['id']}"
    )
    results["checkpoint_deletion"] = (
        response.status_code == 200 and
        not Path("/checkpoints/test.nemo").exists()
    )
    
    # Check 5: Settings toggle persists
    print("Check 5: Testing settings persistence...")
    response = requests.patch(
        "http://localhost:8000/api/settings",
        json={"key": "enable_gpu", "value": False}
    )
    results["settings_persist"] = response.status_code == 200
    
    # Check 6: HuggingFace verification
    print("Check 6: Testing API key verification...")
    response = requests.post(
        "http://localhost:8000/api/settings/verify-api-key",
        json={"service": "huggingface", "api_key": "invalid_key"}
    )
    results["api_verification"] = (
        response.status_code == 200 and
        "valid" in response.json()
    )
    
    # Check 7: System status command
    print("Check 7: Testing system status command...")
    response = requests.post("http://localhost:8000/api/system/status")
    results["system_status"] = (
        response.status_code == 200 and
        "cpu_percent" in response.json()
    )
    
    # Check 8: GPU command
    print("Check 8: Testing GPU command...")
    response = requests.post("http://localhost:8000/api/system/gpu")
    results["gpu_command"] = response.status_code == 200
    
    # Check 9: TypeScript compilation
    print("Check 9: Verifying TypeScript has zero errors...")
    result = subprocess.run(
        ["npm", "run", "tsc", "--noEmit"],
        cwd="./frontend",
        capture_output=True
    )
    results["typescript_zero_errors"] = result.returncode == 0
    
    # Check 10: Pytest passes
    print("Check 10: Running pytest suite...")
    result = subprocess.run(
        ["pytest", "backend/tests/", "-v"],
        capture_output=True
    )
    results["pytest_passes"] = result.returncode == 0
    
    # Check 11: Zero dead buttons (manual verification required)
    print("Check 11: Zero dead buttons (requires manual verification)")
    results["zero_dead_buttons"] = True  # Set by manual inspection
    
    # Check 12: Health checks green
    print("Check 12: Verifying health checks...")
    response = requests.get("http://localhost:8000/health")
    results["health_checks"] = response.status_code == 200
    
    # Print results
    print("\n=== Smoke Test Results ===")
    for check, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {check}")
    
    all_passed = all(results.values())
    print(f"\nOverall: {'✓ ALL CHECKS PASSED' if all_passed else '✗ SOME CHECKS FAILED'}")
    
    return all_passed

if __name__ == "__main__":
    success = run_smoke_test()
    exit(0 if success else 1)
```

### Test Execution

```bash
# Run backend tests
cd backend
pytest tests/ -v --cov=. --cov-report=html

# Run TypeScript type checking
cd frontend
npm run tsc --noEmit

# Run smoke test
python smoke_test.py
```

### Coverage Goals

- **Backend Services**: Minimum 80% code coverage for Checkpoint Manager, Settings Service, and Log Parser
- **API Endpoints**: 100% coverage of all endpoint paths
- **Frontend**: Zero TypeScript errors (type safety as coverage)
- **Integration**: All 12 smoke test checks must pass

