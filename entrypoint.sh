#!/bin/sh
set -e
case "$1" in
  jobs)
    # Reminders, review requests and clean-up, every 10 minutes. The app container applies the
    # migrations; wait for it, so the first round does not run against missing or old tables.
    until python manage.py migrate --check > /dev/null 2>&1; do sleep 5; done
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
# Idle connections stay open 75 seconds, longer than Caddy keeps them (60 seconds, see the
# Caddyfile). Caddy then always closes an idle connection first and never sends a request on one
# gunicorn has just closed; a form sent that way would fail with 502, as Caddy does not resend it.
exec gunicorn config.wsgi --bind 0.0.0.0:8000 --workers "${WEB_WORKERS:-2}" --threads 4 --keep-alive 75 --no-control-socket --access-logfile -
