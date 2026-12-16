"""German for round 68, compare with the saved look: the button and the line under it
(Ruling 2460). The previews are «die Vorschau», the look «Erscheinungsbild», as elsewhere in
the editor."""
import re
from html import unescape

import pytest

from tests.test_appearance_admin import CHANGE_URL
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def test_the_button_and_its_line_are_german(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    button = re.search(r'<button type="button" class="appearance-compare" aria-pressed="false" hidden>([^<]*)</button>', html)
    said = re.search(r'<p class="appearance-compare-said" hidden>([^<]*)</p>', html)
    assert button and unescape(button.group(1)) == "Gespeichertes Erscheinungsbild zeigen"
    assert said and unescape(said.group(1)) == (
        "Die Vorschau zeigt das gespeicherte Erscheinungsbild. "
        "Drücken Sie nochmals, um Ihre Änderungen zu sehen."
    )
