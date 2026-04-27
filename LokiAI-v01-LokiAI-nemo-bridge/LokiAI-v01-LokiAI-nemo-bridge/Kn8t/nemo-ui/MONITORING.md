# NeMo UI Monitoring Tools

This directory contains several monitoring and logging tools to help you see exactly what's happening in your NeMo UI application in real-time.

## 🚀 Quick Start

Make sure both backend and frontend are running:

```bash
# Terminal 1: Start Backend
cd nemo-ui/backend
python main.py

# Terminal 2: Start Frontend  
cd nemo-ui/frontend
npm run dev

# Terminal 3: Run monitoring (choose one)
cd nemo-ui
python monitor.py        # Detailed real-time monitoring
python dashboard.py      # Live dashboard view
python log-viewer.py     # Process logs viewer
```

## 📊 Available Tools

### 1. `monitor.py` - Comprehensive Real-Time Monitor

**What it shows:**
- ✅ Service health checks every 30 seconds
- 🔌 WebSocket GPU data stream (every 1.5s)
- 🌐 Frontend accessibility checks
- 📈 GPU utilization changes and trends
- 📊 Statistics summary every minute
- 🎯 Error tracking and connection status

**Sample Output:**
```
[15:30:45.123] SUCCESS WEBSOCKET  ✅ WebSocket connected
[15:30:45.125] INFO    WEBSOCKET  📊 Received GPU data
                        GPU Count: 4
                        Dev Mode: True
                        Timestamp: 15:30:45
                        Message #: 1
[15:30:46.640] DEBUG   WEBSOCKET  🔄 GPU utilization changes:
                        Changes: GPU0: 73.2% → 65.8% ↘️, GPU2: 56.4% → 74.1% ↗️
[15:30:47.155] SUCCESS HEALTH     ✅ Health check #1
                        Response Time: 125.5ms
                        Status: ok
                        GPU Count: 1
                        Dev Mode: True
```

### 2. `dashboard.py` - Live Dashboard

**What it shows:**
- 🎯 Real-time dashboard that refreshes every 2 seconds
- 📊 System status overview (uptime, connection status)
- 🔢 Live statistics counters
- 📈 GPU utilization bars with live data
- 🏥 Latest health check results
- 📋 Recent activity log (last 10 events)

**Sample Dashboard:**
```
🚀 NeMo UI Live Dashboard
================================================================================
⏱️  Uptime: 0h 5m 23s
🔗 Backend: Online | Frontend: Online | WebSocket: Connected

📊 Statistics:
   Health Checks: 12
   WebSocket Messages: 187
   Frontend Requests: 8
   Total Errors: 0

🎯 Latest GPU Data:
   Timestamp: 15:35:42
   GPU Count: 4
   Dev Mode: True
   GPU Utilization:
     GPU 0: ████████████░░░░░░░░  65.2% |  72.1°C |  456W
     GPU 1: ██████████████░░░░░░  73.8% |  78.3°C |  523W
     GPU 2: ████████░░░░░░░░░░░░  42.1% |  69.7°C |  312W
     GPU 3: ████████████████░░░░  82.4% |  81.2°C |  634W

🏥 Latest Health Check:
   Timestamp: 15:35:40
   Response Time: 98.3ms
   NeMo Version: 2.8.0rc0
   PyTorch Version: 2.5.1+cu121
   CUDA Available: True
   GPU Count: 1

📋 Recent Activity (Last 10):
   15:35:42 ✅ WebSocket   GPU Data Received (gpu_count=4, dev_mode=True)
   15:35:40 ✅ Backend     Health Check (response_time=98.3ms, nemo_version=2.8.0rc0)
   15:35:38 ✅ Frontend    Access Check (response_time=45.2ms, content_size=912 bytes)
```

### 3. `log-viewer.py` - Process Logs Viewer

**What it shows:**
- 🚀 Backend uvicorn server logs
- 🌐 Frontend Vite development server logs  
- 📊 System status checks
- 👤 Simulated user activity
- 🔄 Process restart notifications

### 4. `test-endpoints.py` - One-time Verification

**What it does:**
- ✅ Tests health endpoint
- ✅ Tests WebSocket connection
- ✅ Tests frontend accessibility
- 📊 Provides pass/fail summary

## 🎯 What Each Tool Is Best For

| Tool | Best For | Update Frequency |
|------|----------|------------------|
| `monitor.py` | **Development & debugging** - See detailed real-time activity | Real-time |
| `dashboard.py` | **Operations monitoring** - Quick status overview | 2 seconds |
| `log-viewer.py` | **Process debugging** - See actual server logs | Real-time |
| `test-endpoints.py` | **Quick verification** - One-time health check | On-demand |

## 🔍 What You'll See

### Backend Activity
- FastAPI server startup
- Health endpoint requests
- WebSocket connections/disconnections
- GPU data generation (dev mode)
- CORS handling
- Error responses

### Frontend Activity  
- Vite development server startup
- Hot module replacement (HMR)
- Asset compilation
- Browser connections
- Route navigation
- API calls to backend

### WebSocket Activity
- Connection establishment
- GPU data streaming every 1.5 seconds
- Reconnection attempts on failure
- Data parsing and validation
- Real-time utilization changes

### System Activity
- Port availability checks
- Service health monitoring
- Response time measurements
- Error rate tracking
- Connection status changes

## 🚨 Common Issues You'll Spot

1. **WebSocket Disconnections**: Look for reconnection attempts
2. **Backend Errors**: Health check failures or 500 responses
3. **Frontend Build Issues**: Vite compilation errors
4. **CORS Problems**: Cross-origin request blocks
5. **Port Conflicts**: Services failing to bind to ports

## 💡 Tips

- Run `monitor.py` during development to catch issues early
- Use `dashboard.py` for demos or when showing the system to others
- Check `test-endpoints.py` first if something seems broken
- The tools work best when both backend and frontend are already running
- All tools handle service restarts gracefully with auto-reconnection

## 🎬 Example Workflow

```bash
# 1. Start your services
cd nemo-ui/backend && python main.py &
cd nemo-ui/frontend && npm run dev &

# 2. Verify everything works
cd nemo-ui && python test-endpoints.py

# 3. Monitor during development
python monitor.py

# 4. Show live dashboard during demos
python dashboard.py
```

These tools give you complete visibility into your NeMo UI application, making debugging and monitoring much easier!