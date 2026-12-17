"""German for round 46, at the door: the attendance page, its live line, the no-show step,
and «Demnächst» (the club's own language, Swiss German with «ss»)."""
import re
from datetime import timedelta

import pytest
from django.contrib.messages import get_messages
from django.utils import timezone, translation

from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_at_the_door import TICK, started, url

pytestmark = pytest.mark.django_db
FETCH_DE = {"HTTP_X_REQUESTED_WITH": "fetch"}


def page(client, s):
    return client.get(url(s)).content.decode()


def said(response, client):
    """The messages of this response; the page is then read, so the next starts empty."""
    text = [str(m) for m in get_messages(response.wsgi_request)]
    client.get(response["Location"])
    return text


def test_the_field_is_named_in_german():
    with translation.override("de"):
        assert str(Signup._meta.get_field("arrived_at").verbose_name) == "angekommen um"


def test_the_page_its_toggles_and_its_live_line_are_german(admin_client):
    s = started(title="Waldnachmittag")
    make_signup(s, name="Lina Roth", adults=1, children=1)
    make_signup(s, name="Bert Came", adults=1, children=2, arrived_at=TICK)
    html = page(admin_client, s)
    assert "<title>Waldnachmittag | Anwesenheitsliste |" in html  # Ruling 3127
    assert 'aria-label="Da: Lina Roth"' in html and 'aria-label="Da: Bert Came"' in html
    assert ">Da</button>" in html
    assert 'data-error="Nicht gespeichert – bitte nochmals tippen."' in html
    assert ">Da: 1 von 2 Familien · 3 von 5 Personen</p>" in html
    assert "Alle ohne «Da» als nicht erschienen markieren (1 Familie)" in html


def test_one_of_one_is_singular_by_its_total(admin_client):
    s = started()
    make_signup(s, adults=1, children=0, arrived_at=TICK)
    html = page(admin_client, s)
    assert ">Da: 1 von 1 Familie · 1 von 1 Person</p>" in html
    assert "Alle sind da – nichts zu markieren" in html


def test_the_answer_to_a_tick_is_german(admin_client):
    s = started()
    lina = make_signup(s, adults=2, children=0)
    make_signup(s, adults=1, children=1)
    r = admin_client.post(url(s), {"signup": lina.pk, "arrived": "1"}, **FETCH_DE)
    assert r.json()["line"] == "Da: 1 von 2 Familien · 2 von 4 Personen"


def test_the_no_show_step_reports_in_german(admin_client):
    s = started()
    make_signup(s)
    make_signup(s)
    r = admin_client.post(url(s), {"action": "no_shows"})
    assert said(r, admin_client) == ["2 Familien als nicht erschienen markiert."]
    one = started(title="Eine")
    make_signup(one)
    assert said(admin_client.post(url(one), {"action": "no_shows"}), admin_client) == [
        "1 Familie als nicht erschienen markiert."
    ]
    assert said(admin_client.post(url(s), {"action": "no_shows"}), admin_client) == [
        "Nichts geändert: Alle ohne «Da» sind bereits als nicht erschienen markiert."
    ]


def test_a_called_off_session_says_so_in_german(admin_client):
    s = started(cancelled_at=timezone.now())
    make_signup(s)
    assert "<strong>Dieser Anlass ist abgesagt.</strong>" in page(admin_client, s)


def test_coming_up_says_record_attendance_in_german(admin_client):
    start = timezone.now().replace(microsecond=0) + timedelta(minutes=30)
    if timezone.localtime(start).date() != timezone.localdate():
        start = timezone.now().replace(microsecond=0) - timedelta(minutes=30)  # under way
    s = make_session(starts_at=start, ends_at=start + timedelta(hours=2))
    html = admin_client.get("/admin/").content.decode()
    assert re.findall(rf'<a href="{re.escape(url(s))}"[^>]*>([^<]*)</a>', html) == [
        "Anwesenheit erfassen"
    ]
