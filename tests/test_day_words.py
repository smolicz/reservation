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
        assert "chip chip-ok" in chips and chips.index("chip chip-ok") > 0


def test_word_comes_before_the_example_chip(client, monkeypatch):
    freeze(monkeypatch, local(2026, 12, 16, 9, 0))
    sess(local(2026, 12, 16, 18, 0), max_people=10, is_example=True)
    chips = re.findall(r'<span class="(chip [^"]*)">', home(client))
    assert chips == ["chip chip-soon", "chip chip-neutral", "chip chip-ok"]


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
    assert "<strong>Happening now</strong> ·&nbsp;22:00\u2060–\u206001:00" in page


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
