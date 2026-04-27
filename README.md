# 🔒 LokiAI v1 - Confidential Project Repository

## ⚠️ IMPORTANT NOTICE ⚠️

# **THIS REPOSITORY IS HOSTED ON AN EMPTY GITHUB ACCOUNT**
# **TO MAINTAIN PROJECT CONFIDENTIALITY**

---

## 📋 Project Overview

**LokiAI v1** is a confidential machine learning platform project. This repository contains the backend implementation for the **LokiAI / NeMo Bridge** system.

**Repository:** https://github.com/theshriks/LokiAI-v1

---

## 🏗️ Repository Structure

This repository is organized into **5 separate branches**, each containing different components of the system:

### Branches

| Branch | Description | Status |
|--------|-------------|--------|
| **`main`** | Documentation and project overview | 📚 Documentation |
| **`nemo-backend`** | NeMo Backend Implementation | 🔧 Backend |
| **`nemo-bridge`** | NeMo Bridge Integration | 🌉 Integration |
| **`shrish-dev`** | Shrish Development Branch | 👨‍💻 Development |
| **`phase5-evaluation`** | Phase 5 Evaluation Hardening | ✅ Complete |

---

## 📖 Documentation

Comprehensive project documentation is available in:

- **[LokiAI-v1-PROJECT-DOCUMENTATION.md](./LokiAI-v1-PROJECT-DOCUMENTATION.md)** - Complete technical documentation
- **[LokiAI-v1.md](./LokiAI-v1.md)** - Full Product Requirements Document (PRD)
- **[MANUAL-GIT-SETUP.md](./MANUAL-GIT-SETUP.md)** - Git setup instructions

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Git
- GitHub CLI (gh)

### Clone Repository

```bash
# Clone the repository
git clone https://github.com/theshriks/LokiAI-v1.git

# Navigate to directory
cd LokiAI-v1

# Switch to desired branch
git checkout phase5-evaluation
```

### Installation

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment (Windows)
.venv\Scripts\activate

# Install dependencies
pip install -e '.[dev]'
```

### Run Server

```bash
# Start development server
uvicorn app.main:app --reload
```

### Run Tests

```bash
# Run all tests
pytest -vv

# Run with coverage
pytest --cov=app --cov-report=html
```

---

## 🎯 Key Features

### ✅ Implemented Features

- **Event-Sourced Architecture** - Complete event sourcing with projections
- **Projects API** - Full CRUD operations for projects
- **Datasets API** - Upload, manage, and validate datasets
- **Training Jobs** - WebSocket-based real-time training monitoring
- **Checkpoints** - Model checkpoint storage and retrieval
- **Inference** - vLLM backend integration for model inference
- **Evaluations** - Local evaluation execution with deterministic metrics
- **User Settings** - User-scoped configuration management

### 📊 Test Coverage

**102/102 tests passing** ✅

---

## 🛠️ Technology Stack

- **FastAPI** - Modern web framework
- **Python 3.11+** - Core language
- **Pydantic** - Data validation
- **Uvicorn** - ASGI server
- **pytest** - Testing framework
- **WebSockets** - Real-time communication
- **httpx** - Async HTTP client

---

## 📡 API Endpoints

### Core Endpoints

- `GET /health` - Health check
- `POST /projects` - Create project
- `GET /projects` - List projects
- `POST /datasets/upload` - Upload dataset
- `POST /training/jobs` - Create training job
- `WS /training/ws` - WebSocket streaming
- `POST /checkpoints/upload` - Upload checkpoint
- `POST /inference/generate` - Generate inference
- `POST /evaluations` - Create evaluation
- `GET /settings` - Get user settings

Full API documentation available in the project documentation.

---

## 🔐 Authentication

Development authentication uses deterministic tokens:

```bash
# User 1
Authorization: Bearer dev-token-user-1

# User 2
Authorization: Bearer dev-token-user-2
```

---

## 📂 Branch Details

### Main Branch (Current)

Contains:
- Project documentation
- Setup guides
- README files
- Product requirements

### Feature Branches

Each feature branch contains a complete implementation:

- **nemo-backend**: Core NeMo backend implementation
- **nemo-bridge**: Bridge integration layer
- **shrish-dev**: Development and experimental features
- **phase5-evaluation**: Production-ready evaluation system

---

## 🔒 Security & Confidentiality

### Important Security Notes

- ⚠️ This is a **confidential project**
- ⚠️ Do not share repository access
- ⚠️ Do not commit sensitive credentials
- ⚠️ All access is logged and monitored
- ⚠️ Repository hosted on separate account for privacy

### What's Protected

- Proprietary algorithms
- Business logic
- Integration patterns
- Architecture decisions
- Implementation details

---

## 📞 Support

For questions or issues, contact the LokiAI development team through **authorized channels only**.

---

## 📄 License

**Proprietary and Confidential**

This code is proprietary to LokiAI and is **not licensed** for public use, modification, or distribution.

© 2026 LokiAI. All rights reserved.

---

## 🎯 Project Status

| Component | Status |
|-----------|--------|
| Backend Foundation | ✅ Complete |
| Event Sourcing | ✅ Complete |
| API Endpoints | ✅ Complete |
| WebSocket Streaming | ✅ Complete |
| Inference Integration | ✅ Complete |
| Evaluation System | ✅ Complete |
| Test Coverage | ✅ 102/102 passing |

---

## 📈 Development Phases

- ✅ **Phase 1** - Foundation (Projects, Datasets, Auth)
- ✅ **Phase 2** - Training & Checkpoints
- ✅ **Phase 3** - Inference Integration
- ✅ **Phase 4** - Evaluations & Settings
- ✅ **Phase 5** - Evaluation Hardening

---

## 🔗 Quick Links

- [Complete Documentation](./LokiAI-v1-PROJECT-DOCUMENTATION.md)
- [Product Requirements](./LokiAI-v1.md)
- [Setup Guide](./MANUAL-GIT-SETUP.md)
- [GitHub Repository](https://github.com/theshriks/LokiAI-v1)

---

**⚠️ CONFIDENTIAL - AUTHORIZED ACCESS ONLY ⚠️**

**Last Updated:** April 28, 2026  
**Version:** 1.0  
**Status:** Active Development
