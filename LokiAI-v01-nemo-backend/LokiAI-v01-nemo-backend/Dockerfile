# Build stage
FROM nvcr.io/nvidia/nemo:24.09 AS builder

WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install project-specific Python dependencies
# Note: NeMo image already includes torch, numpy, fastapi, uvicorn
RUN pip install --no-cache-dir --user \
    pytest==8.3.2 \
    pytest-asyncio==0.23.8 \
    pytest-cov==5.0.0 \
    hypothesis==6.112.0 \
    pydantic-settings==2.3.0 \
    aiofiles==23.2.1 \
    python-dotenv==1.0.0 \
    psutil==5.9.8 \
    pynvml==11.5.0 \
    httpx==0.27.0 \
    websockets==12.0 \
    python-multipart==0.0.9

# Runtime stage
FROM nvcr.io/nvidia/nemo:24.09

WORKDIR /app

# Install python-multipart globally in runtime stage BEFORE switching users
RUN pip install --no-cache-dir python-multipart==0.0.9

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local

# Add local bin to PATH
ENV PATH=/root/.local/bin:$PATH

# Create non-root user and set permissions
RUN useradd -m appuser && chown -R appuser /app

# Copy application code
COPY --chown=appuser:appuser . .

# Create necessary directories with proper permissions
RUN mkdir -p /checkpoints /logs && \
    chown -R appuser:appuser /checkpoints /logs

USER appuser

# Expose port for FastAPI
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Default command: run FastAPI server with 4 workers for production
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
