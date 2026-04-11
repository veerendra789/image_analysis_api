#!/usr/bin/env bash
set -euo pipefail

HOST=${REDIS_HOST:-localhost}
PORT=${REDIS_PORT:-6379}

echo "Waiting for Redis at ${HOST}:${PORT}..."

until redis-cli -h "${HOST}" -p "${PORT}" ping >/dev/null 2>&1; do
  sleep 1
done

echo "Redis is up"
