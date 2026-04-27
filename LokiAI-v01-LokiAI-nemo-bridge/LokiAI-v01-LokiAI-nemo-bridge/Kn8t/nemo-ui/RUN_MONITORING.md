# 🚀 How to Run NeMo UI Monitoring Scripts

## 📍 **IMPORTANT: Directory Location**

All monitoring scripts are located in the `nemo-ui` directory. You need to navigate there first before running them.

## 🎯 **Correct Way to Run Scripts**

### Option 1: Navigate to nemo-ui directory first (RECOMMENDED)
```bash
cd nemo-ui
python test-endpoints.py
python status.py
python monitor.py
python dashboard.py
python log-viewer.py
```

### Option 2: Run from parent directory with full path
```bash
# From L:\Kn8t directory
python nemo-ui/test-endpoints.py    # ✅ This works
python nemo-ui/monitor.py           # ✅ This works
python nemo-ui/dashboard.py         # ✅ This works

# But these need to be run from nemo-ui directory:
cd nemo-ui
python status.py                    # ✅ Now this works
python log-viewer.py                # ✅ Now this works
```

## 🔧 **Step-by-Step Instructions**

1. **Open PowerShell/Terminal**
2. **Navigate to the project directory:**
   ```bash
   cd L:\Kn8t\nemo-ui
   ```
3. **Run any monitoring script:**
   ```bash
   python status.py        # Quick status check
   python monitor.py       # Real-time monitoring
   python dashboard.py     # Live dashboard
   python test-endpoints.py # Endpoint verification
   ```

## 📊 **What Each Script Does**

| Script | Purpose | Best For |
|--------|---------|----------|
| `status.py` | Quick system check | First-time verification |
| `test-endpoints.py` | Endpoint testing | Quick health check |
| `monitor.py` | Real-time monitoring | Development & debugging |
| `dashboard.py` | Live visual dashboard | Demos & presentations |
| `log-viewer.py` | Process logs | Troubleshooting |

## 🎬 **Example Session**

```bash
# 1. Navigate to project
PS L:\Kn8t> cd nemo-ui

# 2. Quick status check
PS L:\Kn8t\nemo-ui> python status.py

# 3. If all good, start monitoring
PS L:\Kn8t\nemo-ui> python monitor.py

# 4. Or run dashboard in another terminal
PS L:\Kn8t\nemo-ui> python dashboard.py
```

## ⚠️ **Common Mistakes**

❌ **Wrong:** Running from NeMo-main directory
```bash
PS L:\Kn8t\NeMo-main> python log-viewer.py  # File not found!
```

❌ **Wrong:** Running from root directory without path
```bash
PS L:\Kn8t> python status.py  # File not found!
```

✅ **Correct:** Navigate to nemo-ui first
```bash
PS L:\Kn8t> cd nemo-ui
PS L:\Kn8t\nemo-ui> python status.py  # Works!
```

✅ **Correct:** Use full path from root
```bash
PS L:\Kn8t> python nemo-ui/test-endpoints.py  # Works!
```

## 🚀 **Quick Start Commands**

Copy and paste these commands:

```bash
# Navigate to project
cd L:\Kn8t\nemo-ui

# Quick verification
python test-endpoints.py

# Full status check
python status.py

# Start real-time monitoring
python monitor.py
```

That's it! All scripts should work perfectly once you're in the right directory.