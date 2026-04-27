# Smoke Test Quick Start Guide

## TL;DR

```bash
# Linux/Mac
cd nemo-ui
chmod +x run_smoke_test.sh
./run_smoke_test.sh

# Windows (PowerShell)
cd nemo-ui
.\run_smoke_test.ps1

# Windows (CMD)
cd nemo-ui
run_smoke_test.bat

# Manual
cd nemo-ui
docker-compose up --build -d
sleep 60
python smoke_test.py
```

## What It Tests

✅ Docker services running  
✅ API documentation accessible  
✅ Checkpoint filesystem operations  
✅ Settings persistence  
✅ API key verification  
✅ System commands  
✅ TypeScript compilation  
✅ Backend test suite  
✅ Health checks  

## Expected Result

```
Results: 12/12 checks passed
```

## If Tests Fail

1. **Check Docker is running**: `docker ps`
2. **Check service logs**: `docker-compose logs backend`
3. **Check service health**: `curl http://localhost:8000/health`
4. **Restart services**: `docker-compose restart`

## Requirements

- Docker Desktop running
- Python 3.8+
- Node.js (for TypeScript check)
- Port 8000 available

## Time Required

⏱️ Approximately 2-3 minutes

## Exit Codes

- `0` = All tests passed ✅
- `1` = Some tests failed ❌
- `130` = Interrupted by user

## Next Steps After Success

1. ✅ All smoke tests passed
2. 🚀 System is production-ready
3. 📦 Ready for deployment

## Troubleshooting

### "Docker is not running"
→ Start Docker Desktop and wait for it to be ready

### "Port 8000 already in use"
→ Change port in `docker-compose.yml` and `smoke_test.py`

### "Services unhealthy"
→ Check logs: `docker-compose logs`

### "TypeScript errors"
→ Run: `cd frontend && npm run tsc -- --noEmit`

### "Backend tests failing"
→ Run: `cd backend && pytest tests/ -v`

## CI/CD Integration

Add to your pipeline:

```yaml
- name: Run Smoke Test
  run: |
    cd nemo-ui
    docker-compose up --build -d
    sleep 60
    python smoke_test.py
```

## Manual Verification

If automated test fails, manually verify:

1. Open http://localhost:8000
2. Check /docs endpoint
3. Navigate to Checkpoints page
4. Try deleting a checkpoint
5. Toggle a setting
6. Run system commands in terminal

## Support

For detailed information, see `SMOKE_TEST_README.md`
