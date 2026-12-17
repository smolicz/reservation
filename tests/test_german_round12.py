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
    # Cards since round 94 (Ruling 4932), read as the select's options were.
    from tests.test_choice_cards import cards_of

    options, checked = cards_of(html, "font")
    assert ("modern", "Modern") in options and ("legible", "Gut lesbar") in options and checked == "legible"
    assert (
        "«Standard» verwendet die Schrift des jeweiligen Geräts. Die anderen Schriften liefert "
        "die Website mit, so sehen alle Familien dieselbe Schrift."
    ) in html
