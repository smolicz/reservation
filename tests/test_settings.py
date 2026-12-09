import pytest
from django.conf import settings
from django.db import connection


def test_defaults():
    assert settings.TIME_ZONE == "Europe/Zurich"
    assert settings.LANGUAGE_CODE == "de"
    assert settings.USE_TZ is True
    assert settings.SIGNUP_RETENTION_DAYS == 365
    assert settings.PAYMENT_BACKEND == "modules.payments.PayOnArrival"
    assert "signups" in settings.INSTALLED_APPS


@pytest.mark.django_db
def test_sqlite_reads_while_writing_and_waits_for_the_lock():
    if connection.vendor != "sqlite":
        pytest.skip("PostgreSQL handles concurrent writers itself")
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA journal_mode")
        assert cursor.fetchone()[0] == "wal"
        cursor.execute("PRAGMA busy_timeout")
        assert cursor.fetchone()[0] == 20_000
