"""German for round 28 (a font for headings)."""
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


def test_heading_font_field_in_german(admin_client):
    set_appearance()
    html = editor(admin_client)
    assert ">Schrift für Überschriften" in html
    assert '<span class="look-choice-name">Wie der Text</span>' in html  # a card since round 94 (Ruling 4932)
    assert ("Für den Vereinsnamen, die Seitentitel und die Namen der Anlässe. Ein deutlicher Gegensatz "
            "wirkt am besten, zum Beispiel Überschriften in «Klassisch» mit Text in «Modern».") in html


@pytest.mark.parametrize("heading,label", [
    ("standard", "Überschriften: Standard"), ("rounded", "Überschriften: Abgerundet"),
    ("classic", "Überschriften: Klassisch"), ("legible", "Überschriften: Gut lesbar"),
])
def test_earlier_look_heading_font_in_german(admin_client, heading, label):
    now = timezone.now()
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "heading_font": heading}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=1))
    first, second = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert label in first and "Überschriften" not in second
    # Round 93 names only what differs from the saved look (Ruling 4810).
    set_appearance(**{**MODERN, "heading_font": heading})
    (only,) = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert "Überschriften wie der Text · Ecken rund" in only


def test_modern_headings_over_classic_text_in_german(admin_client):
    classic = {**MODERN, "font": "classic"}
    now = timezone.now()
    set_appearance(**classic)
    EarlierLook.objects.create(**{**classic, "heading_font": "modern"}, used_until=now)
    EarlierLook.objects.create(**{**classic, "corners": "round"}, used_until=now - timedelta(hours=1))
    first, _ = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert "Überschriften: Modern" in first
