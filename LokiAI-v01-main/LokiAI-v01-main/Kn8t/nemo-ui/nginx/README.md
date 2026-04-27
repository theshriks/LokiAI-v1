# Nginx Reverse Proxy Configuration

This directory contains the nginx configuration for the NeMo UI reverse proxy.

## Overview

The nginx reverse proxy serves as the single entry point for the NeMo UI application, routing requests to the appropriate backend or frontend services.

## Configuration

The `nginx.conf` file defines:

1. **Upstream Servers**:
   - `backend`: Routes to backend:8000 (FastAPI service)
   - `frontend`: Routes to frontend:80 (React SPA)

2. **Routing Rules**:
   - `/api/*` → Backend service (API endpoints)
   - `/ws/*` → Backend service (WebSocket connections)
   - `/docs` → Backend service (Swagger documentation)
   - `/openapi.json` → Backend service (OpenAPI schema)
   - `/*` → Frontend service (React SPA)
   - `/health` → Nginx health check endpoint

3. **Static Asset Caching**:
   - JS, CSS, images, fonts: 1 year cache with `public, immutable` headers
   - Applies to: `.js`, `.css`, `.png`, `.jpg`, `.jpeg`, `.gif`, `.ico`, `.svg`, `.woff`, `.woff2`, `.ttf`, `.eot`

4. **WebSocket Support**:
   - Proper upgrade headers for WebSocket connections
   - Long timeouts (7 days) for persistent connections

5. **Timeouts**:
   - API requests: 300 seconds (5 minutes) for long-running operations
   - WebSocket: 7 days for persistent connections

## Testing

### Unit Tests

Run unit tests that verify the nginx configuration structure:

```bash
cd nemo-ui
pytest backend/tests/test_nginx_routing.py::TestNginxConfigurationStructure -v
```

These tests verify:
- Configuration file exists
- Required upstream servers are defined
- Required location blocks are present
- WebSocket upgrade headers are configured
- Static asset caching is configured

### Integration Tests

Run integration tests that verify nginx routing behavior with running services:

```bash
# Start all services
cd nemo-ui
docker-compose up -d

# Wait for services to be healthy
sleep 10

# Run integration tests
pytest backend/tests/test_nginx_routing.py::TestNginxRouting -v

# Stop services
docker-compose down
```

These tests verify:
- **Property 31**: API routes proxy to backend
- **Property 32**: Non-API routes proxy to frontend
- **Property 33**: WebSocket connections proxy correctly
- **Property 34**: Static assets include cache headers

Note: Integration tests are skipped by default. Remove the `skipif` decorator in the test file to run them.

## Docker Compose Integration

The nginx service is defined in `docker-compose.yml`:

```yaml
nginx:
  image: nginx:alpine
  container_name: nemo-nginx
  ports:
    - "8000:80"
  volumes:
    - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
  depends_on:
    backend:
      condition: service_healthy
    frontend:
      condition: service_healthy
  healthcheck:
    test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost:80/health"]
    interval: 30s
    timeout: 3s
    retries: 3
    start_period: 5s
  networks:
    - nemo-network
  restart: unless-stopped
```

## Accessing the Application

Once all services are running:

- **Application**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Troubleshooting

### Check nginx logs

```bash
docker-compose logs nginx
```

### Verify nginx configuration syntax

```bash
docker-compose exec nginx nginx -t
```

### Reload nginx configuration

```bash
docker-compose exec nginx nginx -s reload
```

### Check upstream connectivity

```bash
# Test backend connectivity
docker-compose exec nginx wget -O- http://backend:8000/api/health

# Test frontend connectivity
docker-compose exec nginx wget -O- http://frontend:80/
```

## Requirements Validation

This configuration validates the following requirements:

- **Requirement 15.1**: Routes `/api/*` to backend service ✓
- **Requirement 15.2**: Routes all other requests to frontend ✓
- **Requirement 15.3**: Serves static assets with caching headers ✓
- **Requirement 15.4**: Proxies WebSocket connections ✓
- **Requirement 15.5**: Docker-compose defines nginx service ✓

## Properties Validated

- **Property 31**: API Routes Proxy to Backend
- **Property 32**: Non-API Routes Proxy to Frontend
- **Property 33**: WebSocket Connections Proxy Correctly
- **Property 34**: Static Assets Include Cache Headers
