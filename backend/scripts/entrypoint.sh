#!/bin/sh
set -e

# ---- Fix Redis URL if password is provided ----
if [ -n "$REDIS_PASSWORD" ] && [ "$REDIS_PASSWORD" != "none" ]; then
    export REDIS_URL="redis://:${REDIS_PASSWORD}@redis:6379/0"
else
    export REDIS_URL="redis://redis:6379/0"
fi

# ---- Wait for ClickHouse ----
if [ -n "$CLICKHOUSE_HOST" ]; then
    echo "Waiting for ClickHouse at ${CLICKHOUSE_HOST}:${CLICKHOUSE_PORT}..."
    counter=0
    while ! curl -sf "http://${CLICKHOUSE_HOST}:8123/ping" > /dev/null 2>&1; do
        counter=$((counter + 1))
        if [ "$counter" -ge 30 ]; then
            echo "ERROR: ClickHouse not ready after 30s"
            exit 1
        fi
        sleep 1
    done
    echo "ClickHouse is ready."
fi

# ---- Wait for Redis ----
echo "Waiting for Redis..."
counter=0
while ! python -c "
import redis
r = redis.from_url('${REDIS_URL}')
r.ping()
" > /dev/null 2>&1; do
    counter=$((counter + 1))
    if [ "$counter" -ge 15 ]; then
        echo "ERROR: Redis not ready after 15s"
        exit 1
    fi
    sleep 1
done
echo "Redis is ready."

# ---- Run database migrations (create all tables) ----
echo "Running database migrations..."
python -c "
from app.models.base import init_db
init_db()
print('Database tables initialized successfully')
"

# ---- Start the target service ----
case "${1}" in
    web)
        echo "Starting web server on port 8000..."
        exec uvicorn app.main:app --host 0.0.0.0 --port 8000
        ;;
    worker)
        echo "Starting Celery worker..."
        exec celery -A app.tasks.celery_app worker --loglevel=info --concurrency=4
        ;;
    *)
        exec "$@"
        ;;
esac
