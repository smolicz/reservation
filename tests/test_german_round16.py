"""German for round 16 (earlier looks): the row heading, the date line and what differs."""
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
    # German abbreviations take a full stop; March is not shortened.
    assert "<small>bis 16. Dez., 06:12</small>" in html
    assert "<small>bis 2. März 2025, 18:00</small>" in html


def test_what_differs_in_german(admin_client):
    """Ruling 152 in German: the fields that differ and the colour for screen readers."""
    # The font is the saved one: round 93 names only what differs from the saved look (Ruling 4810),
    # and its «Schrift: …» is tested in test_german_round93.
    set_appearance(accent="#a23b72", font="modern", corners="soft", dark_mode="auto")
    EarlierLook.objects.create(**OLD, used_until=NOW - timedelta(hours=1))
    EarlierLook.objects.create(**{**OLD, "corners": "round", "dark_mode": "off"}, used_until=NOW - timedelta(hours=2))
    EarlierLook.objects.create(**{**OLD, "dark_mode": "off"}, used_until=NOW - timedelta(hours=3))
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    # Ruling 195: each part names its field in the form's own words.
    assert 'class="appearance-preset-label">Kopfzeile in Vereinsfarbe<span' in html
    # Two settings, then the rest (Ruling 4863).
    assert ('class="appearance-preset-label">Kopfzeile in Vereinsfarbe · Ecken rund · und 1 weitere Einstellung<span'
            in html)
    assert 'class="appearance-preset-label">Kopfzeile in Vereinsfarbe · Immer hell<span' in html
    assert '<span class="visually-hidden">, Farbe #1F6F5C</span>' in html


def test_hiding_the_first_steps_says_so_in_german(admin_client):
    """Ruling 193 in German."""
    from django.urls import reverse

    response = admin_client.post(reverse("admin:signups_first_steps_hide"), follow=True, **DE)
    assert "Die ersten Schritte sind ausgeblendet, bis Sie sich das nächste Mal anmelden." in response.content.decode()
