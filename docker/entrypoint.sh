#!/usr/bin/env bash
set -euo pipefail

role="${1:-api}"

case "$role" in
  api)
    alembic upgrade head
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000
    ;;
  worker)
    exec celery -A app.worker.celery_app worker --loglevel=info
    ;;
  *)
    exec "$@"
    ;;
esac
