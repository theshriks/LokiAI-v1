# User Action Monitoring Guide

## Overview
The `monitor_user_actions.py` script captures and logs every user interaction with the NeMo UI in real-time.

## What Gets Logged

### Frontend Actions
- Page views and navigation
- Button clicks (via API calls they trigger)
- Form submissions
- File uploads/downloads

### Backend API Calls
- Training job start/stop
- Checkpoint operations (list, download, delete)
- Model management
- Settings updates
- System status checks
- GPU monitoring
- Inference requests
- Log viewing

### Categorized Actions
Each action is automatically categorized:
- `TRAINING_START` - User started a training job
- `TRAINING_STOP` - User stopped a training job
- `CHECKPOINT_LIST` - User viewed checkpoints
- `CHECKPOINT_DELETE` - User deleted a checkpoint
- `CHECKPOINT_DOWNLOAD` - User downloaded from NGC/HuggingFace
- `SETTINGS_UPDATE` - User changed settings
- `SETTINGS_VIEW` - User viewed settings
- `MODEL_LIST` - User viewed models
- `INFERENCE_RUN` - User ran inference
- `SYSTEM_STATUS_CHECK` - Dashboard polling
- `GPU_STATUS_CHECK` - GPU monitoring
- `LOG_VIEW` - User viewed logs
- `PAGE_VIEW` - User navigated to a page

## Usage

### Start Monitoring
```bash
cd nemo-ui
python monitor_user_actions.py
```

### Stop Monitoring
Press `Ctrl+C` to stop and view session summary

### Output Format
```
[HH:MM:SS.mmm] ✓ METHOD /api/path                                    [200] → ACTION_CATEGORY
```

- `✓` = Success (2xx status)
- `✗` = Error (4xx/5xx status)
- `•` = Other status

### Example Output
```
[19:47:23.145] ✓ GET    /api/system/status                           [200] → SYSTEM_STATUS_CHECK
[19:47:25.892] ✓ GET    /api/checkpoints                             [200] → CHECKPOINT_LIST
[19:47:28.334] ✓ POST   /api/training/start                          [200] → TRAINING_START
[19:47:30.123] ✓ GET    /api/training/status                         [200] → TRAINING_STATUS_CHECK
[19:47:35.567] ✓ POST   /api/training/stop                           [200] → TRAINING_STOP
```

### Session Summary
When you stop monitoring (Ctrl+C), you'll see:
```
================================================================================
SESSION SUMMARY (Duration: 125.3s)
================================================================================

User Actions:
  SYSTEM_STATUS_CHECK            45 times
  CHECKPOINT_LIST                 8 times
  TRAINING_START                  2 times
  TRAINING_STOP                   2 times
  SETTINGS_UPDATE                 1 times
================================================================================
```

## Technical Details

### Log Sources
- **nginx** - HTTP requests from frontend
- **backend** - FastAPI/Uvicorn access logs and application logs

### Filtering
- Static assets (JS, CSS, images) are filtered out
- Routine health checks can be included/excluded
- Only meaningful user actions are displayed

### Requirements
- Docker services must be running
- Python 3.8+
- No additional dependencies needed

## Troubleshooting

### No logs appearing
- Ensure services are running: `docker compose ps`
- Check if logs are being generated: `docker compose logs backend`
- Verify you're in the `nemo-ui` directory

### Missing actions
- Some actions may be cached by the frontend
- WebSocket connections won't appear in HTTP logs
- Check backend logs directly: `docker compose logs -f backend`

## Advanced Usage

### Monitor specific service only
```bash
docker compose logs -f backend | grep -E "(GET|POST|PUT|DELETE|PATCH)"
```

### Save logs to file
```bash
python monitor_user_actions.py > user_actions_$(date +%Y%m%d_%H%M%S).log
```

### Filter specific actions
Modify the script's `categorize_api_call()` method to add custom categories or filtering logic.
