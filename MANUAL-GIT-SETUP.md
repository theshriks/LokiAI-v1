# Manual Git Setup Guide

## ⚠️ CONFIDENTIAL PROJECT - USING SEPARATE GITHUB ACCOUNT

**Repository:** https://github.com/theshriks/LokiAI-v1

---

## Prerequisites

1. **Git** installed on your system
2. **GitHub CLI (gh)** installed - Download from: https://cli.github.com/
3. Access to the GitHub account: `theshriks`

---

## Step-by-Step Manual Setup

### Step 1: Authenticate with GitHub

```powershell
# Authenticate with GitHub CLI
gh auth login

# Follow the prompts:
# - Choose: GitHub.com
# - Choose: HTTPS
# - Authenticate via web browser
# - Login with theshriks account credentials
```

### Step 2: Initialize Git Repository (if not already done)

```powershell
# Navigate to project directory
cd L:\Showcase

# Initialize Git
git init

# Configure Git
git config user.name "LokiAI Team"
git config user.email "team@lokiai.dev"
```

### Step 3: Add Remote Repository

```powershell
# Add remote
git remote add origin https://github.com/theshriks/LokiAI-v1.git

# Verify remote
git remote -v
```

### Step 4: Create Main Branch with Documentation

```powershell
# Add documentation files
git add LokiAI-v1-PROJECT-DOCUMENTATION.md
git add LokiAI-v1.md

# Commit
git commit -m "docs: add comprehensive project documentation"

# Rename to main (if needed)
git branch -M main

# Push main branch
git push -u origin main
```

### Step 5: Create and Push Feature Branches

#### Branch 1: nemo-backend

```powershell
# Create branch from main
git checkout main
git checkout -b nemo-backend

# Remove all files except .git
Get-ChildItem -Exclude .git | Remove-Item -Recurse -Force

# Copy nemo-backend folder contents to root
Copy-Item -Path "LokiAI-v01-nemo-backend\*" -Destination "." -Recurse -Force

# Add and commit
git add -A
git commit -m "feat: add NeMo Backend Implementation"

# Push branch
git push -u origin nemo-backend
```

#### Branch 2: nemo-bridge

```powershell
# Create branch from main
git checkout main
git checkout -b nemo-bridge

# Remove all files except .git
Get-ChildItem -Exclude .git | Remove-Item -Recurse -Force

# Copy nemo-bridge folder contents to root
Copy-Item -Path "LokiAI-v01-LokiAI-nemo-bridge\*" -Destination "." -Recurse -Force

# Add and commit
git add -A
git commit -m "feat: add NeMo Bridge Integration"

# Push branch
git push -u origin nemo-bridge
```

#### Branch 3: shrish-dev

```powershell
# Create branch from main
git checkout main
git checkout -b shrish-dev

# Remove all files except .git
Get-ChildItem -Exclude .git | Remove-Item -Recurse -Force

# Copy shrish-dev folder contents to root
Copy-Item -Path "LokiAI-v01-LokiAI-Shrish\*" -Destination "." -Recurse -Force

# Add and commit
git add -A
git commit -m "feat: add Shrish Development Branch"

# Push branch
git push -u origin shrish-dev
```

#### Branch 4: phase5-evaluation

```powershell
# Create branch from main
git checkout main
git checkout -b phase5-evaluation

# Remove all files except .git
Get-ChildItem -Exclude .git | Remove-Item -Recurse -Force

# Copy phase5-evaluation folder contents to root
Copy-Item -Path "LokiAI-v01-feat-phase4-storage-phase5-evaluation\*" -Destination "." -Recurse -Force

# Add and commit
git add -A
git commit -m "feat: add Phase 5 Evaluation Hardening"

# Push branch
git push -u origin phase5-evaluation
```

### Step 6: Return to Main Branch

```powershell
# Checkout main
git checkout main

# Verify all branches
git branch -a
```

---

## Verification

### Check All Branches

```powershell
# List local branches
git branch

# List remote branches
git branch -r

# List all branches
git branch -a
```

### Expected Output

```
* main
  nemo-backend
  nemo-bridge
  shrish-dev
  phase5-evaluation
  remotes/origin/main
  remotes/origin/nemo-backend
  remotes/origin/nemo-bridge
  remotes/origin/shrish-dev
  remotes/origin/phase5-evaluation
```

---

## Troubleshooting

### Authentication Issues

If you encounter authentication issues:

```powershell
# Re-authenticate
gh auth logout
gh auth login

# Or use personal access token
gh auth login --with-token < token.txt
```

### Push Rejected

If push is rejected:

```powershell
# Force push (use with caution)
git push -u origin branch-name --force
```

### Large Files

If you have large files:

```powershell
# Check file sizes
Get-ChildItem -Recurse | Sort-Object Length -Descending | Select-Object -First 20 Name, @{Name="Size(MB)";Expression={[math]::Round($_.Length/1MB,2)}}

# Consider using Git LFS for files > 50MB
git lfs install
git lfs track "*.bin"
git lfs track "*.pth"
git lfs track "*.safetensors"
```

---

## Branch Structure Summary

| Branch | Description | Source Folder |
|--------|-------------|---------------|
| `main` | Documentation and project overview | Root documentation files |
| `nemo-backend` | NeMo Backend Implementation | `LokiAI-v01-nemo-backend/` |
| `nemo-bridge` | NeMo Bridge Integration | `LokiAI-v01-LokiAI-nemo-bridge/` |
| `shrish-dev` | Shrish Development Branch | `LokiAI-v01-LokiAI-Shrish/` |
| `phase5-evaluation` | Phase 5 Evaluation Hardening | `LokiAI-v01-feat-phase4-storage-phase5-evaluation/` |

---

## Security Reminders

- ✅ This repository is on a separate GitHub account for confidentiality
- ✅ Do not share repository access outside authorized team
- ✅ Do not commit sensitive credentials or API keys
- ✅ Review `.gitignore` before committing
- ✅ All access is logged and monitored

---

## Quick Reference Commands

```powershell
# Check current branch
git branch --show-current

# Switch branches
git checkout branch-name

# Pull latest changes
git pull origin branch-name

# Push changes
git push origin branch-name

# View commit history
git log --oneline --graph --all

# View remote repository
git remote -v
```

---

**Last Updated:** April 28, 2026  
**Repository:** https://github.com/theshriks/LokiAI-v1
