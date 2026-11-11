FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DATABASE_URL=sqlite:////data/db.sqlite3

# sqlite3 is only needed for the backup command described in the README.
RUN apt-get update \
    && apt-get install -y --no-install-recommends sqlite3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e . \
    && SECRET_KEY=build-time-only python manage.py collectstatic --noinput \
    && useradd --system --home /app app \
    && mkdir /data \
    && chown -R app /data /app

USER app
VOLUME /data
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
