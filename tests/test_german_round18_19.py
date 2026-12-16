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
