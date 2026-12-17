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
    from tests.test_choice_cards import cards_of

    set_appearance()
    html = page(admin_client)
    # Cards since round 94 (Ruling 4932): the label names the group; the cards' words.
    assert re.search(r'<label class="required" id="id_card_style_label">Karten:</label>', html)
    assert cards_of(html, "card_style")[0] == [("soft", "Sanfter Schatten"), ("outline", "Umrandet"),
                                               ("bold", "Kräftig")]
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
    html = page(admin_client)
    start = html.index('id="appearance-presets"')  # the saved looks' section, not the feels' (round 94)
    section = html[start:html.index("</section>", start)]
    found = re.findall(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)', section, re.S)
    assert found == ["Karten kräftig", "Karten sanft"]  # only what differs from the saved look (Ruling 4810)
