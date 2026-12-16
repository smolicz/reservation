"""German for round 16 (earlier looks): the row heading and the date line."""
from datetime import datetime, timedelta, timezone as dt_timezone

import pytest
from django.core.cache import cache
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from theming.models import EarlierLook

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
NOW = datetime(2026, 12, 16, 6, 12, tzinfo=dt_timezone.utc)
OLD = {"accent": "#1f6f5c", "background": "plain", "font": "modern",
       "corners": "soft", "header": "colour", "dark_mode": "auto"}


@pytest.fixture(autouse=True)
def _german(settings, monkeypatch):
    settings.LANGUAGE_CODE = "de"
    cache.clear()
    monkeypatch.setattr(timezone, "now", lambda: NOW)


def test_recently_used_in_german(admin_client):
    set_appearance(accent="#a23b72", font="rounded")
    EarlierLook.objects.create(**OLD, used_until=NOW - timedelta(hours=1))
    EarlierLook.objects.create(**{**OLD, "font": "classic"}, used_until=datetime(2025, 3, 2, 17, 0, tzinfo=dt_timezone.utc))
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert ">Zuletzt verwendet</h3>" in html
    assert "<small>bis 16. Dez, 06:12</small>" in html
    assert "<small>bis 2. Mär 2025, 18:00</small>" in html
