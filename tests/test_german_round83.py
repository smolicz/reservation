"""Round 83 in German: the tick «Colours from the logo» in the «Try a new look» box (Ruling 3801).
The German is written by the main session after the round."""
from html import unescape

import pytest
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL
from theming.models import Appearance

pytestmark = pytest.mark.xfail(reason="German written by the main session", strict=False)


def test_the_tick_is_german():
    with translation.override("de"):
        assert translation.gettext("Colours from the logo") == "Farben aus dem Logo"


@pytest.mark.django_db
def test_the_editor_shows_the_tick_in_german(admin_client):
    Appearance.load()
    html = unescape(admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="de").content.decode())
    assert 'id="look-mix-logo" autocomplete="off">Farben aus dem Logo</label>' in html
