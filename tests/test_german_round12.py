"""German for round 12 (fonts everywhere): the two new choices and the font help."""
import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_the_new_font_choices_and_help_in_german(admin_client):
    set_appearance(font="legible")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert '<option value="modern">Modern</option>' in html
    assert '<option value="legible" selected>Gut lesbar</option>' in html
    assert (
        "«Standard» verwendet die Schrift des jeweiligen Geräts. Die anderen Schriften kommen "
        "mit der Website, so sehen alle Familien dieselben Buchstaben."
    ) in html
