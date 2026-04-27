# 🚀 Getting Started with LokiAI v1

## ⚠️ CONFIDENTIAL PROJECT NOTICE

This repository is hosted on a **separate GitHub account** (`theshriks`) to maintain project confidentiality.

**Repository:** https://github.com/theshriks/LokiAI-v1

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Setup](#quick-setup)
3. [Automated Setup](#automated-setup)
4. [Manual Setup](#manual-setup)
5. [Working with Branches](#working-with-branches)
6. [Running the Application](#running-the-application)
7. [Running Tests](#running-tests)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

1. **Python 3.11 or higher**
   - Download: https://www.python.org/downloads/
   - Verify: `python --version`

2. **Git**
   - Download: https://git-scm.com/downloads
   - Verify: `git --version`

3. **GitHub CLI (gh)**
   - Download: https://cli.github.com/
   - Verify: `gh --version`

### Optional Software

- **Visual Studio Code** - Recommended IDE
- **Postman** - For API testing
- **Windows Terminal** - Better terminal experience

---

## Quick Setup

### Option 1: Automated Setup (Recommended)

**Windows Users:**

1. Double-click `PUSH-TO-GITHUB.bat`
2. Follow the authentication prompts
3. Wait for all branches to be created and pushed

**PowerShell Users:**

```powershell
# Run the setup script
.\setup-git-and-push.ps1
```

### Option 2: Manual Setup

Follow the detailed instructions in [MANUAL-GIT-SETUP.md](./MANUAL-GIT-SETUP.md)

---

## Automated Setup

The automated setup script will:

1. ✅ Authenticate with GitHub
2. ✅ Configure Git
3. ✅ Add remote repository
4. ✅ Create main branch with documentation
5. ✅ Create 4 feature branches
6. ✅ Push all branches to GitHub

### Running the Script

```powershell
# Navigate to project directory
cd L:\Showcase

# Run the setup script
.\setup-git-and-push.ps1
```

### What Happens During Setup

```
Step 1: GitHub Authentication
  → Launches GitHub CLI authentication
  → You'll authenticate via web browser
  → Login with theshriks account

Step 2: Configure Git
  → Sets user name and email
  → Configures repository settings

Step 3: Add Remote Repository
  → Adds GitHub remote
  → Verifies connection

Step 4: Create Main Branch
  → Adds documentation files
  → Commits and pushes to main

Step 5: Create Feature Branches
  → Creates nemo-backend branch
  → Creates nemo-bridge branch
  → Creates shrish-dev branch
  → Creates phase5-evaluation branch
  → Pushes all branches to GitHub

Step 6: Cleanup
  → Returns to main branch
  → Shows summary
```

---

## Manual Setup

If you prefer manual control or the automated script fails:

### Step 1: Authenticate

```powershell
gh auth login
```

Follow prompts:
- Choose: **GitHub.com**
- Choose: **HTTPS**
- Authenticate via **web browser**
- Login with **theshriks** account

### Step 2: Initialize Repository

```powershell
# Initialize Git
git init

# Configure Git
git config user.name "LokiAI Team"
git config user.email "team@lokiai.dev"

# Add remote
git remote add origin https://github.com/theshriks/LokiAI-v1.git
```

### Step 3: Push Main Branch

```powershell
# Add files
git add README.md
git add LokiAI-v1-PROJECT-DOCUMENTATION.md
git add LokiAI-v1.md
git add .gitignore

# Commit
git commit -m "docs: initial project documentation"

# Push
git branch -M main
git push -u origin main
```

### Step 4: Create Feature Branches

See [MANUAL-GIT-SETUP.md](./MANUAL-GIT-SETUP.md) for detailed branch creation instructions.

---

## Working with Branches

### List All Branches

```powershell
# Local branches
git branch

# Remote branches
git branch -r

# All branches
git branch -a
```

### Switch Branches

```powershell
# Switch to a branch
git checkout branch-name

# Examples:
git checkout main
git checkout phase5-evaluation
git checkout nemo-backend
```

### Pull Latest Changes

```powershell
# Pull current branch
git pull

# Pull specific branch
git pull origin branch-name
```

### Create New Branch

```powershell
# Create and switch to new branch
git checkout -b new-feature-branch

# Push new branch
git push -u origin new-feature-branch
```

---

## Running the Application

### Installation

```powershell
# Navigate to project directory
cd L:\Showcase

# Switch to desired branch (e.g., phase5-evaluation)
git checkout phase5-evaluation

# Navigate to the actual code directory
cd LokiAI-v01-feat-phase4-storage-phase5-evaluation\LokiAI-v01-feat-phase4-storage-phase5-evaluation

# Create virtual environment
python -m venv .venv

# Activate virtual environment
.venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"
```

### Start Server

```powershell
# Start development server
uvicorn app.main:app --reload
```

The server will start at: http://127.0.0.1:8000

### Access API Documentation

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

### Test API

```powershell
# Health check
curl http://127.0.0.1:8000/health

# List projects (with auth)
curl -H "Authorization: Bearer dev-token-user-1" http://127.0.0.1:8000/projects
```

---

## Running Tests

### Run All Tests

```powershell
# Activate virtual environment
.venv\Scripts\activate

# Run all tests
pytest -vv
```

### Run Specific Tests

```powershell
# Run specific test file
pytest tests/test_projects_api.py -vv

# Run specific test
pytest tests/test_projects_api.py::test_create_project_success -vv
```

### Run with Coverage

```powershell
# Run tests with coverage report
pytest --cov=app --cov-report=html

# Open coverage report
start htmlcov/index.html
```

### Expected Results

```
✅ 102 tests should pass
⚠️ 5 warnings (websockets deprecation - safe to ignore)
```

---

## Troubleshooting

### GitHub Authentication Issues

**Problem:** `gh auth login` fails

**Solution:**
```powershell
# Logout and login again
gh auth logout
gh auth login

# Or use token
gh auth login --with-token < token.txt
```

### Git Push Rejected

**Problem:** Push is rejected due to conflicts

**Solution:**
```powershell
# Pull latest changes
git pull origin branch-name

# Resolve conflicts if any
# Then push again
git push origin branch-name
```

### Python Version Issues

**Problem:** Wrong Python version

**Solution:**
```powershell
# Check Python version
python --version

# Use specific Python version
py -3.11 -m venv .venv
```

### Virtual Environment Issues

**Problem:** Cannot activate virtual environment

**Solution:**
```powershell
# Enable script execution (run as Administrator)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then activate
.venv\Scripts\activate
```

### Port Already in Use

**Problem:** Port 8000 is already in use

**Solution:**
```powershell
# Use different port
uvicorn app.main:app --reload --port 8001

# Or kill process using port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Import Errors

**Problem:** Module not found errors

**Solution:**
```powershell
# Reinstall dependencies
pip install -e ".[dev]" --force-reinstall

# Or upgrade pip first
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### Test Failures

**Problem:** Tests are failing

**Solution:**
```powershell
# Clear pytest cache
pytest --cache-clear

# Run tests with verbose output
pytest -vv -s

# Check if in correct directory
pwd  # Should be in the project root with tests/ folder
```

---

## Environment Variables

### Optional Configuration

Create a `.env` file in the project root:

```env
# Application
APP_NAME=LokiAI / NeMo Bridge Backend
ENVIRONMENT=development

# Storage
UPLOAD_DIR=./uploads
CHECKPOINT_DIR=./checkpoints

# Inference Backend
INFERENCE_BACKEND=disabled
# INFERENCE_BACKEND=vllm
# VLLM_BASE_URL=http://localhost:8000
# VLLM_MODEL_NAME=meta-llama/Llama-2-7b-hf
# VLLM_API_KEY=your-api-key
# VLLM_TIMEOUT_SECONDS=30.0

# Evaluation Backend
EVALUATION_BACKEND=local
# EVALUATION_BACKEND=disabled

# ShrikDB (not implemented)
# SHRIKDB_URL=
# SHRIKDB_CLIENT_ID=
# SHRIKDB_CLIENT_KEY=
```

---

## Quick Reference

### Common Commands

```powershell
# Check current branch
git branch --show-current

# View commit history
git log --oneline --graph --all

# Check repository status
git status

# View remote repository
git remote -v

# Fetch all branches
git fetch --all

# Clean untracked files (careful!)
git clean -fd
```

### API Authentication Tokens

```bash
# User 1
Authorization: Bearer dev-token-user-1

# User 2
Authorization: Bearer dev-token-user-2
```

### Useful URLs

- **Repository:** https://github.com/theshriks/LokiAI-v1
- **API Docs:** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/health

---

## Next Steps

1. ✅ Complete setup using automated or manual method
2. ✅ Verify all branches are pushed to GitHub
3. ✅ Switch to `phase5-evaluation` branch
4. ✅ Install dependencies
5. ✅ Run tests to verify setup
6. ✅ Start development server
7. ✅ Test API endpoints
8. ✅ Read full documentation

---

## Additional Resources

- **[LokiAI-v1-PROJECT-DOCUMENTATION.md](./LokiAI-v1-PROJECT-DOCUMENTATION.md)** - Complete technical docs
- **[LokiAI-v1.md](./LokiAI-v1.md)** - Product requirements
- **[MANUAL-GIT-SETUP.md](./MANUAL-GIT-SETUP.md)** - Detailed Git setup
- **[README.md](./README.md)** - Project overview

---

## Support

For questions or issues, contact the LokiAI development team through **authorized channels only**.

---

**⚠️ REMEMBER: This is a confidential project!**

**Last Updated:** April 28, 2026  
**Version:** 1.0
