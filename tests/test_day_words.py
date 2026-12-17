"""Today / Tomorrow / Happening now (Rulings 103-105, 112)."""
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import User
from django.template import Context, Template
from django.urls import reverse
from django.utils import timezone, translation

from signups import messages
from signups.daywords import day_word
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
ZH = ZoneInfo("Europe/Zurich")
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ICONS = Path(__file__).resolve().parent.parent / "signups/templates/signups/icons"


def local(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=ZH)


def sess(starts, hours=2, **kw):
    return make_session(starts_at=starts, ends_at=starts + timedelta(hours=hours), **kw)


# ---- the pure function ----

def test_same_local_day_is_today():
    assert day_word(sess(local(2026, 12, 16, 18, 0)), local(2026, 12, 16, 8, 0)) == "today"


def test_local_midnight_decides_not_utc():
    # 23:30 local today; the session is at 00:30 local tomorrow. The UTC dates are equal (22:30 / 23:30 on the 16th).
    now = local(2026, 12, 16, 23, 30)
    s = sess(local(2026, 12, 17, 0, 30))
    assert s.starts_at.astimezone(ZoneInfo("UTC")).date() == now.astimezone(ZoneInfo("UTC")).date()
    assert day_word(s, now) == "tomorrow"


def test_just_after_local_midnight_is_today():
    assert day_word(sess(local(2026, 12, 17, 10, 0)), local(2026, 12, 17, 0, 1)) == "today"


def test_started_and_not_ended_is_now():
    s = sess(local(2026, 12, 16, 10, 0))
    assert day_word(s, local(2026, 12, 16, 10, 0)) == "now"
    assert day_word(s, local(2026, 12, 16, 11, 59)) == "now"


def test_now_equal_to_ends_at_is_nothing():
    s = sess(local(2026, 12, 16, 10, 0))
    assert day_word(s, s.ends_at) == ""


def test_ended_is_nothing():
    s = sess(local(2026, 12, 16, 10, 0))
    assert day_word(s, local(2026, 12, 16, 15, 0)) == ""


def test_cancelled_is_nothing():
    now = local(2026, 12, 16, 8, 0)
    for starts in (local(2026, 12, 16, 10, 0), local(2026, 12, 17, 10, 0), local(2026, 12, 16, 7, 0)):
        assert day_word(sess(starts, cancelled_at=now), now) == ""


def test_two_days_ahead_is_nothing():
    assert day_word(sess(local(2026, 12, 18, 10, 0)), local(2026, 12, 16, 8, 0)) == ""


def test_dst_change_day_is_today():
    # 2027-03-28: Zurich clocks go forward at 02:00; 10:00 seen at 00:30 is still today.
    assert day_word(sess(local(2027, 3, 28, 10, 0)), local(2027, 3, 28, 0, 30)) == "today"
    assert day_word(sess(local(2027, 3, 28, 10, 0)), local(2027, 3, 27, 23, 30)) == "tomorrow"


# ---- the tag ----

def render_tag(session, language="en"):
    with translation.override(language):
        return Template("{% load daywords %}{% day_word s as word %}[{{ word }}]").render(Context({"s": session}))


def freeze(monkeypatch, now):
    monkeypatch.setattr(timezone, "now", lambda: now)


def test_tag_translated_labels(monkeypatch):
    now = local(2026, 12, 16, 9, 0)
    freeze(monkeypatch, now)
    assert render_tag(sess(local(2026, 12, 16, 18, 0))) == "[Today]"
    assert render_tag(sess(local(2026, 12, 17, 18, 0))) == "[Tomorrow]"
    assert render_tag(sess(local(2026, 12, 16, 8, 0), hours=3)) == "[Happening now]"
    assert render_tag(sess(local(2026, 12, 19, 18, 0))) == "[]"


# ---- home cards ----

def home(client):
    response = client.get("/", **EN)
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.parametrize("starts, hours, word", [
    (local(2026, 12, 16, 18, 0), 2, "Today"),
    (local(2026, 12, 17, 18, 0), 2, "Tomorrow"),
    (local(2026, 12, 16, 8, 0), 3, "Happening now"),
])
def test_home_card_shows_the_word_as_first_chip(client, monkeypatch, starts, hours, word):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(starts, hours=hours, max_people=10)
    html = home(client)
    chips = re.findall(r'<span class="(chip [^"]*)">', html)
    assert chips[0] == "chip chip-soon"
    assert re.search(rf'<span class="chips">\s*<span class="chip chip-soon"><svg.*?</svg>{word}</span>', html, re.S)
    if word != "Happening now":  # a running session shows no places
        assert "chip chip-free" in chips and chips.index("chip chip-free") > 0


def test_word_comes_before_the_example_chip(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(local(2026, 12, 16, 18, 0), max_people=10, is_example=True)
    chips = re.findall(r'<span class="(chip [^"]*)">', home(client))
    assert chips == ["chip chip-soon", "chip chip-neutral", "chip chip-free"]


@pytest.mark.parametrize("starts, icon", [
    (local(2026, 12, 16, 8, 0), "clock"),  # happening now
    (local(2026, 12, 16, 18, 0), "calendar"),
    (local(2026, 12, 17, 18, 0), "calendar"),
])
def test_running_chip_shows_a_clock(client, monkeypatch, starts, icon):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(starts, hours=3)
    chip = re.search(r'<span class="chip chip-soon">(<svg.*?</svg>)', home(client), re.S).group(1)
    expected = (ICONS / f"{icon}.svg").read_text(encoding="utf-8").strip()
    assert chip == expected


def test_session_from_yesterday_evening_still_running(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 0, 30))
    s = sess(local(2026, 12, 15, 22, 0), hours=3)
    assert ">Happening now</span>" in home(client)
    page = get(client, "session_detail", s.public_id)
    # Ruling 2926 (round 74): the end on the next day names its weekday.
    assert "<strong>Happening now</strong> ·&nbsp;22:00\u2060–\u2060Wed\u00a001:00" in page


def test_word_alone_opens_the_chips_row(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(local(2026, 12, 16, 18, 0))  # no maximum, not an example
    html = home(client)
    assert html.count('class="chips"') == 1
    assert html.count('class="chip ') == 1


def test_no_chip_two_days_ahead(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(local(2026, 12, 18, 18, 0), max_people=10)
    assert "chip-soon" not in home(client)


# ---- facts block ----

def get(client, name, arg):
    response = client.get(reverse(name, args=[arg]), **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_facts_time_row_has_the_word_on_session_manage_and_confirm(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    s = sess(local(2026, 12, 16, 18, 0), max_people=20)
    signup = make_signup(s)
    pending = make_signup(s, status=Signup.Status.PENDING)
    for html in (
        get(client, "session_detail", s.public_id),
        get(client, "manage", signup.token),
        get(client, "confirm", pending.token),
    ):
        assert "<span><strong>Today</strong> ·&nbsp;18:00\u2060–\u206020:00</span>" in html


def test_facts_time_row_tomorrow_and_now(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    t = sess(local(2026, 12, 17, 18, 0))
    n = sess(local(2026, 12, 16, 8, 0), hours=3)
    assert "<span><strong>Tomorrow</strong> ·&nbsp;18:00\u2060–\u206020:00</span>" in get(client, "session_detail", t.public_id)
    assert "<span><strong>Happening now</strong> ·&nbsp;08:00\u2060–\u206011:00</span>" in get(client, "session_detail", n.public_id)


def test_facts_time_row_plain_when_no_word(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    s = sess(local(2026, 12, 20, 18, 0))
    html = get(client, "session_detail", s.public_id)
    assert "<span>18:00\u2060–\u206020:00</span>" in html and "<strong>Today" not in html


def test_cancelled_session_today_shows_no_word(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    s = sess(local(2026, 12, 16, 18, 0), cancelled_at=local(2026, 12, 15, 9, 0))
    signup = make_signup(s)
    for html in (get(client, "session_detail", s.public_id), get(client, "manage", signup.token)):
        assert "<span>18:00\u2060–\u206020:00</span>" in html
        assert "Today" not in html


# ---- organiser start page ----

def test_organiser_start_page_word_replaces_weekday(admin_client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(local(2026, 12, 16, 18, 0), title="Evening play")
    sess(local(2026, 12, 20, 18, 0), title="Sunday play")
    html = admin_client.get("/admin/", **EN).content.decode()
    whens = re.findall(r'<span class="cu-when">(.*?)</span>', html)
    assert whens[0].startswith("Today, ") and "18:00" in whens[0] and "Wed" not in whens[0]
    assert whens[1].startswith("Sun, ")


# ---- emails ----

def test_no_day_word_in_emails_for_a_session_today(monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    s = sess(local(2026, 12, 16, 18, 0), max_people=20)
    signup = make_signup(s)
    for kind in (messages.REMINDER, messages.MANAGE_LINK, messages.SESSION_CHANGED):
        message = messages.build_message(kind, signup)
        for text in (message.body, message.html):
            assert "18:00" in text, kind  # the facts rendered
            for word in ("Today", "Tomorrow", "Happening now", "Heute", "Morgen", "Läuft gerade"):
                assert word not in text, (kind, word)


# ---- css ----

def test_chip_soon_rule():
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text(encoding="utf-8")
    # The club-colour edge keeps a light club colour's chip visible on the white card.
    assert (
        ".chip-soon { color: var(--on-accent); background: var(--accent); "
        "box-shadow: inset 0 0 0 1.5px var(--accent-edge); }"
    ) in css


# ---- a session past midnight (Rulings 2910, 2927) ----

from datetime import UTC  # noqa: E402

from signups.templatetags.daywords import time_range, time_range_plain  # noqa: E402

J = "\u2060–\u2060"  # the joined dash of the families' pages
NB = "\u00a0"


def ranges(start, end, language="en"):
    with translation.override(language):
        rendered = Template(
            "{% load daywords %}{{ start|time_range:end }}|{{ start|time_range_plain:end }}"
        ).render(Context({"start": start, "end": end}))
    return tuple(rendered.split("|"))


def test_the_same_day_is_as_before():
    start = local(2027, 3, 6, 14, 0)
    assert ranges(start, local(2027, 3, 6, 16, 30)) == (f"14:00{J}16:30", "14:00–16:30")


def test_the_next_day_names_its_weekday():
    start = local(2027, 3, 6, 23, 0)  # a Saturday
    assert ranges(start, local(2027, 3, 7, 1, 0)) == (f"23:00{J}Sun{NB}01:00", "23:00–Sun 01:00")
    assert ranges(start, local(2027, 3, 7, 1, 0), "de")[1] == "23:00–So 01:00"


def test_two_days_or_more_later_names_the_date():
    start = local(2027, 8, 6, 10, 0)  # a Friday: a camp to the Sunday, or to the next Saturday
    # On a page the end with its date may go to the next line after the dash, and only there:
    # at 320 pixels the facts column broke it inside "16:00" (Ruling 2950h).
    assert ranges(start, local(2027, 8, 8, 16, 0)) == (f"10:00\u2060–Sun{NB}8{NB}Aug{NB}16:00", "10:00–Sun 8 Aug 16:00")
    assert ranges(start, local(2027, 8, 14, 16, 0))[1] == "10:00–Sat 14 Aug 16:00"
    assert ranges(start, local(2027, 8, 8, 16, 0), "de")[1] == "10:00–So 8.8. 16:00"


def test_an_end_at_midnight_the_next_day_is_24_00_on_one_line():
    # The end of the day before, not «22:00–Sun 00:00», which reads as a night into Sunday (Ruling 2952c).
    start = local(2027, 3, 6, 22, 0)  # a Saturday
    assert ranges(start, local(2027, 3, 7, 0, 0)) == (f"22:00{J}24:00", "22:00–24:00")
    assert ranges(start, local(2027, 3, 7, 0, 0), "de") == (f"22:00{J}24:00", "22:00–24:00")


def test_an_end_at_midnight_two_days_later_names_the_day_before():
    start = local(2026, 8, 7, 10, 0)  # a Friday, to the Sunday's first minute
    assert ranges(start, local(2026, 8, 9, 0, 0)) == (f"10:00{J}Sat{NB}24:00", "10:00–Sat 24:00")
    assert ranges(start, local(2026, 8, 9, 0, 0), "de") == (f"10:00{J}Sa{NB}24:00", "10:00–Sa 24:00")


def test_an_end_at_midnight_three_days_or_more_later_names_the_date_before():
    start = local(2026, 8, 6, 10, 0)  # a Thursday, to the Sunday's first minute
    assert ranges(start, local(2026, 8, 9, 0, 0)) == (
        f"10:00\u2060–Sat{NB}8{NB}Aug{NB}24:00", "10:00–Sat 8 Aug 24:00")
    assert ranges(start, local(2026, 8, 9, 0, 0), "de") == (
        f"10:00\u2060–Sa{NB}8.8.{NB}24:00", "10:00–Sa 8.8. 24:00")


def test_only_an_end_at_midnight_on_a_later_day_is_24_00():
    midnight = local(2027, 3, 7, 0, 0)
    assert ranges(midnight, midnight) == (f"00:00{J}00:00", "00:00–00:00")  # the same instant: as before
    assert ranges(local(2027, 3, 6, 23, 0), local(2027, 3, 7, 0, 1))[1] == "23:00–Sun 00:01"
    # Midnight in UTC is 01:00 in Zurich: only the local time decides.
    assert ranges(local(2027, 3, 6, 22, 0), datetime(2027, 3, 7, 0, 0, tzinfo=UTC))[1] == "22:00–Sun 01:00"


def test_local_time_across_a_change_of_the_clocks():
    # 23:00 on the Saturday before summer time; three hours later the clocks read 03:00.
    start = datetime(2027, 3, 27, 22, 0, tzinfo=UTC)
    assert ranges(start, start + timedelta(hours=3))[1] == "23:00–Sun 03:00"
    # And back to winter time: four hours after 23:00 the clocks read 02:00.
    autumn = datetime(2027, 10, 30, 21, 0, tzinfo=UTC)
    assert ranges(autumn, autumn + timedelta(hours=4))[1] == "23:00–Sun 02:00"


def test_both_filters_take_local_time_and_write_no_html():
    from signups.templatetags import daywords

    assert daywords.register.filters["time_range_plain"].expects_localtime is True
    start = local(2027, 3, 6, 23, 0)
    with translation.override("en"):
        for shown in (time_range(start, local(2027, 3, 7, 1, 0)), time_range_plain(start, local(2027, 3, 9, 1, 0))):
            assert not set(shown) & set("<>&\"'"), shown
        assert "\u2060" not in time_range_plain(start, local(2027, 3, 7, 1, 0))
        assert NB not in time_range_plain(start, local(2027, 3, 9, 1, 0))
        assert time_range("", start) == time_range_plain(start, None) == ""


def test_the_words_are_translatable():
    source = (Path(__file__).resolve().parent.parent / "signups/templatetags/daywords.py").read_text()
    assert 'pgettext("time range, ends the next day", "%(start)s–%(weekday)s %(end)s")' in source
    assert 'pgettext("time range, ends another day", "%(start)s–%(date)s %(end)s")' in source
