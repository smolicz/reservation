"""German for round 89, the waiting list says so («Die Warteliste sagt es»): the sent page, the
confirmation email's subject, the pending page and «Meine Anmeldungen» (Rulings 4411, 4434)."""
import re
from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone

from signups import messages
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
TITLE = "Waldnachmittag mit Feuerstelle"
WEEKDAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

STEP_AUTOMATIC = ("Tippen Sie auf den Link darin, um auf die Warteliste zu kommen. Wird ein Platz frei, erhalten "
                  "Sie ihn automatisch und wir schicken Ihnen eine E-Mail.")
STEP_BY_HAND = ("Tippen Sie auf den Link darin, um auf die Warteliste zu kommen. Wird ein Platz frei, meldet sich "
                "der Verein bei Ihnen.")
ALREADY = "Schon angemeldet? Dann führt Sie der Link in der E-Mail zu Ihrer Anmeldung."
SUBJECT = "Warteliste – bitte bestätigen Sie Ihre Anmeldung: "
STATE = "Warteliste · noch nicht bestätigt"
COUNTS = "Ihre Anmeldung zählt, sobald Sie sie bestätigt haben."
FULL_LINE = "Der Anlass ist im Moment ausgebucht. Wenn Sie bestätigen, kommen Sie auf die Warteliste."


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"  # the emails are in the installation's language


class OnlinePayments:
    moves_up_waiting_list = False

    def checkout_url(self, signup, return_url):
        return "https://pay.example/checkout"


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def full_session(**overrides):
    start = timezone.localtime(timezone.now() + timedelta(days=7)).replace(hour=14, minute=0, second=0,
                                                                           microsecond=0)
    session = make_session(title=TITLE, max_people=2, starts_at=start, ends_at=start + timedelta(hours=3),
                           **overrides)
    make_signup(session, adults=1, children=1)
    return session


def short(session) -> str:
    """The date chip's short date in German, «Do 24.12.», with the year when it is another's."""
    start = timezone.localtime(session.starts_at)
    year = str(start.year) if start.year != timezone.localdate().year else ""
    return f"{WEEKDAYS[start.weekday()]} {start.day}.{start.month}.{year}"


MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]
WEEKDAYS_FULL = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


def full(session) -> str:
    """The date chip's full date for screen readers, «, Donnerstag, 24. Dezember 2026» (Ruling 4461c)."""
    start = timezone.localtime(session.starts_at)
    return (f'<span class="vh">, {WEEKDAYS_FULL[start.weekday()]}, {start.day}. {MONTHS[start.month - 1]} '
            f'{start.year}</span>')


def get(client, path) -> str:
    response = client.get(path, **DE)
    assert response.status_code == 200
    return response.content.decode()


def test_the_sent_page_says_waiting_list_in_german(client):
    session = full_session()
    html = get(client, reverse("signup_sent", args=[session.public_id]) + "?wait=2")
    assert f"{short(session)}{full(session)} ·&nbsp;14:00\u2060\u2013\u206017:00" in html
    words = text(html)
    assert "Ausgebucht, Warteliste offen" in words
    assert STEP_AUTOMATIC in words and ALREADY in words


def test_the_sent_page_by_hand_in_german(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_german_round89.OnlinePayments"
    session = full_session()
    assert STEP_BY_HAND in text(get(client, reverse("signup_sent", args=[session.public_id]) + "?wait=2"))


def test_the_confirmation_email_in_german():
    session = full_session()
    signup = make_signup(session, status=Signup.Status.PENDING, adults=1, children=0)
    message = messages.build_message(messages.CONFIRM, signup)
    assert message.subject == SUBJECT + TITLE
    assert ">Auf die Warteliste setzen</a>" in message.html
    body = message.body
    assert body.index(FULL_LINE) < body.index("Bitte bestätigen Sie Ihre Anmeldung, indem Sie diesen Link öffnen:")


def test_the_dated_subject_in_german():
    session = full_session()
    later = session.starts_at + timedelta(days=7)
    make_session(title=TITLE, starts_at=later, ends_at=later + timedelta(hours=3))
    waits = make_signup(session, status=Signup.Status.PENDING, adults=1, children=0)
    assert messages.build_message(messages.CONFIRM, waits).subject == f"{SUBJECT}{TITLE}, {short(session)}"
    roomy = make_session(title="Basteln", max_people=10)
    make_session(title="Basteln", starts_at=roomy.starts_at + timedelta(days=7),
                 ends_at=roomy.ends_at + timedelta(days=7))
    fits = make_signup(roomy, status=Signup.Status.PENDING)
    assert messages.build_message(messages.CONFIRM, fits).subject == (
        f"Bitte bestätigen Sie Ihre Anmeldung: Basteln, {short(roomy)}")


def test_the_pending_page_in_german(client):
    waits = make_signup(full_session(), status=Signup.Status.PENDING, adults=1, children=0)
    words = text(get(client, reverse("manage", args=[waits.token])))
    assert STATE in words and FULL_LINE in words and "Auf die Warteliste setzen" in words
    fits = make_signup(make_session(max_people=10), status=Signup.Status.PENDING)
    words = text(get(client, reverse("manage", args=[fits.token])))
    assert COUNTS in words and "Anmeldung bestätigen" in words and "Wartet auf Bestätigung" in words


def test_my_signups_in_german():
    waits = make_signup(full_session(), status=Signup.Status.PENDING, adults=1, children=0)
    message = messages.build_my_signups([waits], 0, "de")
    assert f"{STATE}\nAuf die Warteliste setzen: " in message.body
    assert STATE in message.html


def test_the_card_the_confirm_page_and_the_404_in_german(client):
    session = full_session()
    html = get(client, reverse("session_detail", args=[session.public_id]))
    card = text(html[html.index('<section class="card" id="signup"'):])
    assert card.startswith("Warteliste Dieser Anlass ist ausgebucht. Tragen Sie sich auf der Warteliste ein:")
    waits = make_signup(session, status=Signup.Status.PENDING, adults=1, children=0)
    words = text(get(client, reverse("confirm", args=[waits.token])))
    assert words.index("Weitere Anlässe ansehen") < words.index("Ändern oder von der Warteliste abmelden")
    missing = client.get("/m/nichts/", **DE).content.decode()
    main = text(missing[missing.index("<main"):missing.index("</main>")])
    assert "Kommende Anlässe ansehen Meine Anmeldungen" in main
