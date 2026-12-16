"""German for round 7 (the design studio) and the waiting list's final review messages."""
from datetime import timedelta

import pytest
from django.utils import timezone

from tests.factories import make_session, make_signup
from tests.test_admin import change_url, session_post
from tests.test_appearance_admin import CHANGE_URL
from tests.test_cover_admin import with_cover
from tests.test_stale_admin_pages import busy_session, deregister_meanwhile
from tests.test_waiting_admin import notes, signup_post, signup_url
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
WAITING = "waiting"


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def editor(admin_client) -> str:
    Appearance.load()
    return admin_client.get(CHANGE_URL, **DE).content.decode()


def test_the_header_field_in_german(admin_client):
    html = editor(admin_client)
    assert '<label class="required" for="id_header">Kopfzeile:</label>' in html
    assert '<option value="light" selected>Hell</option>' in html
    assert '<option value="colour">Vereinsfarbe</option>' in html
    assert "Das Band zuoberst auf jeder Seite." in html


def test_the_page_switch_in_german(admin_client):
    html = editor(admin_client)
    assert ">Anzeigen<" in html
    assert ">Startseite</button>" in html
    assert ">Anlass-Seite</button>" in html


def test_the_cover_swatches_label_in_german(admin_client):
    with_cover()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert 'data-cover-swatches-label="Aus Ihrem Titelbild:"' in html


def test_a_stale_signup_page_is_refused_in_german(admin_client):
    _s, leaving, _other, waiting = busy_session()
    stale = signup_post(waiting, name="Tippfehler")
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(signup_url(waiting), stale, **DE)
    assert r.status_code == 200
    assert (
        "Diese Anmeldung wurde inzwischen geändert, von der Familie oder durch die Warteliste. "
        "Laden Sie die Seite neu, um die Änderung zu sehen."
    ) in r.content.decode()


def test_who_moved_up_and_who_is_too_big_in_german(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    now = timezone.now()
    make_signup(s, status=WAITING, name="Amrein", adults=1, children=0,
                waiting_since=now - timedelta(hours=1))
    make_signup(s, status=WAITING, name="Keller", adults=2, children=3, waiting_since=now)
    r = admin_client.post(change_url(s), session_post(s, max_people=3), **DE)
    assert ("info", "Von der Warteliste nachgerückt: Amrein.") in notes(r)
    assert (
        "warning",
        "Diese Familien auf der Warteliste sind grösser als die neue maximale Personenzahl "
        "und können nicht nachrücken: Keller. Bitte informieren Sie sie.",
    ) in notes(r)
