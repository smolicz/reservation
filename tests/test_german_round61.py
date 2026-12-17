"""German for round 61, an edge for the header: the editor's field, its four shapes, its help and
an earlier look's label (Ruling 1760)."""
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


def test_the_field_its_shapes_and_its_help_are_german(admin_client):
    set_appearance(header="colour", edge="wave")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="edge"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select) == [
        ("straight", "Gerade"), ("curve", "Bogen"), ("slant", "Schräge"), ("wave", "Welle"),
    ]
    page = text(html)
    assert "Rand der Kopfzeile" in page
    # The help is round 85's now (Ruling 4035), its German in tests/test_german_round85.py.


def test_the_models_words_are_german_too():
    with translation.override("de"):
        field = Appearance._meta.get_field("edge")
        assert str(field.verbose_name) == "Rand der Kopfzeile"
        assert [str(label) for _value, label in field.choices] == ["Gerade", "Bogen", "Schräge", "Welle"]


@pytest.mark.parametrize("edge, words", [
    ("curve", "Gebogener Rand"), ("slant", "Schräger Rand"), ("wave", "Gewellter Rand"),
])
def test_an_earlier_look_names_its_edge_in_german(admin_client, edge, words):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "edge": edge}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert words in text(html[html.index('id="appearance-presets"'):])
