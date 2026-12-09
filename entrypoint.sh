#!/bin/sh
set -e
case "$1" in
  jobs)
    # Reminders, review requests and clean-up, every 10 minutes.
    while true; do
      python manage.py run_jobs || true
      python manage.py purge_old_signups || true
      sleep 600
    done
    ;;
esac
python manage.py migrate --noinput
python manage.py createcachetable
# The cache (rate limits) lives in the database, so several workers share it.
# No control socket: nothing manages gunicorn at runtime, and /app is read-only for the app user.
exec gunicorn config.wsgi --bind 0.0.0.0:8000 --workers "${WEB_WORKERS:-2}" --threads 4 --no-control-socket --access-logfile -
