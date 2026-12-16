"""Round 60, the code review: no filtering by answer, answers kept to the end of the session's
day, a move taking the answer to the same question only, nothing written to a cancelled
sign-up, and the sent page saying where an answer is changed (Rulings 1662-1666)."""
import re
from datetime import UTC, datetime, timedelta
from io import StringIO
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import pytest
from django.contrib import messages
from django.contrib.messages import get_messages
from django.core import mail
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_family_question import answer_post, ended_yesterday, signup_page

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
QUESTION = "Allergies, or anything we should know?"
SECRET = "Nuss allergy, carries an EpiPen"
ZURICH = ZoneInfo("Europe/Zurich")


def local(*moment, fold=0) -> datetime:
    """A moment on the club's clock (TIME_ZONE)."""
    return datetime(*moment, tzinfo=ZURICH, fold=fold)


def ending(end, **values):
    """A session of two hours that asks the question and ends at this moment."""
    return make_session(starts_at=end - timedelta(hours=2), ends_at=end, question=QUESTION, **values)


def purge_at(now, monkeypatch) -> str:
    """Run the purge with the clock at this moment; its first line."""
    monkeypatch.setattr(timezone, "now", lambda: now)
    out = StringIO()
    call_command("purge_old_signups", stdout=out)
    return out.getvalue().splitlines()[0]


def answer_of(signup) -> str:
    return Signup.objects.get(pk=signup.pk).answer


# ---- no filtering by answer (Rulings 1650n, 1662) ----

def signups_list(admin_client, **query):
    return admin_client.get(f"{reverse('admin:signups_signup_changelist')}?{urlencode(query)}", **EN)


@pytest.mark.parametrize("lookup", ["answer__icontains", "answer", "answer__regex", "answer__isnull"])
def test_the_signups_list_refuses_a_filter_by_answer(admin_client, lookup):
    make_signup(make_session(question=QUESTION), name="Anna", answer=SECRET)
    assert signups_list(admin_client, **{lookup: "Nuss"}).status_code == 400


def test_the_signups_list_and_its_filters_still_work(admin_client):
    s = make_session(question=QUESTION)
    make_signup(s, name="Anna", email="anna@example.ch", answer=SECRET)
    for query in (
        {}, {"status__exact": "confirmed"}, {"late_cancel__exact": "0"}, {"no_show__exact": "0"},
        {"manual__exact": "0"}, {"session__id__exact": s.pk}, {"q": "Anna"}, {"q": "anna@example"},
        {"o": "1"},
    ):
        response = signups_list(admin_client, **query)
        assert response.status_code == 200, query
        assert "Anna" in response.content.decode(), query
    # The search looks in the name and the email only (Ruling 1650n).
    assert "Anna" not in signups_list(admin_client, q="Nuss").content.decode()


def test_the_sessions_list_refuses_a_filter_through_to_the_answers(admin_client):
    make_signup(make_session(question=QUESTION), answer=SECRET)
    url = reverse("admin:signups_session_changelist")
    assert admin_client.get(f"{url}?signups__answer__icontains=Nuss", **EN).status_code == 400


# ---- answers expire at the end of the session's day (Ruling 1663) ----

def test_answers_expire_at_the_midnight_after_the_sessions_day():
    s = ending(local(2026, 12, 16, 18, 0))
    assert not s.answers_expired(now=s.ends_at)
    assert not s.answers_expired(now=local(2026, 12, 16, 23, 59, 59))
    assert s.answers_expired(now=local(2026, 12, 17, 0, 0))  # six hours after the end
    assert s.answers_expired(now=local(2027, 1, 16, 12, 0))
    # A session that ends at midnight ends on the new day, and is kept to its end.
    late = ending(local(2026, 12, 17, 0, 0))
    assert not late.answers_expired(now=local(2026, 12, 17, 23, 59, 59))
    assert late.answers_expired(now=local(2026, 12, 18, 0, 0))


# 28 March 2027 has 23 hours (02:00 becomes 03:00), 31 October 2027 has 25 (03:00 becomes
# 02:00 again). Each session's answers go at the midnight after its day, local time, and the
# daily purge at 03:15 (README) clears them that same morning, never the morning before.
@pytest.mark.parametrize("end, expires_utc, purged_at", [
    # An evening session the day before the short day: gone four hours after its end.
    (local(2027, 3, 27, 20, 0), datetime(2027, 3, 27, 23, 0, tzinfo=UTC), local(2027, 3, 28, 3, 15)),
    # One that ends at 00:30, half an hour into the short day: kept to the end of it.
    (local(2027, 3, 28, 0, 30), datetime(2027, 3, 28, 22, 0, tzinfo=UTC), local(2027, 3, 29, 3, 15)),
    (local(2027, 10, 30, 20, 0), datetime(2027, 10, 30, 22, 0, tzinfo=UTC), local(2027, 10, 31, 3, 15)),
    (local(2027, 10, 31, 0, 30), datetime(2027, 10, 31, 23, 0, tzinfo=UTC), local(2027, 11, 1, 3, 15)),
], ids=["27.03 evening", "28.03 00:30", "30.10 evening", "31.10 00:30"])
def test_across_a_daylight_saving_night(monkeypatch, end, expires_utc, purged_at):
    s = ending(end)
    signup = make_signup(s, answer=SECRET)
    assert not s.answers_expired(now=expires_utc - timedelta(seconds=1))
    assert s.answers_expired(now=expires_utc)
    the_morning_before = purged_at - timedelta(days=1)  # on the wall clock: 03:15 the day before
    assert purge_at(the_morning_before, monkeypatch) == "Cleared 0 answers."
    assert answer_of(signup) == SECRET
    assert purge_at(purged_at, monkeypatch) == "Cleared 1 answers."
    assert answer_of(signup) == ""


@pytest.mark.parametrize("now", [
    local(2026, 12, 16, 15, 0),
    local(2026, 12, 16, 23, 59, 59),
    local(2026, 12, 17, 0, 0),
    local(2026, 12, 17, 3, 15),
    local(2027, 3, 28, 1, 59, 59),  # the last second before the clocks jump
    local(2027, 3, 28, 3, 15),
    local(2027, 10, 31, 2, 30),  # the hour that comes twice: the first time
    local(2027, 10, 31, 2, 30, fold=1),  # and the second
], ids=str)
def test_the_purge_clears_exactly_what_the_pages_stopped_showing(monkeypatch, now):
    midnight = local(*now.astimezone(ZURICH).timetuple()[:3])  # today's start on the club's clock
    instant = now.astimezone(UTC)  # counted in UTC, so a second is a second on any night
    ends = [
        midnight.astimezone(UTC) + delta
        for delta in (-timedelta(days=2), -timedelta(seconds=1), timedelta(0), timedelta(seconds=1))
    ] + [instant - timedelta(seconds=1), instant, instant + timedelta(hours=1)]
    signups = [make_signup(ending(end), answer=SECRET) for end in ends]
    purge_at(now, monkeypatch)
    for signup, end in zip(signups, ends, strict=True):
        session = signup.session
        cleared = answer_of(signup) == ""
        assert cleared == session.answers_expired() == session.answers_expired(now=now) == (end < midnight), end


# ---- a move takes the answer only to the same question (Ruling 1664) ----

MOVED_AWAY = "The new session does not ask the same question, so the family's answer was removed."


def notices(response) -> list:
    return [(message.level, str(message)) for message in get_messages(response.wsgi_request)]


def move(admin_client, signup, to, **changes):
    response = admin_client.post(signup_page(signup), answer_post(signup, session=to.pk, **changes), **EN)
    assert response.status_code == 302
    assert Signup.objects.get(pk=signup.pk).session_id == to.pk
    return response


@pytest.mark.parametrize("old, new", [
    (QUESTION, "Anything we should know?"),
    (QUESTION, ""),  # an empty question is another question
    ("", QUESTION),  # the question was removed from the old session, Ruling 1634
])
def test_a_move_to_another_question_removes_the_answer_and_says_so(admin_client, old, new):
    signup = make_signup(make_session(question=old), answer=SECRET)
    response = move(admin_client, signup, make_session(title="Elsewhere", question=new))
    assert answer_of(signup) == ""
    assert (messages.WARNING, MOVED_AWAY) in notices(response)


@pytest.mark.parametrize("old, new", [
    (QUESTION, QUESTION),
    (QUESTION, f"  {QUESTION} "),  # compared without the spaces at either end
    ("", ""),
])
def test_a_move_to_the_same_question_keeps_the_answer_and_says_nothing(admin_client, old, new):
    signup = make_signup(make_session(question=old), answer=SECRET)
    response = move(admin_client, signup, make_session(title="Elsewhere", question=new))
    assert answer_of(signup) == SECRET
    assert MOVED_AWAY not in [text for _level, text in notices(response)]


def test_a_move_without_an_answer_says_nothing(admin_client):
    signup = make_signup(make_session(question=QUESTION))
    response = move(admin_client, signup, make_session(title="Elsewhere", question="Another?"))
    assert answer_of(signup) == ""
    assert MOVED_AWAY not in [text for _level, text in notices(response)]


def test_an_answer_typed_with_the_move_goes_only_to_the_same_question(admin_client):
    s = make_session(question=QUESTION)
    same, other = make_session(question=QUESTION), make_session(question="Another?")
    signup = make_signup(s, answer=SECRET)
    move(admin_client, signup, same, answer="Typed by phone")
    assert answer_of(signup) == "Typed by phone"
    signup.refresh_from_db()
    response = move(admin_client, signup, other, answer="Typed again")
    assert answer_of(signup) == ""
    assert (messages.WARNING, MOVED_AWAY) in notices(response)


@pytest.mark.parametrize("new", [QUESTION, "Another?"])
def test_an_expired_answer_never_goes_along_though_the_page_had_no_box(admin_client, new):
    # Its session ended before today and the purge has not run: the page shows no box, the
    # save writes the answer all the same, and says nothing of an answer it never showed.
    signup = make_signup(ended_yesterday(), answer=SECRET)
    page = admin_client.get(signup_page(signup), **EN)
    assert "answer" not in page.context["adminform"].form.base_fields
    response = move(admin_client, signup, make_session(title="Elsewhere", question=new))
    assert answer_of(signup) == ""
    assert MOVED_AWAY not in [text for _level, text in notices(response)]


# ---- nothing is written to a cancelled sign-up (Ruling 1665) ----

def updates_in(captured) -> list[str]:
    return [q["sql"] for q in captured.captured_queries if q["sql"].startswith("UPDATE")]


@pytest.mark.parametrize("changes", [{}, {"children": 3}], ids=["the answer only", "with the numbers"])
def test_an_old_tab_sent_after_deregistering_writes_nothing(client, changes):
    s = make_session(question=QUESTION, max_people=10)
    signup = make_signup(s, adults=1, children=1, answer=SECRET)
    make_signup(s, status=Signup.Status.WAITING, adults=1, children=0)
    services.cancel_signup(signup)  # in the other tab
    mail.outbox.clear()
    data = {"action": "update", "adults": 1, "children": 1, "answer": "Rewritten", **changes}
    with CaptureQueriesContext(connection) as captured:
        response = client.post(reverse("manage", args=[signup.token]), data, **EN)
    # As for any other stale post: back to the page, which shows the sign-up as it is.
    assert response.status_code == 302 and response.url == reverse("manage", args=[signup.token])
    saved = Signup.objects.get(pk=signup.pk)
    assert (saved.status, saved.adults, saved.children, saved.answer) == (Signup.Status.CANCELLED, 1, 1, SECRET)
    assert updates_in(captured) == [] and mail.outbox == []


def test_change_answer_leaves_a_cancelled_signup_alone():
    signup = make_signup(make_session(question=QUESTION), answer=SECRET)
    read_before = Signup.objects.get(pk=signup.pk)  # the page read it still signed up
    services.cancel_signup(signup)
    services.change_answer(read_before, "Rewritten")
    assert answer_of(signup) == SECRET


def test_change_numbers_leaves_a_cancelled_signup_alone():
    s = make_session(question=QUESTION, max_people=4)
    signup = make_signup(s, adults=2, children=0, answer=SECRET)
    read_before = Signup.objects.get(pk=signup.pk)
    services.cancel_signup(signup)
    assert services.change_numbers(read_before, 1, 0, answer="Rewritten") == 0
    saved = Signup.objects.get(pk=signup.pk)
    assert (saved.adults, saved.children, saved.answer) == (2, 0, SECRET)


# ---- a sent form with an answer says where the answer is changed (Ruling 1666) ----

ANSWER_STAYS = "Already signed up? Then your earlier answer stays; you can change it with the link in the email."
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")


def send(client, s, **changes):
    response = client.post(reverse("session_detail", args=[s.public_id]), {**FORM, **changes}, **EN)
    assert response.status_code == 302
    assert "Nuss" not in response.url and "Earlier" not in response.url  # never the answer itself
    return response


def sent_page(client, response) -> str:
    page = client.get(response.url, **EN)
    assert page.status_code == 200
    return page.content.decode()


@pytest.mark.parametrize("status", ["new", *Signup.Status.values])
def test_a_sent_form_with_an_answer_says_where_it_is_changed(client, status):
    s = make_session(question=QUESTION, max_people=10)
    if status != "new":
        make_signup(s, email="anna@example.ch", status=status, answer="Earlier")
    response = send(client, s, answer=SECRET)
    assert response.url == reverse("signup_sent", args=[s.public_id]) + "?answered=1"
    html = sent_page(client, response)
    assert html.count(ANSWER_STAYS) == 1 and "Nuss" not in html and "Earlier" not in html


def test_the_page_is_the_same_whether_the_address_was_signed_up_or_not(client):
    s = make_session(question=QUESTION)
    make_signup(s, email="anna@example.ch", answer="Earlier")
    again = send(client, s, answer=SECRET)
    new = send(client, s, email="bea@example.ch", answer=SECRET)
    caught = send(client, s, email="bot@example.ch", answer=SECRET, website="https://spam.example")
    assert again.url == new.url == caught.url
    token = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')  # new for every page
    assert token.sub("", sent_page(client, again)) == token.sub("", sent_page(client, new))


@pytest.mark.parametrize("status", ["new", *Signup.Status.values])
@pytest.mark.parametrize("answer", ["", "   "])
def test_without_an_answer_the_page_is_as_before(client, status, answer):
    s = make_session(question=QUESTION, max_people=10)
    if status != "new":
        make_signup(s, email="anna@example.ch", status=status, answer="Earlier")
    response = send(client, s, answer=answer)
    assert response.url == reverse("signup_sent", args=[s.public_id])
    assert ANSWER_STAYS not in sent_page(client, response)


def test_without_a_question_a_posted_answer_says_nothing(client):
    s = make_session()
    response = send(client, s, answer=SECRET)
    assert response.url == reverse("signup_sent", args=[s.public_id])
    assert ANSWER_STAYS not in sent_page(client, response)
