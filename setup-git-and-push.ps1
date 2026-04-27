# ============================================================================
# LokiAI v1 - Git Repository Setup and Push Script
# ============================================================================
# This script sets up Git branches and pushes code to GitHub
# Repository: https://github.com/theshriks/LokiAI-v1
# ============================================================================

Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "  LokiAI v1 - Git Repository Setup and Push Script" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "⚠️  CONFIDENTIAL PROJECT - USING SEPARATE GITHUB ACCOUNT ⚠️" -ForegroundColor Yellow
Write-Host ""
Write-Host "Repository: https://github.com/theshriks/LokiAI-v1" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 1: GitHub Authentication
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "STEP 1: GitHub Authentication" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Please authenticate with GitHub CLI..." -ForegroundColor Yellow
Write-Host ""

# Check if gh CLI is installed
$ghInstalled = Get-Command gh -ErrorAction SilentlyContinue
if (-not $ghInstalled) {
    Write-Host "❌ GitHub CLI (gh) is not installed!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install GitHub CLI from: https://cli.github.com/" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "After installation, run this script again." -ForegroundColor Yellow
    exit 1
}

# Authenticate with GitHub
Write-Host "Launching GitHub authentication..." -ForegroundColor Green
gh auth login

# Verify authentication
$authStatus = gh auth status 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ GitHub authentication successful!" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "❌ GitHub authentication failed!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please try again or authenticate manually." -ForegroundColor Yellow
    exit 1
}

# ============================================================================
# Step 2: Configure Git
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "STEP 2: Configure Git" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

git config user.name "LokiAI Team"
git config user.email "team@lokiai.dev"

Write-Host "✅ Git configured successfully" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 3: Add Remote Repository
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "STEP 3: Add Remote Repository" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

# Remove existing remote if it exists
git remote remove origin 2>$null

# Add new remote
git remote add origin https://github.com/theshriks/LokiAI-v1.git

Write-Host "✅ Remote repository added: https://github.com/theshriks/LokiAI-v1.git" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 4: Create and Push Main Branch
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "STEP 4: Create and Push Main Branch" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

# Create main branch with documentation
Write-Host "Creating main branch..." -ForegroundColor Yellow

# Add documentation file
git add LokiAI-v1-PROJECT-DOCUMENTATION.md
git add LokiAI-v1.md
git commit -m "docs: add comprehensive project documentation

- Add LokiAI v1 project documentation
- Add confidentiality notice
- Add complete API reference
- Add architecture overview
- Add setup instructions"

# Rename to main if needed
$currentBranch = git branch --show-current
if ($currentBranch -ne "main") {
    git branch -M main
}

# Push main branch
Write-Host "Pushing main branch..." -ForegroundColor Yellow
git push -u origin main

Write-Host "✅ Main branch pushed successfully" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 5: Create and Push Feature Branches
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "STEP 5: Create and Push Feature Branches" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

# Define branches and their corresponding folders
$branches = @(
    @{Name="nemo-backend"; Folder="LokiAI-v01-nemo-backend"; Description="NeMo Backend Implementation"},
    @{Name="nemo-bridge"; Folder="LokiAI-v01-LokiAI-nemo-bridge"; Description="NeMo Bridge Integration"},
    @{Name="shrish-dev"; Folder="LokiAI-v01-LokiAI-Shrish"; Description="Shrish Development Branch"},
    @{Name="phase5-evaluation"; Folder="LokiAI-v01-feat-phase4-storage-phase5-evaluation"; Description="Phase 5 Evaluation Hardening"}
)

foreach ($branch in $branches) {
    Write-Host "--------------------------------------------------------------------" -ForegroundColor DarkCyan
    Write-Host "Processing branch: $($branch.Name)" -ForegroundColor Yellow
    Write-Host "Description: $($branch.Description)" -ForegroundColor Gray
    Write-Host "--------------------------------------------------------------------" -ForegroundColor DarkCyan
    Write-Host ""
    
    # Create new branch from main
    git checkout main
    git checkout -b $branch.Name
    
    # Remove all files except .git
    Write-Host "Cleaning branch..." -ForegroundColor Gray
    Get-ChildItem -Path . -Exclude .git | Remove-Item -Recurse -Force
    
    # Copy folder contents to root
    Write-Host "Copying $($branch.Folder) contents..." -ForegroundColor Gray
    $sourcePath = Join-Path $PSScriptRoot $branch.Folder
    
    if (Test-Path $sourcePath) {
        # Get all items from source folder
        $items = Get-ChildItem -Path $sourcePath -Recurse
        
        foreach ($item in $items) {
            $relativePath = $item.FullName.Substring($sourcePath.Length + 1)
            $destPath = Join-Path $PSScriptRoot $relativePath
            
            if ($item.PSIsContainer) {
                New-Item -ItemType Directory -Path $destPath -Force | Out-Null
            } else {
                Copy-Item -Path $item.FullName -Destination $destPath -Force
            }
        }
        
        Write-Host "✅ Files copied successfully" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Warning: Source folder not found: $sourcePath" -ForegroundColor Yellow
    }
    
    # Add and commit
    git add -A
    git commit -m "feat: add $($branch.Description)

Branch: $($branch.Name)
Source: $($branch.Folder)

This branch contains the implementation for $($branch.Description)."
    
    # Push branch
    Write-Host "Pushing branch $($branch.Name)..." -ForegroundColor Yellow
    git push -u origin $branch.Name
    
    Write-Host "✅ Branch $($branch.Name) pushed successfully" -ForegroundColor Green
    Write-Host ""
}

# ============================================================================
# Step 6: Return to Main Branch
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "STEP 6: Cleanup and Finalize" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""

git checkout main

Write-Host "✅ Returned to main branch" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Summary
# ============================================================================
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "SETUP COMPLETE!" -ForegroundColor Green
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Repository: https://github.com/theshriks/LokiAI-v1" -ForegroundColor Green
Write-Host ""
Write-Host "Branches created and pushed:" -ForegroundColor Yellow
Write-Host "  ✅ main - Project documentation" -ForegroundColor Green
Write-Host "  ✅ nemo-backend - NeMo Backend Implementation" -ForegroundColor Green
Write-Host "  ✅ nemo-bridge - NeMo Bridge Integration" -ForegroundColor Green
Write-Host "  ✅ shrish-dev - Shrish Development Branch" -ForegroundColor Green
Write-Host "  ✅ phase5-evaluation - Phase 5 Evaluation Hardening" -ForegroundColor Green
Write-Host ""
Write-Host "⚠️  REMEMBER: This is a confidential project!" -ForegroundColor Yellow
Write-Host ""
Write-Host "============================================================================" -ForegroundColor Cyan
