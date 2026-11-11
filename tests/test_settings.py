from django.conf import settings


def test_defaults():
    assert settings.TIME_ZONE == "Europe/Zurich"
    assert settings.LANGUAGE_CODE == "de"
    assert settings.USE_TZ is True
    assert settings.SIGNUP_RETENTION_DAYS == 365
    assert settings.PAYMENT_BACKEND == "modules.payments.PayOnArrival"
    assert "signups" in settings.INSTALLED_APPS
