"""German for round 36 (the Appearance editor in sections)."""
import pytest
from django.core.cache import cache
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_editor_sections import HEADING

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def editor_in_german(client):
    set_appearance()
    response = client.get(CHANGE_URL, **DE)
    assert response.status_code == 200
    return response.content.decode()


def test_the_section_headings_in_german(admin_client):
    html = editor_in_german(admin_client)
    with translation.override("de"):  # round 38's section; its German comes with that round's
        notice = translation.gettext("Notice")
    assert [title for _label, _id, title in HEADING.findall(html)] == [
        "Ihr Verein", notice, "Farben", "Schriften", "Formen und Kopfzeile", "Startseite", "Titelbild",
        "Kontakt", "Eigene Vorlagen",
    ]


def test_the_link_to_the_previews_in_german(admin_client):
    html = editor_in_german(admin_client)
    assert '<a href="#appearance-previews-heading">Vorschau ansehen</a>' in html
