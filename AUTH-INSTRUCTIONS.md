# 🔐 GitHub Authentication Instructions

## Current Status

✅ Git repository initialized  
✅ Files committed  
✅ Remote added: https://github.com/theshriks/LokiAI-v1.git  
❌ Need to authenticate with 'theshriks' GitHub account

---

## Quick Fix - Choose One Method

### Method 1: Personal Access Token (Recommended)

1. **Generate Token:**
   - Go to: https://github.com/settings/tokens
   - Click "Generate new token (classic)"
   - Give it a name: "LokiAI-v1-push"
   - Select scope: ✅ **repo** (full control)
   - Click "Generate token"
   - **COPY THE TOKEN** (you won't see it again!)

2. **Update Remote URL:**
   ```bash
   git remote set-url origin https://YOUR_TOKEN@github.com/theshriks/LokiAI-v1.git
   ```
   Replace `YOUR_TOKEN` with the token you copied

3. **Push:**
   ```bash
   git push -u origin main
   ```

### Method 2: Git Credential Manager (Windows)

1. **Clear old credentials:**
   ```bash
   git credential-manager erase https://github.com
   ```

2. **Push (will prompt for login):**
   ```bash
   git push -u origin main
   ```
   
3. **Login with 'theshriks' account** when prompted

### Method 3: SSH Key (Most Secure)

1. **Generate SSH key:**
   ```bash
   ssh-keygen -t ed25519 -C "your_email@example.com"
   ```

2. **Add to GitHub:**
   - Copy public key: `cat ~/.ssh/id_ed25519.pub`
   - Go to: https://github.com/settings/keys
   - Click "New SSH key"
   - Paste and save

3. **Update remote:**
   ```bash
   git remote set-url origin git@github.com:theshriks/LokiAI-v1.git
   ```

4. **Push:**
   ```bash
   git push -u origin main
   ```

---

## After Authentication

Once authenticated, run:

```bash
git push -u origin main
```

Then you'll see:

```
Enumerating objects: 12, done.
Counting objects: 100% (12/12), done.
Delta compression using up to 8 threads
Compressing objects: 100% (11/11), done.
Writing objects: 100% (12/12), 100.00 KiB | 10.00 MiB/s, done.
Total 12 (delta 0), reused 0 (delta 0), pack-reused 0
To https://github.com/theshriks/LokiAI-v1.git
 * [new branch]      main -> main
Branch 'main' set up to track remote branch 'main' from 'origin'.
```

✅ **SUCCESS!**

---

## Verify on GitHub

Visit: https://github.com/theshriks/LokiAI-v1

You should see:
- ✅ README.md with confidentiality notice
- ✅ All documentation files
- ✅ Setup scripts

---

## Next: Create Feature Branches

After main branch is pushed, you can create the other 4 branches manually or use the script.

**Manual method:**

```bash
# Branch 1: nemo-backend
git checkout -b nemo-backend
# Copy files from LokiAI-v01-nemo-backend/
git add -A
git commit -m "feat: add NeMo Backend Implementation"
git push -u origin nemo-backend

# Branch 2: nemo-bridge
git checkout main
git checkout -b nemo-bridge
# Copy files from LokiAI-v01-LokiAI-nemo-bridge/
git add -A
git commit -m "feat: add NeMo Bridge Integration"
git push -u origin nemo-bridge

# Branch 3: shrish-dev
git checkout main
git checkout -b shrish-dev
# Copy files from LokiAI-v01-LokiAI-Shrish/
git add -A
git commit -m "feat: add Shrish Development Branch"
git push -u origin shrish-dev

# Branch 4: phase5-evaluation
git checkout main
git checkout -b phase5-evaluation
# Copy files from LokiAI-v01-feat-phase4-storage-phase5-evaluation/
git add -A
git commit -m "feat: add Phase 5 Evaluation Hardening"
git push -u origin phase5-evaluation
```

---

## Need Help?

Current error: `Permission denied to lokixshrishi`

This means you're authenticated as the wrong user. Use one of the methods above to authenticate as 'theshriks'.

---

**Repository:** https://github.com/theshriks/LokiAI-v1  
**Status:** Ready to push (authentication needed)
