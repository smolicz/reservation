"""German for round 87, the session pictures in the club's colours: the editor's choice, its help
and its three values, which are the cover's (Rulings 4231, 4246). The German is written by the main
session after the round."""
import re
from html import unescape

import pytest
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from theming.forms import AppearanceForm
from theming.models import Appearance

pytestmark = [pytest.mark.django_db, pytest.mark.xfail(reason="German written by the main session", strict=False)]
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
LABEL = "Farben der Bilder bei den Anlässen"
HELP = ("Vom Browser gezeichnet: Die Dateien bleiben, wie sie sind. Linkvorschauen, E-Mails, Plakat und Programm "
        "zeigen die Bilder wie aufgenommen.")
CHOICES = [("none", "Wie aufgenommen"), ("soft", "Sanft getönt"), ("duo", "In den Vereinsfarben")]


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_models_words_are_german():
    field = Appearance._meta.get_field("session_tint")
    with translation.override("de"):
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
        assert [(value, str(label)) for value, label in field.choices] == CHOICES


def test_the_forms_words_are_german():
    field = AppearanceForm.declared_fields["session_tint"]
    with translation.override("de"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
        assert [(value, str(label)) for value, label in field.choices] == CHOICES


def test_the_editor_shows_it_in_german(admin_client):
    set_appearance(session_tint="duo")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="session_tint"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select) == CHOICES
    assert re.search(r'<label[^>]*for="id_session_tint"[^>]*>' + LABEL + ":</label>", html)
    assert HELP in text(html)


def test_the_german_is_swiss_and_formal():
    for words in (LABEL, HELP, *(label for _value, label in CHOICES)):
        assert "ß" not in words and " du " not in f" {words.lower()} " and "dein" not in words.lower()
    assert "Anlässen" in LABEL  # the members' word for a session, as everywhere
