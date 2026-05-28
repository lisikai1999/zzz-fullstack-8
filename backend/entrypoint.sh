#!/bin/sh
set -e

echo "Running database migrations..."
python -c "from app.models.base import init_db; init_db()"
echo "Migrations complete."

exec "$@"
