"""German for round 27 (a second colour)."""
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


def test_second_colour_field_in_german(admin_client):
    set_appearance()
    html = editor(admin_client)
    assert ">Zweite Farbe (optional)" in html  # Ruling 347
    assert ("Optional. Wird sparsam eingesetzt: für das Datum jedes Anlasses und die gewählte Kategorie. "
            "Schaltflächen und Links bleiben in der Vereinsfarbe.") in html
    assert ">Keine zweite Farbe</button>" in html
    assert 'data-second-picker-label="Zweite Farbe auswählen"' in html
    assert 'data-second-swatch-label="%s als zweite Farbe verwenden"' in html
    assert 'data-second-swatches-label="Vorschläge:"' in html


def test_earlier_look_second_colour_in_german(admin_client):
    now = timezone.now()
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "second_colour": "#e07a2e"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=1))
    first, second = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert "Zweite Farbe #E07A2E" in first and "Keine zweite Farbe" not in second  # Ruling 346
    # Round 93 names only what differs from the saved look (Ruling 4810).
    set_appearance(**{**MODERN, "second_colour": "#e07a2e"})
    (only,) = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert "Ecken rund · Keine zweite Farbe" in only
