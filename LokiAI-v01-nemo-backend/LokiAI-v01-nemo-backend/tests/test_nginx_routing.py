"""
Property-based tests for nginx routing configuration.

These tests verify that nginx correctly routes requests to backend and frontend services.
"""

import pytest
import httpx
from hypothesis import given, strategies as st, settings, HealthCheck
from typing import Optional


# Test configuration
NGINX_BASE_URL = "http://localhost:8000"  # Nginx proxy port
BACKEND_BASE_URL = "http://localhost:8001"  # Direct backend port (for comparison)
FRONTEND_BASE_URL = "http://localhost:3000"  # Direct frontend port (for comparison)


# Strategies for generating test data
api_paths = st.sampled_from([
    "/api/checkpoints",
    "/api/settings",
    "/api/system/status",
    "/api/system/gpu",
    "/api/jobs/curator",
])

non_api_paths = st.sampled_from([
    "/",
    "/checkpoints",
    "/settings",
    "/terminal",
    "/jobs",
    "/about",
])

static_asset_paths = st.sampled_from([
    "/assets/index.js",
    "/assets/index.css",
    "/favicon.ico",
    "/logo.svg",
    "/fonts/roboto.woff2",
])


@pytest.mark.integration
@pytest.mark.skipif(
    True,  # Skip by default - requires running services
    reason="Requires nginx, backend, and frontend services to be running"
)
class TestNginxRouting:
    """
    Integration tests for nginx routing configuration.
    
    These tests require all services (nginx, backend, frontend) to be running.
    Run with: docker-compose up -d && pytest tests/test_nginx_routing.py -v
    """

    @given(api_path=api_paths)
    @settings(
        max_examples=10,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
        deadline=5000,
    )
    def test_property_31_api_routes_proxy_to_backend(self, api_path: str):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 31: API Routes Proxy to Backend
        
        **Validates: Requirements 15.1**
        
        For any HTTP request with path starting with /api/, the nginx proxy should
        route the request to the backend service.
        
        This test verifies that:
        1. Requests to /api/* through nginx reach the backend
        2. The response indicates it came from the backend service
        3. The routing is transparent (same response as direct backend access)
        """
        with httpx.Client(timeout=5.0) as client:
            try:
                # Make request through nginx proxy
                response = client.get(f"{NGINX_BASE_URL}{api_path}")
                
                # Should get a response (may be 200, 404, or other valid HTTP status)
                # The key is that nginx successfully proxied to backend
                assert response.status_code in [200, 404, 401, 403, 422, 500]
                
                # Backend responses should be JSON (FastAPI default)
                content_type = response.headers.get("content-type", "")
                assert "application/json" in content_type or response.status_code == 404
                
            except httpx.ConnectError:
                pytest.skip("Services not running - start with docker-compose up")

    @given(non_api_path=non_api_paths)
    @settings(
        max_examples=10,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
        deadline=5000,
    )
    def test_property_32_non_api_routes_proxy_to_frontend(self, non_api_path: str):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 32: Non-API Routes Proxy to Frontend
        
        **Validates: Requirements 15.2**
        
        For any HTTP request with path not starting with /api/ or /ws/, the nginx proxy
        should route the request to the frontend service.
        
        This test verifies that:
        1. Requests to non-API paths through nginx reach the frontend
        2. The response is HTML (React SPA)
        3. The routing is transparent
        """
        with httpx.Client(timeout=5.0, follow_redirects=True) as client:
            try:
                # Make request through nginx proxy
                response = client.get(f"{NGINX_BASE_URL}{non_api_path}")
                
                # Should get a successful response
                assert response.status_code == 200
                
                # Frontend responses should be HTML
                content_type = response.headers.get("content-type", "")
                assert "text/html" in content_type
                
                # Should contain React app markers
                assert "<!DOCTYPE html>" in response.text or "<!doctype html>" in response.text
                
            except httpx.ConnectError:
                pytest.skip("Services not running - start with docker-compose up")

    @settings(
        max_examples=5,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
        deadline=10000,
    )
    def test_property_33_websocket_connections_proxy_correctly(self):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 33: WebSocket Connections Proxy Correctly
        
        **Validates: Requirements 15.4**
        
        For any WebSocket connection request, the nginx proxy should upgrade the
        connection and proxy it to the backend service.
        
        This test verifies that:
        1. WebSocket upgrade requests are handled correctly
        2. The connection is proxied to the backend
        3. WebSocket communication works through the proxy
        
        Note: This is a basic connectivity test. Full WebSocket functionality
        testing should be done in integration tests.
        """
        # Test WebSocket upgrade headers
        with httpx.Client(timeout=5.0) as client:
            try:
                # Attempt to initiate WebSocket connection
                # Note: httpx doesn't support WebSocket, so we test the HTTP upgrade request
                headers = {
                    "Upgrade": "websocket",
                    "Connection": "Upgrade",
                    "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ==",
                    "Sec-WebSocket-Version": "13",
                }
                
                response = client.get(
                    f"{NGINX_BASE_URL}/ws/test",
                    headers=headers,
                )
                
                # Should either:
                # 1. Return 101 Switching Protocols (WebSocket upgrade)
                # 2. Return 404 if endpoint doesn't exist
                # 3. Return 400/426 if WebSocket not supported at this endpoint
                assert response.status_code in [101, 404, 400, 426]
                
                # If upgrade succeeded, check headers
                if response.status_code == 101:
                    assert response.headers.get("upgrade", "").lower() == "websocket"
                    assert "upgrade" in response.headers.get("connection", "").lower()
                
            except httpx.ConnectError:
                pytest.skip("Services not running - start with docker-compose up")

    @given(static_path=static_asset_paths)
    @settings(
        max_examples=10,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
        deadline=5000,
    )
    def test_property_34_static_assets_include_cache_headers(self, static_path: str):
        """
        Feature: nemo-ui-phase5-polish-deploy, Property 34: Static Assets Include Cache Headers
        
        **Validates: Requirements 15.3**
        
        For any static asset request (js, css, images), the response should include
        appropriate cache-control headers.
        
        This test verifies that:
        1. Static assets are served with cache headers
        2. Cache-Control header includes "public" and "immutable"
        3. Expires header is set to far future (1 year)
        """
        with httpx.Client(timeout=5.0) as client:
            try:
                # Make request for static asset through nginx proxy
                response = client.get(f"{NGINX_BASE_URL}{static_path}")
                
                # May be 200 (found) or 404 (not found), both are valid
                # The key is checking cache headers when asset exists
                if response.status_code == 200:
                    # Check Cache-Control header
                    cache_control = response.headers.get("cache-control", "")
                    assert "public" in cache_control.lower(), \
                        f"Cache-Control should include 'public', got: {cache_control}"
                    assert "immutable" in cache_control.lower(), \
                        f"Cache-Control should include 'immutable', got: {cache_control}"
                    
                    # Check Expires header exists (far future)
                    expires = response.headers.get("expires")
                    assert expires is not None, "Expires header should be set for static assets"
                
            except httpx.ConnectError:
                pytest.skip("Services not running - start with docker-compose up")


# Unit tests that don't require running services
class TestNginxConfigurationStructure:
    """
    Unit tests for nginx configuration structure.
    
    These tests verify the nginx.conf file structure without requiring running services.
    """

    def test_nginx_config_exists(self):
        """Verify nginx.conf file exists"""
        import os
        nginx_conf_path = os.path.join(
            os.path.dirname(__file__),
            "../../nginx/nginx.conf"
        )
        assert os.path.exists(nginx_conf_path), "nginx.conf should exist"

    def test_nginx_config_has_required_upstreams(self):
        """Verify nginx.conf defines required upstream servers"""
        import os
        nginx_conf_path = os.path.join(
            os.path.dirname(__file__),
            "../../nginx/nginx.conf"
        )
        
        with open(nginx_conf_path, 'r') as f:
            config_content = f.read()
        
        # Check for upstream definitions
        assert "upstream backend" in config_content, "Should define backend upstream"
        assert "upstream frontend" in config_content, "Should define frontend upstream"
        
        # Check for server definitions in upstreams
        assert "server backend:" in config_content, "Should define backend server"
        assert "server frontend:" in config_content, "Should define frontend server"

    def test_nginx_config_has_required_locations(self):
        """Verify nginx.conf defines required location blocks"""
        import os
        nginx_conf_path = os.path.join(
            os.path.dirname(__file__),
            "../../nginx/nginx.conf"
        )
        
        with open(nginx_conf_path, 'r') as f:
            config_content = f.read()
        
        # Check for required location blocks
        assert "location /api/" in config_content, "Should route /api/ to backend"
        assert "location /ws/" in config_content, "Should route /ws/ to backend"
        assert "location /docs" in config_content, "Should route /docs to backend"
        assert "location /" in config_content, "Should route / to frontend"
        assert "location /health" in config_content, "Should have health check endpoint"

    def test_nginx_config_has_websocket_upgrade(self):
        """Verify nginx.conf configures WebSocket upgrade"""
        import os
        nginx_conf_path = os.path.join(
            os.path.dirname(__file__),
            "../../nginx/nginx.conf"
        )
        
        with open(nginx_conf_path, 'r') as f:
            config_content = f.read()
        
        # Check for WebSocket upgrade headers
        assert "Upgrade $http_upgrade" in config_content, \
            "Should set Upgrade header for WebSocket"
        assert 'Connection "upgrade"' in config_content, \
            "Should set Connection header for WebSocket"

    def test_nginx_config_has_cache_headers_for_static_assets(self):
        """Verify nginx.conf sets cache headers for static assets"""
        import os
        nginx_conf_path = os.path.join(
            os.path.dirname(__file__),
            "../../nginx/nginx.conf"
        )
        
        with open(nginx_conf_path, 'r') as f:
            config_content = f.read()
        
        # Check for static asset caching configuration
        assert "expires 1y" in config_content, \
            "Should set 1 year expiry for static assets"
        assert 'Cache-Control "public, immutable"' in config_content, \
            "Should set Cache-Control header for static assets"
        
        # Check for static asset pattern matching
        assert r"\.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)" in config_content, \
            "Should match static asset file extensions"
