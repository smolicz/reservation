"""German for round 3: the organiser overview, the email preview and the logo colours."""
import re

import pytest
from django.urls import reverse

from tests.factories import make_session, make_signup
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def test_overview_in_german(admin_client):
    limited = make_session(title="Turnen", max_people=20)
    make_signup(limited, adults=1, children=1)  # confirmed
    make_signup(limited, status="pending")
    make_session(title="Waldtag")
    html = admin_client.get("/admin/", **DE).content.decode()
    assert "Demnächst" in html
    assert "von 20 Plätzen belegt" in html
    assert "1 Anmeldung noch nicht bestätigt" in html
    assert "0 angemeldet" in html
    assert ">Plakat<" in html and ">Teilen<" in html and ">Anwesenheitsliste<" in html


def test_empty_overview_in_german(admin_client):
    html = admin_client.get("/admin/", **DE).content.decode()
    assert "Zurzeit sind keine Anlässe geplant." in html
    assert ">Anlass hinzufügen<" in html


def test_appearance_page_in_german(admin_client):
    Appearance.load()  # the page exists once the row does
    html = admin_client.get("/admin/theming/appearance/1/change/", **DE).content.decode()
    tag = next(t for t in re.findall(r"<script[^>]*>", html) if "appearance-admin.js" in t)
    assert 'data-swatch-label="Farbe %s verwenden"' in tag
    assert 'data-swatches-label="Aus Ihrem Logo:"' in tag
    assert 'title="Vorschau, Bestätigungs-E-Mail"' in html


def test_new_session_share_note_in_german(admin_client):
    html = admin_client.get(reverse("admin:signups_session_add"), **DE).content.decode()
    assert "Link, WhatsApp-Nachricht und Plakat stehen bereit, sobald der Anlass gespeichert ist." in html
