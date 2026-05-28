# ============================================
# Stage 1: Build dependencies (pip install)
# ============================================
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build toolchain
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc && \
    rm -rf /var/lib/apt/lists/*

# Copy the full project so hatchling can build the package
COPY pyproject.toml .
COPY app/ ./app/

# Install all dependencies into a dedicated prefix
RUN pip install --no-cache-dir --prefix=/install .

# ============================================
# Stage 2: Production runtime (minimal image)
# ============================================
FROM python:3.12-slim AS runtime

WORKDIR /app

# Install only runtime essentials (curl for health checks)
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

# Copy pre-built Python packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY app/ ./app/

# Entrypoint handles dependency wait + migrations + startup
COPY scripts/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create data directory for SQLite
RUN mkdir -p /data

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["web"]
