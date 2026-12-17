"""German for round 25 (picture cards on the home page)."""
import re
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN, row_buttons
from theming.models import EarlierLook

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def editor(client):
    return client.get(CHANGE_URL, **DE).content.decode()


def test_layout_field_in_german(admin_client):
    set_appearance()
    html = editor(admin_client)
    assert re.search(r'<label[^>]*for="id_layout"[^>]*>Darstellung der Startseite', html)
    assert re.search(r'<option value="list"[^>]*>Liste</option>', html)
    assert re.search(r'<option value="cards"[^>]*>Bildkarten</option>', html)
    assert ("Bildkarten zeigen das Bild jedes Anlasses gross, auf breiten Bildschirmen in bis zu "
            "drei Spalten. Am besten, wenn die meisten Anlässe ein Bild haben.") in html


def test_earlier_look_layout_in_german(admin_client):
    now = timezone.now()
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "layout": "cards"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "layout": "list", "corners": "round"},
                               used_until=now - timedelta(hours=1))
    first, second = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert "Startseite mit Bildkarten" in first and "Startseite als Liste" not in second  # Ruling 328
    # Round 93 names only what differs from the saved look (Ruling 4810).
    set_appearance(**{**MODERN, "layout": "cards"})
    (only,) = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert "Ecken rund · Startseite als Liste" in only
