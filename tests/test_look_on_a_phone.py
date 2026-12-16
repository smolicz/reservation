"""Round 54: the look on a phone (Rulings 1001-1013; the builder check, 1021-1030, binds)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core import signing
from django.utils import timezone, translation

from tests.test_look_code import DEFAULT_CODE, OTHER, OTHER_CODE
from theming.look_code import read_look_code
from theming.look_preview import (
    COOKIE, LOOK_PREVIEW_HOURS, SALT, NotAPreview, Preview, PreviewEnded, ends_at, make_token,
    read_token, seconds_left, when_words,
)

ZURICH = ZoneInfo("Europe/Zurich")
MADE = datetime(2026, 12, 16, 14, 30, 12, 345678, tzinfo=ZURICH)


def at(monkeypatch, moment):
    monkeypatch.setattr(timezone, "now", lambda: moment)


# --- the token (Rulings 1002, 1024; plan task 1) ------------------------------------------------

def test_the_names():
    assert (LOOK_PREVIEW_HOURS, COOKIE, SALT) == (48, "look_preview", "theming.look-preview")


def test_the_round_trip(monkeypatch):
    at(monkeypatch, MADE)
    token, until = make_token(OTHER_CODE)
    assert until == int(MADE.timestamp()) + 48 * 60 * 60  # whole seconds since 1970
    preview = read_token(token)
    assert preview == Preview(OTHER_CODE, read_look_code(OTHER_CODE), until)
    assert preview.look == OTHER


def test_the_token_holds_the_code_and_its_end_signed_with_the_salt(monkeypatch):
    at(monkeypatch, MADE)
    token, until = make_token(DEFAULT_CODE)
    assert signing.loads(token, salt=SALT) == {"c": DEFAULT_CODE, "u": until}
    assert "/" not in token  # one part of the address


def test_now_may_be_given():
    token, until = make_token(DEFAULT_CODE, now=MADE)
    assert until == int(MADE.timestamp()) + 48 * 60 * 60
    assert read_token(token, now=MADE + timedelta(hours=47)).until == until
    with pytest.raises(PreviewEnded):
        read_token(token, now=MADE + timedelta(hours=49))


def changed(token: str, index: int) -> str:
    char = token[index]
    return token[:index] + ("A" if char != "A" else "B") + token[index + 1:]


@pytest.mark.parametrize("index", [0, 20, -30, -1])
def test_a_changed_character_is_not_a_preview(monkeypatch, index):
    at(monkeypatch, MADE)
    token, _until = make_token(OTHER_CODE)
    with pytest.raises(NotAPreview):
        read_token(changed(token, index))


def test_another_salt_is_not_a_preview(monkeypatch):
    at(monkeypatch, MADE)
    _token, until = make_token(OTHER_CODE)
    token = signing.dumps({"c": OTHER_CODE, "u": until}, salt="signups.something-else")
    with pytest.raises(NotAPreview):
        read_token(token)


@pytest.mark.parametrize("payload", [
    OTHER_CODE, ["look1", 1], None, 7, {}, {"c": OTHER_CODE}, {"u": 1897600000},
    {"c": OTHER_CODE, "u": "1897600000"}, {"c": OTHER_CODE, "u": 1897600000.5},
    {"c": OTHER_CODE, "u": True}, {"c": 1, "u": 1897600000},
    {"c": OTHER_CODE, "u": 1897600000, "x": 1},
])
def test_a_payload_of_the_wrong_shape_is_not_a_preview(monkeypatch, payload):
    at(monkeypatch, MADE)
    with pytest.raises(NotAPreview):
        read_token(signing.dumps(payload, salt=SALT))


@pytest.mark.parametrize("code", [
    "look2/" + OTHER_CODE[6:], OTHER_CODE.replace("confetti", "stripes"), "", "look1/",
    OTHER_CODE.replace("e4572e", "e45"),
])
def test_a_code_this_version_does_not_read_is_not_a_preview(monkeypatch, code):
    at(monkeypatch, MADE)
    until = int(MADE.timestamp()) + 3600
    with pytest.raises(NotAPreview):
        read_token(signing.dumps({"c": code, "u": until}, salt=SALT))


def test_an_ended_link_has_ended_whatever_its_code(monkeypatch):
    """Ruling 1040b: the end is checked before the code, so an old link says it has ended."""
    at(monkeypatch, MADE)
    token = signing.dumps({"c": "look2/" + OTHER_CODE[6:], "u": int(MADE.timestamp()) - 1}, salt=SALT)
    with pytest.raises(PreviewEnded):
        read_token(token)


def test_rubbish_is_not_a_preview():
    for token in ("", "end", "abc:def", "a:b:c", "é:é:é"):
        with pytest.raises(NotAPreview):
            read_token(token)


def test_it_lasts_48_hours_by_the_clock_of_django(monkeypatch):
    at(monkeypatch, MADE)
    token, until = make_token(OTHER_CODE)
    at(monkeypatch, MADE + timedelta(hours=47, minutes=59))
    assert read_token(token).until == until
    assert 59 < seconds_left(until) <= 60  # the end is in whole seconds
    at(monkeypatch, MADE + timedelta(hours=48, seconds=1))
    with pytest.raises(PreviewEnded):
        read_token(token)
    assert seconds_left(until) <= 0


def test_the_end_is_an_aware_moment(monkeypatch):
    at(monkeypatch, MADE)
    _token, until = make_token(OTHER_CODE)
    end = ends_at(until)
    assert end.tzinfo is not None
    assert end == MADE.replace(microsecond=0) + timedelta(hours=48)


def test_the_words_of_the_end_in_german_and_english():
    """Ruling 1028: the day, DATE_FORMAT and H:i, joined by ", ", in the club's time zone."""
    until = int(datetime(2026, 12, 18, 14, 30, tzinfo=ZURICH).timestamp())
    with translation.override("de"):
        assert when_words(until) == "Fr, 18. Dezember 2026, 14:30"
    with translation.override("en"):
        assert when_words(until) == "Fri, Dec. 18, 2026, 14:30"
    preview = Preview(OTHER_CODE, read_look_code(OTHER_CODE), until)
    with translation.override("en"):
        assert preview.when == "Fri, Dec. 18, 2026, 14:30"


def test_the_words_are_in_the_clubs_time_zone_in_summer_too():
    until = int(datetime(2027, 7, 1, 9, 5, tzinfo=ZURICH).timestamp())
    with translation.override("de"):
        assert when_words(until) == "Do, 1. Juli 2027, 09:05"
