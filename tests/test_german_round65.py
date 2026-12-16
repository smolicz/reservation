"""German for round 65, point at the preview: the hint under the preview's heading (Ruling 2160).
The outline's labels are the fields' own names, already German (tested in
test_point_at_the_preview)."""
import re
from html import unescape

import pytest

from tests.test_appearance_admin import CHANGE_URL
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
HINT = "Klicken Sie auf einen Teil der Vorschau, um zu seiner Einstellung zu springen."


def test_the_hint_is_german(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    found = re.search(r'<p class="appearance-pick-hint" hidden>([^<]*)</p>', html)
    assert found and unescape(found.group(1)) == HINT
