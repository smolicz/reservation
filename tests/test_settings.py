import os

from django.conf import settings


def test_defaults():
    assert settings.TIME_ZONE == "Europe/Zurich"
    assert settings.LANGUAGE_CODE == "de"
    assert settings.USE_TZ is True
    assert settings.SIGNUP_RETENTION_DAYS == 365
    assert settings.PAYMENT_BACKEND == "modules.payments.PayOnArrival"
    assert "signups" in settings.INSTALLED_APPS


def test_each_test_run_gets_its_own_sqlite_file():
    # Two runs at the same time (two checkouts, a CI matrix) must not share
    # and delete each other's test database.
    name = settings.DATABASES["default"].get("TEST", {}).get("NAME")
    if settings.DATABASES["default"]["ENGINE"].endswith("sqlite3"):
        assert name and str(os.getpid()) in os.path.basename(name)
