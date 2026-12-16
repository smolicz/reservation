"""German for round 30 (a text size for the members' pages)."""
import re
from html import unescape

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


def test_the_field_in_german(admin_client):
    set_appearance()
    html = editor(admin_client)
    assert re.search(r'<label[^>]*for="id_text_size"[^>]*>Schriftgrösse:</label>', html)
    select = re.search(r'<select name="text_size"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="\w+"[^>]*>([^<]*)</option>', select) == ["Standard", "Grösser"]
    assert ("«Grösser» macht alle Texte auf den Seiten für die Mitglieder etwa ein Achtel grösser – "
            "gut für Vereine mit vielen älteren Mitgliedern. Im Browser können die Mitglieder "
            "weiterhin selbst vergrössern.") in unescape(html)


@pytest.mark.parametrize("size, label", [("larger", "Grössere Schrift"), ("standard", "Normale Schriftgrösse")])
def test_earlier_looks_name_the_text_size_in_german(admin_client, size, label):
    other = "standard" if size == "larger" else "larger"
    set_appearance(**{**MODERN, "text_size": other})
    EarlierLook.objects.create(**{**MODERN, "text_size": size}, used_until=timezone.now())
    (button,) = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    shown = re.search(r'class="appearance-preset-label">(.*?)<span', unescape(button), re.S).group(1)
    assert shown.split(" · ")[-1] == label
