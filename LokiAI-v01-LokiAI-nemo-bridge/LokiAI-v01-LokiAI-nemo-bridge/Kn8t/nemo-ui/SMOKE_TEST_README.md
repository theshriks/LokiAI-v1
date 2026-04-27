# NeMo UI Smoke Test Suite

## Overview

The automated smoke test suite validates all critical functionality of the NeMo UI Phase 5 deployment. It performs 12 comprehensive checks to ensure the system is production-ready.

## Prerequisites

1. **Docker Desktop** must be running
2. **Python 3.8+** installed
3. **Node.js and npm** installed (for TypeScript check)
4. **Required Python packages**:
   ```bash
   pip install requests
   ```

## Running the Smoke Test

### Option 1: With Services Already Running

If you already have the services running via `docker-compose up`:

```bash
python smoke_test.py
```

### Option 2: Start Services and Test

```bash
# Start services
cd nemo-ui
docker-compose up --build -d

# Wait for services to be healthy (30-60 seconds)
sleep 60

# Run smoke test
python smoke_test.py
```

### Option 3: Full Clean Test

```bash
# Stop any existing services
docker-compose down

# Start fresh
docker-compose up --build -d

# Wait for health checks
sleep 60

# Run smoke test
python smoke_test.py

# View results
echo $?  # 0 = all passed, 1 = some failed
```

## Test Checks

The smoke test performs the following 12 checks:

### Check 1: Docker Services
- **Validates**: All services (backend, frontend, nginx) are running
- **Requirements**: 19.1, 23.1, 23.6

### Check 2: Swagger Documentation
- **Validates**: `/docs` endpoint returns Swagger UI
- **Requirements**: 19.2

### Check 3: Checkpoint Discovery
- **Validates**: Checkpoints page lists real files from filesystem
- **Requirements**: 19.3, 1.1, 1.2

### Check 4: Checkpoint Deletion
- **Validates**: Checkpoint deletion removes file from disk and UI
- **Requirements**: 19.4, 2.3, 2.4

### Check 5: NGC Download (Optional)
- **Validates**: NGC pull endpoint is functional
- **Requirements**: 19.5, 3.1
- **Note**: Skipped if NGC_API_KEY is not configured

### Check 6: Settings Persistence
- **Validates**: Settings toggle sends PATCH request and persists change
- **Requirements**: 19.6, 5.2, 5.6

### Check 7: HuggingFace Token Verification
- **Validates**: HF token verification returns real username or error
- **Requirements**: 19.7, 6.2

### Check 8: System Status Command
- **Validates**: System terminal status command returns real JSON
- **Requirements**: 19.8, 8.2, 8.3, 8.4

### Check 9: GPU Command
- **Validates**: System terminal gpu command returns real GPU data
- **Requirements**: 19.9, 9.2, 9.3

### Check 10: TypeScript Compilation
- **Validates**: `npm run tsc --noEmit` produces zero errors
- **Requirements**: 19.10, 18.1

### Check 11: Backend Tests
- **Validates**: `pytest backend/tests/ -v` passes all tests
- **Requirements**: 19.11, 17.6

### Check 12: Health Checks
- **Validates**: All services have green health checks
- **Requirements**: 19.12, 16.1

## Expected Output

```
[12:34:56] INFO: ============================================================
[12:34:56] INFO: NeMo UI Phase 5 - Automated Smoke Test Suite
[12:34:56] INFO: ============================================================
[12:34:56] INFO: Check 1: Verifying Docker services are running...
[12:34:56] SUCCESS: Check 1: Docker Services: ✓ PASS All services running: backend, frontend, nginx
[12:34:57] INFO: Check 2: Verifying Swagger documentation endpoint...
[12:34:57] SUCCESS: Check 2: Swagger Docs: ✓ PASS Swagger UI accessible
...
[12:35:30] INFO: ============================================================
[12:35:30] INFO: Test Summary
[12:35:30] INFO: ============================================================
✓ Check 1: Docker Services
✓ Check 2: Swagger Docs
✓ Check 3: Checkpoint Discovery
✓ Check 4: Checkpoint Deletion
✓ Check 5: NGC Download
✓ Check 6: Settings Persistence
✓ Check 7: HF Token Verification
✓ Check 8: System Status
✓ Check 9: GPU Command
✓ Check 10: TypeScript Compile
✓ Check 11: Backend Tests
✓ Check 12: Health Checks
[12:35:30] INFO: ============================================================
[12:35:30] SUCCESS: Results: 12/12 checks passed
[12:35:30] INFO: ============================================================
```

## Troubleshooting

### Docker Not Running
```
ERROR: Check 1: Docker Services: ✗ FAIL Error: ...
```
**Solution**: Start Docker Desktop and wait for it to be ready.

### Services Not Healthy
```
ERROR: Check 12: Health Checks: ✗ FAIL Some services unhealthy
```
**Solution**: Check service logs:
```bash
docker-compose logs backend
docker-compose logs frontend
docker-compose logs nginx
```

### TypeScript Errors
```
ERROR: Check 10: TypeScript Compile: ✗ FAIL Found X TypeScript errors
```
**Solution**: Run TypeScript compiler to see errors:
```bash
cd frontend
npm run tsc -- --noEmit
```

### Backend Tests Failing
```
ERROR: Check 11: Backend Tests: ✗ FAIL Some tests failed
```
**Solution**: Run tests manually to see failures:
```bash
cd backend
pytest tests/ -v
```

### Port Already in Use
If port 8000 is already in use, modify `docker-compose.yml`:
```yaml
nginx:
  ports:
    - "8001:80"  # Change from 8000 to 8001
```

Then update `smoke_test.py`:
```python
self.base_url = "http://localhost:8001"
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Smoke Test

on: [push, pull_request]

jobs:
  smoke-test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v2
      
      - name: Start services
        run: |
          cd nemo-ui
          docker-compose up --build -d
          sleep 60
      
      - name: Run smoke test
        run: |
          cd nemo-ui
          python smoke_test.py
      
      - name: Cleanup
        if: always()
        run: |
          cd nemo-ui
          docker-compose down
```

## Exit Codes

- **0**: All checks passed
- **1**: One or more checks failed
- **130**: Test interrupted by user (Ctrl+C)

## Notes

- The smoke test creates temporary checkpoint files for testing
- Settings may be modified during the test (dev_mode toggle)
- The test is non-destructive and cleans up after itself
- Check 5 (NGC Download) is optional and skipped if no NGC API key is configured
- Total runtime: approximately 2-3 minutes

## Requirements Validation

This smoke test validates the following requirements from the Phase 5 specification:

- **Requirement 19**: Smoke Test Automation (19.1-19.13)
- **Requirement 1**: Checkpoint Filesystem Discovery
- **Requirement 2**: Checkpoint Deletion
- **Requirement 3**: NGC Model Download
- **Requirement 5**: Settings Persistence
- **Requirement 6**: API Key Verification
- **Requirement 8**: System Terminal Status Command
- **Requirement 9**: System Terminal GPU Command
- **Requirement 16**: Health Check Endpoints
- **Requirement 17**: Backend Service Tests
- **Requirement 18**: TypeScript Type Safety
