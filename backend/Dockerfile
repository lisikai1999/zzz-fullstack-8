# ============================================================
# Stage 1: Builder - install all dependencies into a venv
# ============================================================
FROM python:3.12-slim AS builder

# Build args for proxy support
ARG HTTP_PROXY
ARG HTTPS_PROXY
ARG NO_PROXY=localhost,127.0.0.1

WORKDIR /build

# Step 1: apt-get 通过 DIRECT 连接（绕过代理）
RUN echo 'Acquire::http::Proxy::deb.debian.org "DIRECT";' > /etc/apt/apt.conf.d/99proxy && \
    echo 'Acquire::https::Proxy::deb.debian.org "DIRECT";' >> /etc/apt/apt.conf.d/99proxy && \
    apt-get update && \
    apt-get install -y --no-install-recommends gcc g++ && \
    rm -rf /var/lib/apt/lists/* && \
    rm -f /etc/apt/apt.conf.d/99proxy

# Step 2: 只在 pip install 时使用代理
ENV HTTP_PROXY=$HTTP_PROXY \
    HTTPS_PROXY=$HTTPS_PROXY \
    NO_PROXY=$NO_PROXY \
    http_proxy=$HTTP_PROXY \
    https_proxy=$HTTPS_PROXY \
    no_proxy=$NO_PROXY

# Copy project files for installation
COPY pyproject.toml ./
COPY ./app ./app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# ============================================================
# Stage 2: Runtime - slim image with only the installed venv
# ============================================================
FROM python:3.12-slim

LABEL maintainer="quant-backtest"
LABEL description="Quantitative backtesting platform - backend API & Celery worker"

WORKDIR /app

# Copy the pre-built virtualenv from the builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Copy application source code
COPY ./app ./app

# Copy and make executable the entrypoint script (runs DB migrations)
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create data directory for SQLite metadata DB
RUN mkdir -p /data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health')" || exit 1

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
