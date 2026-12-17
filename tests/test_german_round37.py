"""German for round 37 (a session in the spotlight)."""
import re

import pytest
from django.core.cache import cache
from django.urls import reverse

from tests.factories import make_session
from tests.test_admin import change_url
from tests.test_spotlight import later, spot

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_the_spotlight_in_german(client):
    make_session(title="Sommerfest", spotlight=True, max_people=30,
                 starts_at=later(6, 20, 14), ends_at=later(6, 20, 17))
    html = client.get("/", **DE).content.decode()
    card = spot(html)
    assert '<h2 id="spotlight-heading">Nicht verpassen</h2>' in html
    when = re.search(r'<span class="spotlight-when" id="spotlight-when">([^<]*)</span>', card).group(1)
    assert re.fullmatch(r"\w+, \d{1,2}\. \w+ \d{4} ·\u00a014:00\u2060–\u206017:00", when), when
    assert when.split(",")[0] in {"Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"}
    assert "Anmelden" in card


def test_the_tick_and_the_filter_in_german(admin_client):
    session = make_session(title="Sommerfest", starts_at=later(6))
    form = admin_client.get(change_url(session), **DE).content.decode()
    assert re.search(r'<label class="vCheckboxLabel" for="id_spotlight">Im Rampenlicht zeigen</label>', form)
    assert "Der nächste so markierte Anlass erscheint gross zuoberst auf der Startseite, über der Liste." in form
    listing = admin_client.get(reverse("admin:signups_session_changelist"), **DE).content.decode()
    assert "Nach Rampenlicht" in listing
