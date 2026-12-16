"""German for round 41 (a style for the cards, Ruling 639)."""
import re
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
HELP = "Wie sich die Karten auf den Seiten der Familien von der Seite abheben."


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def page(client):
    return client.get(CHANGE_URL, **DE).content.decode()


def test_the_choice_its_options_and_its_help_in_german(admin_client):
    set_appearance()
    html = page(admin_client)
    assert re.search(r'<label class="required" for="id_card_style">Karten:</label>', html)
    for value, label in (("soft", "Sanfter Schatten"), ("outline", "Umrandet"), ("bold", "Kräftig")):
        assert re.search(rf'<option value="{value}"( selected)?>{label}</option>', html)
    assert HELP in html


def test_an_earlier_look_names_its_cards_in_german(admin_client):
    from tests.test_earlier_looks import MODERN
    from theming.models import EarlierLook

    set_appearance(**MODERN)
    now = timezone.now()
    for hours, style in enumerate(("bold", "outline")):
        EarlierLook.objects.create(**{**MODERN, "card_style": style}, used_until=now - timedelta(hours=hours))
    set_appearance(**{**MODERN, "card_style": "outline"})
    EarlierLook.objects.create(**{**MODERN, "card_style": "soft"}, used_until=now - timedelta(hours=3))
    found = re.findall(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)', page(admin_client), re.S)
    assert any(" · Karten kräftig" in label for label in found), found
    assert any(" · Karten sanft" in label for label in found), found
