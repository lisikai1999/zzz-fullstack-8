#!/bin/bash
set -e

echo "[entrypoint] Running database migration..."
python -c "from app.models.base import init_db; init_db(); print('[entrypoint] Migration completed.')"

echo "[entrypoint] Starting service: $@"
exec "$@"
