"""German for round 84, a style for the buttons: the editor's field, its four styles, its help and
an earlier look's label (Ruling 3932). The German is written by the main session; until then these
tests are expected to fail."""
import re
from html import unescape

import pytest
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN
from theming.admin import _DIFFERENCES
from theming.models import Appearance, EarlierLook

pytestmark = [pytest.mark.django_db,
              pytest.mark.xfail(reason="German written by the main session", strict=False)]
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
STYLES = [("filled", "Gefüllt"), ("tinted", "Getönt"), ("outlined", "Umrandet"), ("bold", "Kräftig")]
LABELS = {"filled": "Gefüllte Schaltflächen", "tinted": "Getönte Schaltflächen",
          "outlined": "Umrandete Schaltflächen", "bold": "Kräftige Schaltflächen"}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_field_its_styles_and_its_help_are_german(admin_client):
    set_appearance(buttons="tinted")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="buttons"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select) == STYLES
    assert re.search(r'<label class="required" for="id_buttons">Schaltflächen:</label>', html)
    assert "Wie die Hauptschaltflächen auf den Seiten der Familien aussehen." in text(html)


def test_the_models_words_are_german_too():
    with translation.override("de"):
        field = Appearance._meta.get_field("buttons")
        assert str(field.verbose_name) == "Schaltflächen"
        assert str(field.help_text) == "Wie die Hauptschaltflächen auf den Seiten der Familien aussehen."
        assert [(value, str(label)) for value, label in field.choices] == STYLES


def test_tinted_buttons_are_not_the_tinted_background():
    """The background's «Tinted» stays «Leicht getönt»; the buttons' has its own context."""
    with translation.override("de"):
        assert str(dict(Appearance.Background.choices)["tinted"]) == "Leicht getönt"
        assert str(dict(Appearance.ButtonStyle.choices)["tinted"]) == "Getönt"


def test_the_earlier_look_labels_are_german():
    with translation.override("de"):
        assert {value: str(label) for value, label in _DIFFERENCES["buttons"].items()} == LABELS


@pytest.mark.parametrize("style", ["tinted", "outlined", "bold"])
def test_an_earlier_look_names_its_buttons_in_german(admin_client, style):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "buttons": style}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert LABELS[style] in text(html[html.index('id="appearance-presets"'):])
