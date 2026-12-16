"""German for round 31 (a header with the logo alone)."""
import re
from html import unescape

import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_the_tick_in_german(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert re.search(r'<label[^>]*for="id_logo_alone"[^>]*>Nur das Logo in der Kopfzeile</label>', html)
    help_text = re.search(r'<div class="help" id="id_logo_alone_helptext">\s*<div>(.*?)</div>', html, re.S)
    assert unescape(help_text.group(1)) == (
        "Kreuzen Sie dies an, wenn Ihr Logo den Vereinsnamen schon enthält. Die Kopfzeile zeigt "
        "das Logo dann grösser und ohne den Namen daneben; Screenreader lesen den Namen weiterhin "
        "vor. Ohne Logo zeigt die Kopfzeile den Vereinsnamen.")
