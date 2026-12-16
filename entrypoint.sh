#!/bin/sh
set -e
python manage.py migrate --noinput
# One worker keeps SQLite writes and the in-memory rate limit consistent.
# A longer request line: the theme editor's preview URLs carry the welcome text.
exec gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 1 --threads 4 --access-logfile - --limit-request-line 8190
