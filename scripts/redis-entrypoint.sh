#!/bin/sh
# Redis entrypoint: conditionally enable password authentication
# If REDIS_PASSWORD is empty or "none", Redis runs without authentication

if [ -n "$REDIS_PASSWORD" ] && [ "$REDIS_PASSWORD" != "none" ]; then
    exec redis-server --appendonly yes --requirepass "$REDIS_PASSWORD"
else
    exec redis-server --appendonly yes
fi
