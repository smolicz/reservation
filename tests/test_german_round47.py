"""German for round 47, the session page at a glance: the headings, the card's badges and
its called-off note, the jobs and the notes heading."""
from datetime import timedelta

import pytest
from django.utils import timezone

from tests.factories import make_session, make_signup
from tests.test_session_at_a_glance import DE, card, change_url, heading, local, page, sess

pytestmark = pytest.mark.django_db


def test_the_headings_are_german(admin_client):
    html = page(admin_client, change_url(make_session()), DE).content.decode()
    for words in ("Was und wo", "Wann", "Plätze und Eintritt", "Bild"):
        assert f">{words}</h2>" in html, words
    assert html.index(">Was und wo</h2>") < html.index(">Wann</h2>") < html.index(">Plätze und Eintritt</h2>")


def test_a_session_that_has_taken_place_says_so_in_german(admin_client):
    s = sess(timezone.now() - timedelta(hours=3), is_example=True, max_people=10)
    html = page(admin_client, change_url(s), DE).content.decode()
    assert heading(html).endswith(
        ' <span class="gl-badge">Beispiel</span> <span class="gl-badge">Hat stattgefunden</span>')


def test_the_called_off_note_is_german(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = make_session(cancelled_at=local(2030, 3, 10, 23, 30), cancel_reason="Schnee auf den Wegen.")
    html = card(page(admin_client, change_url(s), DE).content.decode())
    assert '<p class="errornote">Abgesagt am 10. März 2030<br>Grund: Schnee auf den Wegen.</p>' in html


def test_the_jobs_and_the_notes_heading_are_german(admin_client):
    s = make_session(starts_at=timezone.now() + timedelta(days=3), ends_at=timezone.now() + timedelta(days=3, hours=2))
    make_signup(s)
    html = page(admin_client, change_url(s), DE).content.decode()
    jobs = card(html).split('<div class="gl-jobs">', 1)[1].split("</div>", 1)[0]
    for words in ("Den Familien schreiben", "Teilen", "Plakat", "Anwesenheitsliste"):
        assert f">{words}</a>" in jobs, words
    assert '<h2 id="notes-heading">Mitteilungen an die Familien</h2>' in html
