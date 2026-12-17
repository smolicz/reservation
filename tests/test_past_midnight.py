"""Round 74: a session past midnight names the day it ends, wherever its times are written (Ruling 2927).

The filters themselves are tested in test_day_words.py; here every place that writes a
session's times uses them: emails, the WhatsApp text, the poster, the programme, the
attendance list and the call-off page, the link card (its pixels and its description), the
share picture and the session page's head and share line.
"""
import html as htmllib
import re
from datetime import datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone, translation

from signups import calling_off, link_card, messages, share_picture
from signups.sharing import share_text
from tests.factories import make_session, make_signup
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
STEMS = ["figtree", "nunito", "literata", "atkinson-hyperlegible-next"]


def at(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=timezone.get_current_timezone())


def late(**overrides):
    """Saturday 6 March 2027, 23:00 to Sunday 01:00."""
    return make_session(starts_at=at(2027, 3, 6, 23), ends_at=at(2027, 3, 7, 1), **overrides)


def camp(**overrides):
    """Thursday 30 September 2027, 10:00 to Wednesday 13 October 16:00: the longest line there is."""
    return make_session(starts_at=at(2027, 9, 30, 10), ends_at=at(2027, 10, 13, 16), **overrides)


def camp_to_midnight(**overrides):
    """The camp to the first minute of Thursday 14 October: «10:00–Wed 13 Oct 24:00», wider than
    16:00 in most fonts (Ruling 2952c)."""
    return make_session(starts_at=at(2027, 9, 30, 10), ends_at=at(2027, 10, 14, 0), **overrides)


@pytest.fixture
def english(settings):
    settings.LANGUAGE_CODE = "en"


# ---- emails ----

def test_an_email_names_the_day_it_ends(english):
    message = messages.build_message(messages.CONFIRM, make_signup(late()))
    assert "Saturday, March 6, 2027, 23:00–Sun 01:00" in message.body
    assert "Saturday, March 6, 2027, 23:00–Sun 01:00</td>" in message.html


def test_an_end_at_midnight_is_24_00_and_the_calendar_keeps_the_real_end(english):
    """Ruling 2952c: the words say «22:00–24:00»; the calendar file says when it really ends."""
    from signups.calendar import session_ics

    session = make_session(starts_at=at(2027, 3, 6, 22), ends_at=at(2027, 3, 7, 0))
    message = messages.build_message(messages.CONFIRM, make_signup(session))
    assert "Saturday, March 6, 2027, 22:00–24:00\n" in message.body
    assert "Saturday, March 6, 2027, 22:00–24:00</td>" in message.html
    assert "DTEND:20270306T230000Z\r\n" in session_ics(session, now=at(2027, 3, 1, 9))  # 00:00 in Zurich


def test_an_email_of_one_day_is_as_before(english):
    session = make_session(starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    message = messages.build_message(messages.CONFIRM, make_signup(session))
    assert "Saturday, March 6, 2027, 14:00–16:30\n" in message.body


# ---- the WhatsApp text ----

def test_the_share_text(english):
    assert share_text(late()).split("\n")[1] == "Saturday, March 6, 2027, 23:00–Sun 01:00"


def test_the_share_text_in_german(settings):
    settings.LANGUAGE_CODE = "de"
    assert share_text(late()).split("\n")[1] == "Samstag, 6. März 2027, 23:00–So 01:00"


# ---- the organisers' sheets: poster, programme, attendance list, calling off ----

def test_the_poster(admin_client, english):
    session = late()
    page = admin_client.get(reverse("admin:signups_session_poster", args=[session.pk])).content.decode()
    assert '<span class="time">23:00–Sun 01:00</span>' in page


def test_the_attendance_list(admin_client):
    session = late()
    with translation.override("en"):
        page = admin_client.get(reverse("admin:signups_session_attendance", args=[session.pk]), **EN).content.decode()
    assert "<p>Saturday, March 6, 2027, 23:00–Sun 01:00</p>" in page


def test_the_call_off_page_writes_it_as_the_attendance_list():
    with translation.override("en"):
        assert calling_off.when(late()) == "Saturday, March 6, 2027, 23:00–Sun 01:00"
        assert calling_off.when(camp()) == "Thursday, Sept. 30, 2027, 10:00–Wed 13 Oct 16:00"


# ---- the link card and its description ----

@pytest.mark.parametrize("language,hours", [("en", "23:00–Sun 01:00"), ("de", "23:00–So 01:00")])
def test_the_link_card_hours(settings, language, hours):
    settings.LANGUAGE_CODE = language
    texts = link_card.card_texts(late(place="Hall"), "figtree", current_theme())
    assert texts.hours == hours
    assert texts.time == f"{hours} · Hall"


@pytest.mark.parametrize("stem", STEMS)
@pytest.mark.parametrize("cover", [True, False])
@pytest.mark.parametrize("make", [late, camp, camp_to_midnight])
def test_the_link_card_draws_the_whole_range(settings, stem, cover, make):
    """Checked at its narrowest text column: the hours are never cut (Ruling 2927)."""
    settings.LANGUAGE_CODE = "en"
    texts = link_card.card_texts(make(place="Gemeinschaftszentrum Sonnenberg, Saal im ersten Stock"), stem,
                                 current_theme())
    lay = link_card._arrange(texts, stem, cover, link_card.TITLE_SIZES[-1], ["Play"])
    assert lay.time_line.startswith(texts.hours)
    assert "…" not in lay.time_line.removeprefix(texts.hours)[:3]


def head(client, session):
    response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
    assert response.status_code == 200
    return response.content.decode().split("</head>")[0]


def meta(html, key):
    found = re.findall(r'<meta (?:property|name)="%s" content="([^"]*)">' % re.escape(key), html)
    return [htmllib.unescape(value) for value in found]


def test_the_link_cards_description(client, english):
    page = head(client, late(title="Night walk", place="Forest"))
    assert meta(page, "og:image:alt") == ["Night walk – Saturday, March 6, 2027, 23:00–Sun 01:00, Forest"]


def test_the_link_cards_description_without_a_place(client, english):
    page = head(client, late(title="Night walk", place=""))
    assert meta(page, "og:image:alt") == ["Night walk – Saturday, March 6, 2027, 23:00–Sun 01:00"]


# ---- the session page's head description and its share line ----

def test_the_head_description(client, english):
    page = head(client, late(place="Forest"))
    assert meta(page, "description") == ["Saturday, March 6, 2027 · 23:00–Sun 01:00 · Forest"]


def test_the_share_line(client, english, monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: at(2027, 3, 1, 9))
    session = late(place="Forest")
    page = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    assert 'data-text="Saturday, March 6, 2027 · 23:00–Sun 01:00 · Forest"' in page


def test_one_day_is_as_before_in_the_head(client, english):
    session = make_session(place="Forest", starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    assert meta(head(client, session), "description") == ["Saturday, March 6, 2027 · 14:00–16:30 · Forest"]


# ---- the share picture ----

@pytest.mark.parametrize("language,when", [
    ("en", "Saturday, March 6, 2027 · 23:00–Sun 01:00"),
    ("de", "Samstag, 6. März 2027 · 23:00–So 01:00"),
])
def test_the_share_pictures_date_line(settings, language, when):
    settings.LANGUAGE_CODE = language
    assert share_picture.texts_for(late()).when == when


@pytest.mark.parametrize("stem", STEMS)
@pytest.mark.parametrize("language", ["en", "de"])
def test_the_share_picture_draws_the_next_day_whole(settings, stem, language):
    """The longest weekday and month there are, ending the next day: the line fits."""
    settings.LANGUAGE_CODE = language
    day = {"en": 29, "de": 30}[language]  # Wednesday, Donnerstag: the longest weekdays, in September
    session = make_session(starts_at=at(2027, 9, day, 23), ends_at=at(2027, 9, day, 23) + timedelta(hours=2))
    texts = share_picture.texts_for(session, stem)
    assert share_picture.layout(texts, stem).when_line == texts.when


@pytest.mark.parametrize("stem", STEMS)
@pytest.mark.parametrize("language", ["en", "de"])
@pytest.mark.parametrize("make, ends", [
    (camp, {"en": "Wed 13 Oct 16:00", "de": "Mi 13.10. 16:00"}),
    (camp_to_midnight, {"en": "Wed 13 Oct 24:00", "de": "Mi 13.10. 24:00"}),
])
def test_a_long_stay_keeps_its_end_on_the_share_picture(settings, stem, language, make, ends):
    """Ruling 2950k: a line too long for the picture takes the short weekday before it takes
    an ellipsis, so the end of a camp is never cut; also at 24:00 (Ruling 2952c)."""
    settings.LANGUAGE_CODE = language
    texts = share_picture.texts_for(make(), stem)
    line = share_picture.layout(texts, stem).when_line
    assert line.endswith(ends[language]) and "…" not in line
    # English months are short («Sept. 30»): the whole line fits; the German one takes «Do».
    assert line == {"en": texts.when, "de": texts.when_short}[language]
    assert line.startswith({"en": "Thursday, ", "de": "Do, "}[language])
    assert share_picture.text_width(line, stem, share_picture.FACTS_SIZE, share_picture.FACTS_WEIGHT) \
        <= share_picture.CONTENT_WIDTH
