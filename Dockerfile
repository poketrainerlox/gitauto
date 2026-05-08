# ═══════════════════════════════════════════════════════
# GitAuto — Dockerfile for Google Cloud Run
# ═══════════════════════════════════════════════════════
FROM python:3.11-slim

# Install git (required for GitPython clone operations)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first (Docker layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create temp_repos directory
RUN mkdir -p temp_repos

# Expose the port Cloud Run expects
EXPOSE 8080

# Set environment defaults
ENV HOST=0.0.0.0
ENV PORT=8080

# Run the FastAPI server
CMD ["python", "server.py"]
