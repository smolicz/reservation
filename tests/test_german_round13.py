"""German for round 13 (getting there): day words, the map link and its field, privacy."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.utils import timezone

from signups import messages
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZURICH = ZoneInfo("Europe/Zurich")


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def local(*parts):
    return datetime(*parts, tzinfo=ZURICH)


def test_day_words_in_german(client, monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: local(2026, 12, 16, 9, 0))
    make_session(starts_at=local(2026, 12, 16, 18, 0), ends_at=local(2026, 12, 16, 20, 0))
    make_session(starts_at=local(2026, 12, 17, 18, 0), ends_at=local(2026, 12, 17, 20, 0))
    running = make_session(starts_at=local(2026, 12, 16, 8, 0), ends_at=local(2026, 12, 16, 10, 0))
    html = client.get("/", **DE).content.decode()
    words = re.findall(r'<span class="chip chip-soon"><svg.*?</svg>([^<]*)</span>', html, re.S)
    assert words == ["Läuft gerade", "Heute", "Morgen"]
    page = client.get(f"/s/{running.public_id}/", **DE).content.decode()
    assert "<strong>Läuft gerade</strong> · 08:00–10:00" in page


def test_map_link_in_german(client, admin_client):
    session = make_session(place="Turnhalle")
    html = client.get(f"/s/{session.public_id}/", **DE).content.decode()
    assert 'rel="noreferrer">Karte öffnen</a>' in html
    text = messages.build_message(messages.CONFIRM, make_signup(session)).body
    assert "Karte: https://www.google.com/maps/search/?api=1&query=Turnhalle" in text
    form = admin_client.get("/admin/signups/session/add/", **DE).content.decode()
    assert '<label for="id_map_link">Kartenlink:</label>' in form
    assert (
        "Optional. Ein Link zum genauen Treffpunkt, zum Beispiel eine Stecknadel, die Sie aus "
        "Ihrer Karten-App geteilt haben. Ohne Link sucht «Karte öffnen» den Ort auf Google Maps."
    ) in form


def test_privacy_sentence_in_german(client):
    html = client.get("/privacy/", **DE).content.decode()
    assert (
        "Die Links zu Google Maps und Google Kalender führen zu Google; Google erfährt erst "
        "davon, wenn Sie einen davon öffnen."
    ) in html
