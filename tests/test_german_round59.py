"""German for round 59, a soft glow: the background's third choice and an earlier look's label
(Ruling 1541)."""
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


def test_the_third_background_is_german(admin_client):
    set_appearance(background="glow")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="background"[^>]*>(.*?)</select>', html, re.S).group(1)
    options = re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select)
    assert ("glow", "Sanftes Leuchten") in options
    assert re.search(r'<option value="glow"[^>]*selected', select)


def test_the_models_word_is_german_too():
    with translation.override("de"):
        assert str(Appearance.Background.GLOW.label) == "Sanftes Leuchten"


def test_an_earlier_look_with_a_glow_says_so_in_german(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "background": "glow"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    section = html[html.index('id="appearance-presets"'):]
    assert "Hintergrund mit sanftem Leuchten" in text(section)
