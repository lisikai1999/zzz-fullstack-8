FROM python:3.12-slim AS builder

WORKDIR /build

COPY pyproject.toml .
COPY app/ ./app/

RUN pip wheel --no-cache-dir --wheel-dir=/wheels . && \
    rm -f /wheels/quant_backtest-*.whl


FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels

COPY app/ ./app/
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
