"""German for round 38 (a notice from the club)."""
import re
from datetime import date

import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_the_band_in_german(client):
    set_appearance(notice_text="Sommerpause bis 12. August")
    html = client.get("/", **DE).content.decode()
    assert '<section class="notice-band" style="--col:64rem" aria-label="Hinweis des Vereins">' in html  # Ruling 3424


def test_the_notice_section_in_german(admin_client):
    set_appearance(notice_text="Sommerpause bis 12. August", notice_until=date(2020, 8, 12))
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert re.search(r'<h2 id="[\w-]+" class="fieldset-heading">Hinweis</h2>', html)
    assert re.search(r'<label for="id_notice_text">Hinweis:</label>', html)
    assert re.search(r'<label for="id_notice_until">Anzeigen bis:</label>', html)
    assert ("Eine kurze Zeile zuoberst auf jeder Seite, zum Beispiel «Sommerpause bis 12. August». "
            "Leer lassen für keinen Hinweis.") in html
    assert "Optional. Der Hinweis verschwindet nach diesem Tag von selbst." in html
    assert ('<p class="appearance-notice-ended">Dieser Hinweis ist am 12. August 2020 abgelaufen '
            "und wird nicht mehr angezeigt.</p>") in html
