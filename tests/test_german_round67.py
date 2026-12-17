"""German for round 67, a paper feel: the background's fourth choice and an earlier look's
label (Ruling 2360)."""
import re
from html import unescape

import pytest
from django.utils import timezone, translation

from theming.models import Appearance, EarlierLook
from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_fourth_background_is_german(admin_client):
    set_appearance(background="paper")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    # Cards since round 94 (Ruling 4932), read as the select's options were.
    from tests.test_choice_cards import cards_of

    options, checked = cards_of(html, "background")
    assert options[-1] == ("paper", "Papier") and checked == "paper"


def test_the_models_word_is_german_too():
    with translation.override("de"):
        assert str(Appearance.Background.PAPER.label) == "Papier"


def test_an_earlier_look_on_paper_says_so_in_german(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "background": "paper"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    section = html[html.index('id="appearance-presets"'):]
    assert "Papierhintergrund" in text(section)
