"""German for round 66, months side by side: the words of the two buttons, for screen readers
(Ruling 2260)."""
import re

import pytest

from tests.test_appearance_admin import set_appearance
from tests.test_month_overview import months_of, zurich  # noqa: F401  (a fixture)

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def test_the_buttons_words_are_german(client, zurich):  # noqa: F811
    months_of(3)
    set_appearance(month_overview=True)
    html = client.get("/", **DE).content.decode()
    nav = re.search(r'<div class="month-nav" hidden>(.*?)</div>', html, re.S).group(1)
    assert re.findall(r'<span class="vh">([^<]*)</span>', nav) == ["Vorheriger Monat", "Nächster Monat"]
