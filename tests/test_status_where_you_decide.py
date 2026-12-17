"""Round 90, the status where you decide: round 80's status language on the session page and the
organisers' pages (Rulings 4501-4542, 4560a-)."""
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "signups/templates/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def source(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def page(client, session) -> str:
    return client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()


def a_session(max_people=10, taken=0, **values):
    session = make_session(max_people=max_people, **values)
    if taken:
        make_signup(session, adults=taken, children=0)
    return session


# --- one partial for the chip (Rulings 4501, 4521) -----------------------------------------------

CHAIN = re.compile(r"\{% if places_left == 0 %\}.*?\{% endif %\}", re.S)


def test_the_room_chip_is_one_partial_without_a_trailing_newline():
    partial = source("_room_chip.html")
    assert partial.startswith("{% load i18n %}{% if places_left == 0 %}\n        <span class=\"chip chip-wait\">")
    assert partial.endswith("\n        {% endif %}") and not partial.endswith("\n")
    assert CHAIN.fullmatch(partial[len("{% load i18n %}"):])


def test_the_home_pages_chips_include_it_with_their_indentation():
    chips = source("_session_chips.html")
    assert "places_left == 0" not in chips and "place left" not in chips
    assert '{% endif %}\n        {% include "signups/_room_chip.html" %}\n        </span>\n        {% endif %}' in chips


# --- the chip on the session page (Rulings 4501, 4521, 4530, 4531) -------------------------------

ROOM_CHIP = re.compile(r'<p class="room-chip">\n        <span class="(chip [^"]+)">(<svg .*?</svg>)([^<]*)</span>\n        </p>')


def before_signup(html: str) -> str:
    """From the facts to the sign-up card or, without one, to «More sessions» (whose rows have chips)."""
    start = html.index('<div class="before-signup">')
    ends = [html.find(mark, start) for mark in ('<section class="card" id="signup"', '<section class="more-sessions"')]
    return html[start:min([end for end in ends if end != -1] or [len(html)])]


def card(html: str) -> str:
    start = html.index('<section class="card" id="signup"')
    return html[start:html.index("</section>", start)]


@pytest.mark.parametrize("taken, chip, words", [
    (0, "chip chip-free", "10 places left"), (6, "chip chip-free", "4 places left"),
    (7, "chip chip-few", "3 places left"), (9, "chip chip-few", "1 place left"),
])
def test_an_open_session_shows_the_chip_under_the_facts_and_in_the_card(client, taken, chip, words):
    html = page(client, a_session(10, taken))
    found = ROOM_CHIP.findall(html)
    assert [(cls, text) for cls, _icon, text in found] == [(chip, words), (chip, words)]
    # Under the facts, outside them, right before the calendar link (Ruling 4521).
    facts_end = html.index("</dl>\n</div>\n\n", html.index('<div class="facts">')) + len("</dl>\n</div>\n\n")
    assert ROOM_CHIP.match(html, facts_end)
    assert html.index('<p class="add-to-calendar">') == ROOM_CHIP.match(html, facts_end).end() + 1
    # In the card, right under «Sign up», in place of the grey hint.
    assert re.search(r'<h2 id="signup-heading">Sign up</h2>\s*<p class="room-chip">', card(html))
    assert '<p class="hint">' + words not in html


def test_a_full_session_shows_the_violet_chip_under_the_facts_and_none_in_the_card(client):
    html = page(client, a_session(4, 4))
    found = ROOM_CHIP.findall(html)
    assert [(cls, text) for cls, _icon, text in found] == [("chip chip-wait", "Full, waiting list open")]
    assert ROOM_CHIP.search(before_signup(html))
    assert "room-chip" not in card(html) and "Full, waiting list open" not in card(html)
    assert "This session is full." in card(html)  # round 89's paragraph says it in words


@pytest.mark.parametrize("values", [
    {"max_people": None},
    {"starts_at": timezone.now() - timedelta(minutes=30)},  # closed: under way
    {"starts_at": timezone.now() - timedelta(hours=3)},  # over
    {"cancelled_at": timezone.now()},
], ids=["no maximum", "closed", "over", "called off"])
def test_no_chip_without_a_maximum_or_when_sign_up_is_over(client, values):
    session = make_session(**{"max_people": 10, **values})
    html = page(client, session)
    assert "room-chip" not in html and 'class="chip ' not in before_signup(html)


def test_no_day_word_and_no_example_on_the_session_pages_chip(client):
    tonight = timezone.localtime() + timedelta(hours=2)
    html = page(client, a_session(10, 9, starts_at=tonight, is_example=True))
    chips = re.findall(r'<p class="room-chip">(.*?)</p>', html, re.S)
    assert len(chips) == 2 and all("chip-soon" not in chip and "chip-neutral" not in chip for chip in chips)


def test_the_editors_preview_shows_both_chips(admin_client):
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "session"}, **EN).content.decode()
    found = ROOM_CHIP.findall(html)
    assert [(cls, text) for cls, _icon, text in found] == [("chip chip-free", "7 places left")] * 2


def test_the_chips_spacing_is_in_status_css():
    from tests.test_status_chips import declarations

    assert declarations(".room-chip") == {"margin": "-.75rem 0 1.75rem"}
    assert declarations("#signup .room-chip") == {"margin": ".75rem 0 1rem"}


# --- the bar in the status colour (Rulings 4502, 4522, 4541) -------------------------------------

def bar(html: str) -> str:
    [found] = re.findall(r'<div class="(bar[^"]*)" aria-hidden="true" style="--fill:\d+%"></div>', html)
    return found


@pytest.mark.parametrize("max_people, taken, cls", [
    (10, 0, "bar"), (10, 6, "bar"), (10, 7, "bar is-few"), (10, 9, "bar is-few"), (4, 4, "bar is-full"),
])
def test_the_bar_takes_the_class_of_its_state(client, max_people, taken, cls):
    assert bar(page(client, a_session(max_people, taken))) == cls


def test_a_session_under_way_keeps_the_plain_bar(client):
    session = a_session(10, 9, starts_at=timezone.now() - timedelta(minutes=30))
    assert bar(page(client, session)) == "bar"


def test_the_preview_has_the_plain_bar(admin_client):
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "session"}, **EN).content.decode()
    assert bar(html) == "bar"


def test_the_fills_are_the_status_colours_never_the_club_colour():
    from tests.test_status_chips import SITE_CSS, declarations

    assert declarations(".bar::before") == {"background": "var(--muted)"}
    assert declarations(".bar.is-few::before") == {"background": "var(--few-edge)"}
    assert declarations(".bar.is-full::before") == {"background": "var(--wait-edge)"}
    # site.css keeps its rule (SHA pin); status.css comes after it and wins on the same weight.
    assert ".bar::before { content: \"\"; display: block; width: var(--fill); height: 100%; " \
           "background: var(--accent-edge); border-radius: inherit; }" in SITE_CSS.read_text(encoding="utf-8")


ACCENTS_90 = ("#1f6f5c", "#f2c400", "#1f3a5f", "#1d5fa8", "#a23b72", "#f2b705", "#e4572e", "#3d4a5c",
              "#1f4e8c", "#2e7d32", "#0e6f7c", "#d52b1e", "#6b6b6b", "#ffffff", "#000000", "#7b46b8")
SECONDS_90 = (None, "#f4a300", "#d52b1e", "#e4572e", "#ffffff", "#000000")


def drawn_backgrounds():
    """(dark, palette, colours drawn behind the bar) for 16 club colours, plain or tinted, plain,
    glow or paper, six second colours: the page, the card, a glow's box corners, paper's
    strongest speck."""
    from theming.palette import BLACK, PAPER_ALPHA, WHITE, _box, build_palettes, mix

    for accent in ACCENTS_90:
        for tinted in (False, True):
            for background in ("plain", "glow", "paper"):
                for second in SECONDS_90:
                    pair = build_palettes(accent, tinted, False, second, glow=background == "glow",
                                          paper=background == "paper")
                    for dark, palette, towards, alpha in zip((False, True), pair, (BLACK, WHITE), PAPER_ALPHA):
                        drawn = [palette.bg, palette.card]
                        if palette.glow_a:
                            drawn += [*_box(palette.glow_a, palette.bg), *_box(palette.glow_b, palette.bg)]
                        if background == "paper":
                            drawn.append(mix(towards, palette.bg, alpha))
                        yield dark, palette, drawn


def test_every_fill_reads_at_3_to_1_on_every_background_light_and_dark():
    """Computed from the palette code, not from fixed numbers (4522): the muted fill is the
    palette's own, the amber and violet fills status.css's tokens; dark is always dark too."""
    from tests.test_status_chips import CHOSEN_DARK, LIGHT, status_css, tokens
    from theming.palette import UI_MIN, contrast

    edges = {dark: tokens(status_css(), CHOSEN_DARK if dark else LIGHT) for dark in (False, True)}
    lowest = {}
    for dark, palette, drawn in drawn_backgrounds():
        for name, fill in (("muted", palette.muted), ("few", edges[dark]["--few-edge"]),
                           ("wait", edges[dark]["--wait-edge"])):
            worst = min(contrast(fill, colour) for colour in drawn)
            lowest[name, dark] = min(lowest.get((name, dark), 99), worst)
    assert len(lowest) == 6 and min(lowest.values()) >= UI_MIN, lowest


# --- a called-off or past session's tile turns grey (Rulings 4503, 4523) -------------------------

TILE = re.compile(r'<time datetime="[^"]+" class="(date-tile[^"]*)"')


def tiles(html: str) -> list:
    """The date tiles before «More sessions», whose rows keep theirs."""
    return TILE.findall(html.split('<section class="more-sessions"')[0])


def started(minutes):
    return {"starts_at": timezone.now() - timedelta(minutes=minutes)}


@pytest.mark.parametrize("values, off", [
    ({}, False),
    (started(30), False),  # under way: closed, not over
    (started(180), True),  # it has taken place
    ({"cancelled_at": timezone.now()}, True),
    ({**started(180), "cancelled_at": timezone.now() - timedelta(days=1)}, True),
], ids=["coming", "under way", "over", "called off", "called off and past"])
def test_is_off_says_called_off_or_over(values, off):
    session = make_session(**values)
    assert session.is_off is off


@pytest.mark.parametrize("values, cls", [
    ({}, "date-tile"), (started(30), "date-tile"), (started(180), "date-tile is-off"),
    ({"cancelled_at": timezone.now()}, "date-tile is-off"),
], ids=["open", "closed", "over", "called off"])
def test_the_session_pages_tile(client, values, cls):
    assert tiles(page(client, make_session(max_people=10, **values))) == [cls]


@pytest.mark.parametrize("values, cls", [
    ({}, "date-tile"), (started(180), "date-tile is-off"), ({"cancelled_at": timezone.now()}, "date-tile is-off"),
], ids=["open", "over", "called off"])
def test_the_manage_pages_tile_follows(client, values, cls):
    signup = make_signup(make_session(max_people=10, **values))
    html = client.get(reverse("manage", args=[signup.token]), **EN).content.decode()
    assert tiles(html) == [cls]


def test_the_confirmed_page_of_a_live_session_keeps_its_tile(client):
    signup = make_signup(make_session(max_people=10), status=Signup.Status.PENDING)
    html = client.get(reverse("confirm", args=[signup.token]), **EN).content.decode()
    assert 'data-outcome="confirmed"' in html and tiles(html) == ["date-tile"]


def test_the_home_rows_and_the_poster_never_pass_it():
    assert "off=" not in source("_session_row.html")
    assert "off=" not in (ROOT / "signups/templates/admin/signups/poster.html").read_text(encoding="utf-8")
    assert '{% include "signups/_date_tile.html" with when=session.starts_at vt_name=session.public_id ' \
           'off=session.is_off %}' in source("_session_facts.html")


def test_the_grey_tile_is_an_outline_in_the_pages_grey():
    from tests.test_status_chips import declarations

    assert declarations(".date-tile.is-off") == {
        "color": "var(--muted)", "background": "none", "box-shadow": "inset 0 0 0 1.5px var(--border)"}


def test_the_grey_tiles_words_and_edge_read_in_every_look():
    """Words 4.5:1 and the edge 3:1 on every page and card any look draws, light and dark."""
    from theming.palette import TEXT_MIN, UI_MIN, contrast

    for _dark, palette, drawn in drawn_backgrounds():
        assert min(contrast(palette.muted, colour) for colour in drawn) >= TEXT_MIN
        assert min(contrast(palette.border, colour) for colour in drawn) >= UI_MIN
