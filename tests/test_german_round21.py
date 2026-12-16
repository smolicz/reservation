"""German for round 21 (the year in numbers)."""
import re
from datetime import datetime, timedelta

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def local(*args):
    return timezone.make_aware(datetime(*args))


@pytest.fixture(autouse=True)
def _german(settings, monkeypatch):
    settings.LANGUAGE_CODE = "de"
    settings.TIME_ZONE = "Europe/Zurich"
    cache.clear()
    moment = local(2026, 12, 16, 12, 0)
    monkeypatch.setattr(timezone, "now", lambda: moment)


def session_on(month, day, **overrides):
    start = local(2026, month, day, 14, 0)
    return make_session(starts_at=start, ends_at=start + timedelta(hours=2), **overrides)


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def page(client):
    return client.get(reverse("admin:signups_session_year"), **DE).content.decode()


def test_year_page_in_german(admin_client):
    march = session_on(3, 4, title="Kerzenziehen", max_people=30)
    make_signup(march, adults=1, children=0)
    full = session_on(5, 6, title="Waldtag", max_people=2)
    make_signup(full, adults=1, children=1)
    overfull = session_on(9, 9, title="Lager", max_people=1)
    make_signup(overfull, adults=2, children=1)
    session_on(12, 20, title="Weihnachtsfeier")
    html = page(admin_client)
    words = text(html)
    for expected in ("Jahr in Zahlen", "Durchgeführte Anlässe", "Familien", "Kinder", "Erwachsene",
                     "Personen pro Monat", "Am besten besucht", "Abgesagte Anlässe",
                     "Späte Abmeldungen", "Nicht erschienen", "Belegte Plätze",
                     "Familien werden nach E-Mail-Adresse gezählt, Einträge ohne Adresse nach Namen."):
        assert expected in words, expected
    assert "Stand heute; dieses Jahr ist noch 1 weiterer Anlass geplant." in words
    assert "März: 1 Person, 0 Kinder und 1 Erwachsener" in words
    assert "Mai: 2 Personen, 1 Kind und 1 Erwachsener" in words
    assert "Februar: keine Anlässe" in words
    assert "2 von 2 Plätzen" in words
    assert "3 Personen (Maximum 1)" in words
    assert re.search(r"\d+ %", html)
