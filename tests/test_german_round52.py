"""German for round 52, a look to pass on: the code's field, its words for the script,
the paste field and the refusal («Speichern», not «Sichern»: Ruling 877)."""
import re
from html import unescape

import pytest

from tests.test_appearance_admin import CHANGE_URL, form_data
from tests.test_look_code import code_inputs, look_code_row
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def german_page(client):
    Appearance.load()
    return client.get(CHANGE_URL, **DE).content.decode()


def test_the_code_field_is_german(admin_client):
    html = german_page(admin_client)
    row = look_code_row(html)
    assert "<label>Code dieses Erscheinungsbilds:</label>" in row
    help_text = re.search(r'<p class="help look-code-help" id="look-code-help">(.*?)</p>', row, re.S).group(1)
    assert unescape(help_text) == (
        "Mit diesem Code kann ein anderer Verein – oder Sie selbst auf einer anderen Website – dieses "
        "Erscheinungsbild übernehmen. Er enthält nur Farben und Formen, keine Namen und keine Bilder.")
    [field] = code_inputs(html)
    assert field["aria-label"] == "Code dieses Erscheinungsbilds"


def test_the_scripts_words_are_german(admin_client):
    [field] = code_inputs(german_page(admin_client))
    assert field["data-copy"] == "Kopieren" and field["data-copied"] == "Kopiert"
    assert field["data-unsaved"] == "Noch nicht gespeichert."
    assert field["data-taken"] == "Erscheinungsbild übernommen. Mit «Speichern» behalten."
    assert field["data-error"] == "Diesen Code kann die Website nicht lesen. Bitte den ganzen Code einfügen."


def test_the_paste_field_is_german(admin_client):
    html = german_page(admin_client)
    assert re.search(r'<label[^>]*for="id_apply_code"[^>]*>Code einfügen:</label>', html)
    found = re.search(r'<div class="help" id="id_apply_code_helptext">\s*<div>(.*?)</div>', html, re.S)
    assert unescape(found.group(1)) == (
        "Fügen Sie einen Code ein, um sein Erscheinungsbild zu übernehmen. Gespeichert wird es erst "
        "mit «Speichern».")


def test_the_refusal_is_german(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(apply_code="Hallo"), **DE)
    assert response.status_code == 200
    assert response.context["adminform"].form.errors["apply_code"] == [
        "Diesen Code kann die Website nicht lesen. Bitte den ganzen Code einfügen."]
