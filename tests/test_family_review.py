"""Round 60, the code review: no filtering by answer, answers kept to the end of the session's
day, a move taking the answer to the same question only, nothing written to a cancelled
sign-up, and the sent page saying where an answer is changed (Rulings 1662-1666)."""
from datetime import UTC, datetime, timedelta
from io import StringIO
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup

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
