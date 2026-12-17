"""German for round 18 (the printable programme) and round 19 (copy a session)."""
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_picture, make_session

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_programme_in_german(admin_client):
    make_session(title="Laternen basteln", starts_at=timezone.now() + timedelta(days=3))
    html = admin_client.get(reverse("admin:signups_session_programme"), **DE).content.decode()
    assert "<h1>Programm</h1>" in html
    assert ">Zurück zur Übersicht</a>" in html
    assert "Startseite</a>" not in html
    assert "Zeitraum" in html
    assert "3 Monate" in html and "1 Monat" in html
    assert "Alle Anlässe und Anmeldung" in html
    assert 'aria-label="QR-Code: Link zur Startseite"' in html
    assert "Programme" not in html


def test_empty_programme_in_german(admin_client):
    html = admin_client.get(reverse("admin:signups_session_programme"), **DE).content.decode()
    assert "In diesem Zeitraum sind keine Anlässe geplant." in html


def test_print_programme_link_in_german(admin_client):
    make_session(starts_at=timezone.now() + timedelta(days=3))
    html = admin_client.get(reverse("admin:index"), **DE).content.decode()
    assert "Programm drucken" in html


def test_copy_in_german(admin_client):
    source = make_session(title="Eltern-Kind-Turnen", starts_at=timezone.now() + timedelta(days=2))
    # "Kopieren" stays in the start page's rows; the change page says "Copy session" (Ruling 237).
    start = admin_client.get(reverse("admin:index"), **DE).content.decode()
    assert f'aria-describedby="cu-title-{source.pk}">Kopieren</a>' in start
    add = admin_client.get(f"{reverse('admin:signups_session_add')}?copy_from={source.pk}", **DE)
    html = add.content.decode()
    assert "Kopie von «Eltern-Kind-Turnen» (" in html
    assert "Prüfen Sie Datum und Angaben, dann speichern Sie." in html


def test_copy_note_mentions_the_picture_in_german(admin_client):
    source = make_session(title="Eltern-Kind-Turnen", starts_at=timezone.now() + timedelta(days=2))
    make_picture(source)
    add = admin_client.get(f"{reverse('admin:signups_session_add')}?copy_from={source.pk}", **DE)
    assert "Das Bild wird mitkopiert." in add.content.decode()


def _zurich(*args):
    from zoneinfo import ZoneInfo
    from datetime import datetime
    return datetime(*args, tzinfo=ZoneInfo("Europe/Zurich"))


def test_copy_session_tool_and_taken_note_in_german(admin_client, monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: _zurich(2026, 12, 16, 8, 0))
    source = make_session(title="Spielgruppe", starts_at=_zurich(2026, 12, 9, 9, 30), ends_at=_zurich(2026, 12, 9, 11, 0))
    make_session(title="Spielgruppe", starts_at=_zurich(2026, 12, 16, 9, 30), ends_at=_zurich(2026, 12, 16, 11, 0))
    change = admin_client.get(reverse("admin:signups_session_change", args=[source.pk]), **DE).content.decode()
    assert ">Anlass kopieren</a>" in change
    add = admin_client.get(f"{reverse('admin:signups_session_add')}?copy_from={source.pk}", **DE).content.decode()
    assert ("«Spielgruppe» findet am Mi, 16. Dezember 2026 schon statt; "
            "vorgeschlagen ist deshalb Mi, 23. Dezember 2026.") in add


def test_programme_dates_in_german(admin_client, monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: _zurich(2026, 12, 16, 9, 0))
    make_session(title="Lager", place="Hütte", starts_at=_zurich(2026, 11, 28, 10, 0), ends_at=_zurich(2026, 12, 20, 16, 0))
    make_session(title="Skilager", place="Hütte", starts_at=_zurich(2027, 1, 9, 14, 0), ends_at=_zurich(2027, 1, 10, 11, 0))
    html = admin_client.get(reverse("admin:signups_session_programme"), **DE).content.decode()
    assert '<span class="day" aria-hidden="true">28.11.</span>' in html
    # The range as every page writes it since round 74 (Rulings 2927, 2950j).
    assert "14:00–So 11:00" in html
    assert "10:00–So 20.12. 16:00" in html
