"""Round 56, «My sign-ups»: the email (Rulings 1206, 1207, 1214-1217, 1224, 1225, 1240b-1240f)."""
import datetime as dt
import zoneinfo

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone, translation
from django.utils.translation import gettext

from signups import messages
from signups.links import signup_urls
from signups.mine import coming_signups
from signups.models import Session, Signup
from tests.test_email_html import HOSTILE, Tags, preheader_of, set_appearance

pytestmark = pytest.mark.django_db

ZURICH = zoneinfo.ZoneInfo("Europe/Zurich")
ANNA = "anna@example.ch"


@pytest.fixture(autouse=True)
def site(settings):
    settings.LANGUAGE_CODE = "de"  # the page's language decides, not the installation's
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


def session_on(day, hour, title, place, public_id):
    starts = dt.datetime(2027, 3, day, hour, 0, tzinfo=ZURICH)
    return Session.objects.create(public_id=public_id, title=title, place=place, starts_at=starts,
                                  ends_at=starts + dt.timedelta(hours=2))


def three_signups():
    """A place, the second place on a waiting list, and one not confirmed yet, by date."""
    play = Signup.objects.create(
        session=session_on(6, 14, "Play afternoon", "Community hall", "mine1"), name="Anna",
        email=ANNA, adults=1, children=2, status=Signup.Status.CONFIRMED, token="tok-place")
    gym = session_on(10, 9, "Gym hour", "Gym", "mine2")
    Signup.objects.create(session=gym, name="Ben", email="ben@example.ch", status=Signup.Status.WAITING,
                          waiting_since=dt.datetime(2027, 1, 1, tzinfo=ZURICH))
    waiting = Signup.objects.create(
        session=gym, name="Anna B.", email=ANNA, adults=2, children=0, status=Signup.Status.WAITING,
        waiting_since=dt.datetime(2027, 1, 2, tzinfo=ZURICH), token="tok-waiting")
    pending = Signup.objects.create(
        session=session_on(13, 15, "Forest afternoon", "Forest", "mine3"), name="Anna",
        email=ANNA, adults=0, children=1, status=Signup.Status.PENDING, token="tok-pending")
    return [play, waiting, pending]


def build(signups=None, more=0, lang="en"):
    return messages.build_my_signups(three_signups() if signups is None else signups, more, lang)


GOLDEN_TEXT = (
    "Hello,\n"
    "\n"
    "Play afternoon\n"
    "When: Saturday, March 6, 2027, 14:00–16:00\n"
    "Where: Community hall\n"
    "Name: Anna\n"
    "Your sign-up: 1 adult ·\u00a02 children\n"
    "Change or deregister: https://club.example/m/tok-place/\n"
    "\n"
    "Gym hour\n"
    "When: Wednesday, March 10, 2027, 09:00–11:00\n"
    "Where: Gym\n"
    "Name: Anna B.\n"
    "Your sign-up: 2 adults\n"
    "On the waiting list: 2\n"
    "Change or leave the waiting list: https://club.example/m/tok-waiting/\n"
    "\n"
    "Forest afternoon\n"
    "When: Saturday, March 13, 2027, 15:00–17:00\n"
    "Where: Forest\n"
    "Name: Anna\n"
    "Your sign-up: 1 child\n"
    "Not confirmed yet\n"
    "Confirm sign-up: https://club.example/c/tok-pending/\n"
    "\n"
    "Family Club\n"
)


def test_the_subject_and_the_text_in_english():
    message = build()
    assert message.kind == messages.MY_SIGNUPS == "my_signups"
    assert message.subject == "Your sign-ups at Family Club"
    assert message.body == GOLDEN_TEXT


def test_the_questions_line_and_the_reply_address_with_a_contact():
    set_appearance(contact_email="info@club.example")
    message = build()
    assert message.body.endswith("Questions? Just reply to this email.\nFamily Club\n")
    assert message.reply_to == "info@club.example"
    assert "Questions? Just reply to this email." in message.html


def test_the_page_language_decides_german():
    """Ruling 1215: the language given, the page's, whatever is active around it."""
    with translation.override("en"):
        message = build(lang="de")
        assert translation.get_language() == "en"  # the override ends with the build
    with translation.override("de"):
        subject = gettext("Your sign-ups at %(club)s") % {"club": "Family Club"}
    assert message.subject == subject
    assert '<html lang="de">' in message.html
    for german in ("Samstag, 6. März 2027, 14:00–16:00", "Auf der Warteliste: 2", "Ändern oder abmelden",
                   "Ändern oder von der Warteliste abmelden", "Anmeldung bestätigen", "Ihre Anmeldung"):
        assert german in message.body and german in message.html, german


def test_the_html_lang_follows_the_page_not_the_installation():
    signups = three_signups()
    assert '<html lang="en">' in build(signups, lang="en").html
    assert '<html lang="de">' in build(signups, lang="de").html


def test_each_entry_has_its_title_when_where_people_and_state_in_order():
    html = build().html
    entries = [
        ("Play afternoon", "Saturday, March 6, 2027, 14:00–16:00", "Community hall", "1 adult ·\u00a02 children",
         "Change or deregister"),
        ("Gym hour", "Wednesday, March 10, 2027, 09:00–11:00", "Gym", "2 adults", "On the waiting list: 2",
         "Change or leave the waiting list"),
        ("Forest afternoon", "Saturday, March 13, 2027, 15:00–17:00", "Forest", "1 child", "Not confirmed yet",
         "Confirm sign-up"),
    ]
    starts = [html.index(words[0]) for words in entries]
    assert starts == sorted(starts) and html.index("Hello,") < starts[0]
    for words, start, end in zip(entries, starts, starts[1:] + [len(html)]):
        entry, at = html[start:end], 0
        for word in words[1:]:
            at = entry.index(word, at + 1)  # in this entry, each after the one before
    assert html.count("Not confirmed yet") == 1 and html.count("On the waiting list") == 1


def test_the_links_are_the_sign_ups_own_confirm_or_manage_link():
    """Ruling 1207: no new token; a pending sign-up's link is its confirm link."""
    signups = three_signups()
    html = build(signups).html
    play, waiting, pending = (signup_urls(signup) for signup in signups)
    buttons = [(b["href"], b["text"].strip()) for b in Tags(html).buttons()]
    assert buttons == [
        (play.manage, "Change or deregister"),
        (waiting.manage, "Change or leave the waiting list"),
        (pending.confirm, "Confirm sign-up"),
    ]
    assert pending.manage not in html
    assert all(a["href"].startswith("https://club.example/") for a in Tags(html).all("a"))
    assert Signup.objects.filter(token__in=["tok-place", "tok-waiting", "tok-pending"]).count() == 3


def test_the_preheader_and_the_why_line():
    html = build().html
    assert preheader_of(html) == "Your sign-ups at Family Club"
    assert ("You are receiving this because someone asked for the sign-ups of this address on Family Club's "
            "site.") in html
    assert "this address was used to sign up for" not in html


def test_a_title_with_a_tag_is_escaped_in_the_html_only():
    signups = three_signups()
    Session.objects.filter(pk=signups[0].session_id).update(title=HOSTILE)
    signups[0].session.refresh_from_db()
    message = build(signups)
    assert "<script>" not in message.html
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;Co&quot;" in message.html
    assert HOSTILE in message.body


def test_a_club_name_with_a_tag_is_escaped_in_the_html_only():
    set_appearance(club_name=HOSTILE)
    message = build()
    assert "<script>" not in message.html
    assert message.subject == f"Your sign-ups at {HOSTILE}"
    assert message.body.endswith(HOSTILE + "\n")


def test_light_only_presentational_and_one_document():
    html = build().html
    assert html.startswith("<!DOCTYPE html>")
    assert '<meta name="color-scheme" content="light">' in html
    assert "<title>Your sign-ups at Family Club</title>" in html
    tables = Tags(html).all("table")
    assert tables and all(t.get("role") == "presentation" for t in tables)
    for banned in ("<style", "<link", "<script", "http://"):
        assert banned not in html, banned


def make_many(n):
    starts = timezone.now() + dt.timedelta(days=1)
    for i in range(n):
        session = Session.objects.create(title=f"Session {i + 1:02}", place="Hall", starts_at=starts + dt.timedelta(days=i),
                                         ends_at=starts + dt.timedelta(days=i, hours=2))
        Signup.objects.create(session=session, name="Anna", email=ANNA, status=Signup.Status.CONFIRMED)


@pytest.mark.parametrize("count, more_line", [
    (30, None),
    (31, "1 more sign-up is not listed here."),
    (33, "3 more sign-ups are not listed here."),
])
def test_thirty_entries_at_most_and_a_line_for_the_rest(count, more_line):
    make_many(count)
    signups, more = coming_signups(ANNA, timezone.now())
    message = build(signups, more)
    assert len(Tags(message.html).buttons()) == 30
    assert message.body.count("Change or deregister: ") == 30
    assert "Session 30" in message.body and "Session 31" not in message.body
    if more_line:
        assert more_line in message.html and more_line in message.body
        assert message.body.index(more_line) > message.body.index("Session 30")
    else:
        assert "not listed here" not in message.html + message.body


def test_thirty_entries_stay_under_gmails_clipping():
    """Ruling 1240f: Gmail cuts an HTML part from 102 KB; 30 entries stay well below."""
    make_many(31)
    signups, more = coming_signups(ANNA, timezone.now())
    assert len(build(signups, more).html.encode()) < 90_000


def test_the_waiting_number_is_the_only_query_an_entry_costs():
    """Ruling 1214: one COUNT per waiting entry; the session comes with the sign-up."""
    play, waiting, pending = three_signups()
    build([play])  # the theme is read once and kept
    with CaptureQueriesContext(connection) as without_waiting:
        build([play, pending])
    with CaptureQueriesContext(connection) as with_waiting:
        build([play, waiting, pending])
    assert len(with_waiting) == len(without_waiting) + 1
    assert "COUNT" in with_waiting[-1]["sql"].upper()
