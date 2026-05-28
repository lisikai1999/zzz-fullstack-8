#!/bin/sh
set -e

echo "Running database migration..."
python -c "from app.models.base import init_db; init_db()"
echo "Database migration complete."

exec "$@"
