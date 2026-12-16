"""German for round 34 (your own styles)."""
import re
from html import unescape

import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance
from tests.test_own_styles import SIX, make_styles, pks
from theming.models import SavedStyle

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def editor(client):
    return unescape(client.get(CHANGE_URL, **DE).content.decode())


def test_the_section_and_the_row_in_german(admin_client):
    set_appearance()
    make_styles("Sommer")
    html = editor(admin_client)
    assert '<h3 id="appearance-styles-heading">Eigene Vorlagen</h3>' in html
    assert re.search(r"<h2[^>]*>\s*Eigene Vorlagen\s*</h2>", html)
    assert re.search(r'<label[^>]*for="id_save_style_as"[^>]*>Dieses Erscheinungsbild als Vorlage speichern:</label>', html)
    assert ("Geben Sie ihr einen Namen, zum Beispiel «Sommer» oder «Weihnachtsmarkt». Sie wird beim "
            "Speichern dieser Seite mit dem Erscheinungsbild gespeichert und erscheint oben unter "
            "«Eigene Vorlagen». Ein Name, den Sie schon verwendet haben, ersetzt diese Vorlage. "
            "Höchstens sechs.") in html
    assert re.search(r"<label[^>]*>Vorlagen entfernen:</label>", html)


def test_the_messages_in_german(admin_client):
    set_appearance()
    make_styles("Winter")
    response = admin_client.post(CHANGE_URL, form_data(remove_styles=pks("Winter"), save_style_as="Sommer"),
                                 follow=True, **DE)
    found = [unescape(text) for text in re.findall(r'<li class="success">(.*?)</li>', response.content.decode())]
    assert found[:2] == ["Vorlage «Winter» entfernt.", "Vorlage «Sommer» gespeichert."]


def test_the_limit_in_german(admin_client):
    set_appearance()
    make_styles(*SIX)
    html = unescape(admin_client.post(CHANGE_URL, form_data(save_style_as="Siebte"), **DE).content.decode())
    assert "Sie haben schon sechs Vorlagen. Entfernen Sie eine, um eine weitere zu speichern." in html
    assert SavedStyle.objects.count() == 6


def test_the_model_names_in_german():
    from django.utils import translation

    with translation.override("de"):
        assert str(SavedStyle._meta.verbose_name) == "eigene Vorlage"
        assert str(SavedStyle._meta.verbose_name_plural) == "eigene Vorlagen"
