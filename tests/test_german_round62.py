"""German for round 62, a cover in the club's colours: the editor's field, its three choices
and its help (Ruling 1860)."""
import re
from html import unescape

import pytest
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL
from tests.test_header_edge import with_cover
from theming.forms import AppearanceForm
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
LABEL = "Farben des Bildes"
HELP = "Vom Browser gezeichnet: Die Datei bleibt, wie sie ist, und Linkvorschauen zeigen das Bild wie aufgenommen."
CHOICES = [("none", "Wie aufgenommen"), ("soft", "Sanft getönt"), ("duo", "In den Vereinsfarben")]


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_models_words_are_german():
    with translation.override("de"):
        field = Appearance._meta.get_field("cover_tint")
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
        assert [(value, str(label)) for value, label in field.choices] == CHOICES


def test_the_forms_words_are_german():
    with translation.override("de"):
        field = AppearanceForm().fields["cover_tint"]
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
        assert [(value, str(label)) for value, label in field.choices] == CHOICES


def test_the_editor_shows_them_in_german(admin_client):
    with_cover()  # the field is shown with a cover picture
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="cover_tint"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select) == CHOICES
    page = text(html)
    assert LABEL in page and HELP in page
