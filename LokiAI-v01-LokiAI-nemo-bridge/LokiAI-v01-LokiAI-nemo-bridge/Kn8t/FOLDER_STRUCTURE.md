# GitHub Repository & Local Codebase Structure

## GitHub Repository: https://github.com/lokixshrishi/Kn8t-is-here-bitch-

### Branches:
```
├── main (README + project overview)
├── frontend (React + TypeScript UI)
├── nemo-bridge (Python FastAPI + NeMo)
├── nemo-backend (FastAPI + all services)
├── modelforge-backend
├── shrikdb-migration
└── codex/implement-frontend-data-and-state-layer
```

---

## Local Codebase Structure

```
L:/The Shriks/Kn8t/
│
├── README.md                          # LokiAI platform overview
├── .env                               # Environment variables
│
├── nemo-ui/                           # Main application folder
│   ├── frontend/                      # React + TypeScript UI (BRANCH: frontend)
│   │   ├── src/
│   │   │   ├── api/                   # API client layer
│   │   │   ├── components/            # React components
│   │   │   │   ├── checkpoints/
│   │   │   │   ├── gpu/
│   │   │   │   ├── jobs/
│   │   │   │   ├── layout/
│   │   │   │   ├── models/
│   │   │   │   ├── settings/
│   │   │   │   ├── shared/
│   │   │   │   └── terminal/
│   │   │   ├── hooks/                 # Custom React hooks
│   │   │   ├── pages/                 # Page components
│   │   │   │   └── dashboard/
│   │   │   ├── store/                 # Zustand state management
│   │   │   └── types/                 # TypeScript types
│   │   ├── package.json
│   │   ├── vite.config.ts
│   │   ├── tailwind.config.ts
│   │   └── tsconfig.json
│   │
│   ├── backend/                       # FastAPI + NeMo (BRANCHES: nemo-bridge, nemo-backend)
│   │   ├── routers/                   # API endpoints
│   │   │   ├── checkpoints.py
│   │   │   ├── gpu.py
│   │   │   ├── health.py
│   │   │   ├── inference.py
│   │   │   ├── jobs.py
│   │   │   ├── models.py
│   │   │   ├── settings.py
│   │   │   ├── system.py
│   │   │   ├── system_commands.py
│   │   │   └── training.py
│   │   ├── services/                  # Business logic
│   │   │   ├── checkpoint_manager.py
│   │   │   ├── export_service.py
│   │   │   ├── gpu_monitor.py
│   │   │   ├── inference_service.py
│   │   │   ├── job_execution_service.py
│   │   │   ├── logs.py
│   │   │   ├── manifest_validator.py
│   │   │   ├── model_registry.py
│   │   │   ├── nemo_runner.py
│   │   │   ├── settings_service.py
│   │   │   └── system_command_service.py
│   │   ├── models/                    # Data models
│   │   │   ├── checkpoint.py
│   │   │   ├── jobs.py
│   │   │   ├── logs.py
│   │   │   ├── settings.py
│   │   │   └── system.py
│   │   ├── schemas/                   # Pydantic schemas
│   │   │   ├── gpu.py
│   │   │   ├── health.py
│   │   │   ├── inference.py
│   │   │   ├── models.py
│   │   │   └── training.py
│   │   ├── tests/                     # 75/75 tests passing
│   │   │   ├── conftest.py
│   │   │   ├── test_api_endpoints.py
│   │   │   ├── test_checkpoint_manager.py
│   │   │   ├── test_error_handling.py
│   │   │   ├── test_health_endpoint.py
│   │   │   ├── test_job_execution.py
│   │   │   ├── test_log_parser.py
│   │   │   ├── test_nginx_routing.py
│   │   │   ├── test_settings_service.py
│   │   │   └── test_system_commands.py
│   │   ├── main.py                    # FastAPI app entry
│   │   ├── config.py                  # Configuration
│   │   ├── requirements.txt           # Python dependencies
│   │   ├── Dockerfile
│   │   └── docker-compose.yml
│   │
│   ├── nginx/                         # Reverse proxy config
│   ├── checkpoints/                   # Model checkpoints
│   ├── docker-compose.yml             # Full stack orchestration
│   └── *.py                           # Monitoring & testing scripts
│
├── NeMo-main/                         # NVIDIA NeMo framework
│   └── NeMo-main/
│       ├── nemo/                      # Core NeMo library
│       ├── examples/
│       ├── tutorials/
│       └── docs/
│
├── kn8t-main/                         # Alternative workflow engine
│   ├── apps/
│   │   ├── api/                       # NestJS backend
│   │   └── web/                       # React frontend
│   └── packages/
│
└── .kiro/                             # Kiro IDE configuration
    └── specs/
