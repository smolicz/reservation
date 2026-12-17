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

# The chip under the facts carries «is-open» in the open state (Ruling 4561c).
ROOM_CHIP = re.compile(r'<p class="room-chip(?: is-open)?">\n        <span class="(chip [^"]+)">(<svg .*?</svg>)([^<]*)</span>'
                       r'\n        </p>')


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
    chips = re.findall(r'<p class="room-chip[^"]*">(.*?)</p>', html, re.S)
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


# --- the clock is for time; pending, waiting list and past get their own icons (4504, 4524) ------

ICONS = TEMPLATES / "icons"
PREFIX = ('<svg class="icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
          'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">')
DRAWINGS = {
    "hourglass": ('<path d="M5 22h14M5 2h14"/><path d="M17 22v-4.17a2 2 0 0 0-.59-1.42L12 12l-4.41 4.41A2 2 0 0 0 '
                  '7 17.83V22M7 2v4.17a2 2 0 0 0 .59 1.42L12 12l4.41-4.41A2 2 0 0 0 17 6.17V2"/>'),
    "list-numbered": '<path d="M10 6h11M10 12h11M10 18h11M4 6h1v4M4 10h2M6 18H4c0-1 2-2 2-3s-1-1.5-2-1"/>',
    "flag": '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><path d="M4 22v-7"/>',
}
ARGS = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7, "z": 0}


def points(d: str):
    """Every end and control point a path names, in absolute units (enough for these drawings)."""
    tokens = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)", d)
    x = y = start_x = start_y = 0.0
    found, index, command = [], 0, None
    while index < len(tokens):
        if tokens[index].isalpha():
            command, index = tokens[index], index + 1
            if command in "zZ":
                x, y = start_x, start_y
                continue
        lower, relative = command.lower(), command.islower()
        values = [float(value) for value in tokens[index:index + ARGS[lower]]]
        index += ARGS[lower]
        if lower in "hv":
            if lower == "h":
                x = values[0] + (x if relative else 0)
            else:
                y = values[0] + (y if relative else 0)
            found.append((x, y))
        else:
            pairs = values[5:] if lower == "a" else values
            base_x, base_y = (x, y) if relative else (0.0, 0.0)
            for px, py in zip(pairs[0::2], pairs[1::2]):
                found.append((base_x + px, base_y + py))
            x, y = found[-1]
        if lower == "m":
            start_x, start_y = x, y
            command = "l" if relative else "L"
    return found


@pytest.mark.parametrize("name", list(DRAWINGS))
def test_the_new_icons_are_drawn_as_the_others(name):
    svg = (ICONS / f"{name}.svg").read_text(encoding="utf-8")
    assert svg == PREFIX + DRAWINGS[name] + "</svg>"  # one line, no newline at the end
    found = [point for d in re.findall(r' d="([^"]+)"', svg) for point in points(d)]
    assert len(found) > 6 and all(2 <= value <= 22 for point in found for value in point), found


def test_the_points_helper_reads_relative_and_absolute_commands():
    assert points("M4 6h1v4M4 10h2") == [(4, 6), (5, 6), (5, 10), (4, 10), (6, 10)]
    assert points("M4 15s1-1 4-1z") == [(4, 15), (5, 14), (8, 14)]
    assert [round(value, 2) for point in points("M17 22v-4.17a2 2 0 0 0-.59-1.42") for value in point] == [
        17, 22, 17, 17.83, 16.41, 16.41]


def includes(template: str, icon: str) -> int:
    return template.count('{% include "signups/icons/' + icon + '.svg" %}')


def all_templates():
    for folder in (ROOT / "signups/templates", ROOT / "theming/templates"):
        for path in sorted(folder.rglob("*.html")):
            yield path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")


def test_the_icon_follows_the_chips_family():
    """Every violet chip and the waiting list's hero carry the numbered list, every amber
    «Waiting for confirmation» the hourglass (Ruling 4504; scoped by 4524: a date chip's state
    has no icon, and a failed check's amber hero keeps its alert)."""
    family = {
        '<span class="chip chip-wait">': "list-numbered",
        '<span class="chip status-waiting">': "list-numbered",
        '<span class="chip status-pending">': "hourglass",
        '<div class="hero hero-wait">': "list-numbered",
    }
    seen = {opening: 0 for opening in family}
    for name, template in all_templates():
        for opening, icon in family.items():
            for found in re.finditer(re.escape(opening), template):
                after = template[found.end():found.end() + 60]
                if name.endswith("csrf_failure.html"):
                    assert after.startswith('{% include "signups/icons/alert.svg" %}'), name
                    continue
                assert after.startswith('{% include "signups/icons/' + icon + '.svg" %}'), (name, opening)
                seen[opening] += 1
    # One violet chip-wait: _room_chip.html's, which the sent page includes too (Ruling 4561a).
    assert seen == {'<span class="chip chip-wait">': 1, '<span class="chip status-waiting">': 2,
                    '<span class="chip status-pending">': 1, '<div class="hero hero-wait">': 1}
    assert '<span class="date-state chip-wait">{% translate' in source("_date_chip.html")


def test_the_joined_notice_and_the_past_session_have_their_icons():
    manage = source("manage.html")
    assert ('<p class="notice" data-waiting-notice>{% include "signups/icons/list-numbered.svg" %}'
            in manage)
    detail = source("session_detail.html")
    assert ('{% elif state == "over" %}<p class="notice">{% include "signups/icons/flag.svg" %}'
            '<span>{% translate "This session has taken place." %}') in detail


CLOCKS = {
    "signups/templates/admin/signups/poster.html": 1,  # the poster's time
    "signups/templates/signups/_session_chips.html": 1,  # the day word of a session under way
    "signups/templates/signups/_session_facts.html": 1,  # «When»
    "signups/templates/signups/_session_row.html": 1,  # a row's time
    "signups/templates/signups/manage.html": 1,  # «The session has started»: closed because it started
    "signups/templates/signups/session_detail.html": 1,  # «Sign-up is closed»: it started
    "theming/templates/theming/look_ended.html": 1,  # the look plan that ended
}


def test_the_clock_is_for_time_only():
    """Every include of the clock, by file: a new one must be added here on purpose."""
    found = {name: includes(template, "clock") for name, template in all_templates() if includes(template, "clock")}
    assert found == CLOCKS


@pytest.mark.parametrize("icon", ["hourglass", "list-numbered", "flag"])
def test_each_new_icon_is_used(icon):
    assert sum(includes(template, icon) for _name, template in all_templates()) >= 1


# --- the organisers' pages speak the same language (Rulings 4505, 4525) ---------------------------

from types import SimpleNamespace  # noqa: E402

from signups.models import Session  # noqa: E402
from signups.organiser import room, with_numbers  # noqa: E402
from tests.test_lists_that_fit import (  # noqa: E402
    DE, GLANCE, block, declarations as css_declarations, link, listing, local, row_of, sess,
)

PENDING, WAITING = Signup.Status.PENDING, Signup.Status.WAITING


def numbered(session):
    return with_numbers(Session.objects.filter(pk=session.pk)).get()


@pytest.mark.parametrize("max_people, taken, state", [
    (10, 10, "full"), (10, 12, "full"), (10, 9, "few"), (10, 7, "few"), (10, 6, ""), (10, 0, ""), (None, 5, ""),
])
def test_room_at_the_edges(max_people, taken, state):
    session = make_session(max_people=max_people)
    if taken:
        make_signup(session, adults=taken, children=0)
    assert room(numbered(session)) == state


@pytest.mark.parametrize("values", [
    {"starts_at": timezone.now() - timedelta(minutes=30)}, {"cancelled_at": timezone.now()},
], ids=["started", "called off"])
def test_room_says_nothing_once_sign_up_is_over(values):
    session = make_session(max_people=2, **values)
    make_signup(session, adults=1, children=1)
    assert room(numbered(session)) == ""


def test_room_reads_now_when_given():
    session = make_session(max_people=2)
    make_signup(session, adults=1, children=1)
    assert room(numbered(session)) == "full"
    assert room(numbered(session), session.starts_at) == ""


def organisers_programme():
    """Fixed sessions: full with two waiting, few, roomy, called off, past, unlimited."""
    starts = local(2030, 3, 14, 15, 0)
    full = sess(starts, title="Turnen", place="Halle", max_people=4)
    make_signup(full, adults=2, children=2)
    make_signup(full, adults=1, children=1, status=WAITING)
    make_signup(full, adults=1, children=0, status=WAITING)
    few = sess(starts + timedelta(days=1), title="Basteln", place="Raum 1", max_people=10, is_example=True)
    make_signup(few, adults=3, children=4)
    roomy = sess(starts + timedelta(days=2), title="Singen", place="Saal", max_people=20, spotlight=True)
    make_signup(roomy, adults=1, children=1)
    called_off = sess(starts + timedelta(days=3), title="Malen", place="Atelier", max_people=4,
                      cancelled_at=timezone.now())
    make_signup(called_off, adults=2, children=2)
    past = sess(timezone.now() - timedelta(days=2), title="Laternen", place="Hof", max_people=4)
    make_signup(past, adults=2, children=2)
    unlimited = sess(starts + timedelta(days=4), title="Waldtag", place="Wald")
    return SimpleNamespace(full=full, few=few, roomy=roomy, called_off=called_off, past=past, unlimited=unlimited)


BADGE = '<span class="gl-badge{}">{}</span>'


def badge(words, kind=""):
    return BADGE.format(f" gl-{kind}" if kind else "", words)


def test_the_sessions_list_names_each_state_with_its_familys_badge(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = organisers_programme()
    html = listing(admin_client)
    cell = {name: row_of(html, getattr(made, name))["session_column"] for name in vars(made)}
    assert cell["full"] == link(made.full, f'Turnen <span class="gl-sub">Halle</span> '
                                           f'{badge("Full, waiting list open", "full")}')
    # Example first, then the state, then the rest (Ruling 4525).
    assert cell["few"] == link(made.few, f'Basteln <span class="gl-sub">Raum 1</span> {badge("Example")} '
                                         f'{badge("3 places left", "few")}')
    assert cell["roomy"] == link(made.roomy, f'Singen <span class="gl-sub">Saal</span> {badge("In the spotlight")}')
    assert cell["called_off"] == link(made.called_off, f'Malen <span class="gl-sub">Atelier</span> '
                                                       f'{badge("Cancelled", "bad")}')
    assert cell["past"] == link(made.past, f'Laternen <span class="gl-sub">Hof</span> {badge("Has taken place")}')
    assert cell["unlimited"] == link(made.unlimited, 'Waldtag <span class="gl-sub">Wald</span>')


def test_one_place_left_is_singular(admin_client):
    session = make_session(max_people=3, title="Klein")
    make_signup(session, adults=1, children=1)
    assert badge("1 place left", "few") in row_of(listing(admin_client), session)["session_column"]


def test_the_places_cells_bar_takes_the_state(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = organisers_programme()
    html = listing(admin_client)
    places = {name: row_of(html, getattr(made, name))["places_column"] for name in vars(made)}
    assert '4 of 4 places taken <span class="cu-bar gl-full" aria-hidden="true"><span style="width:100%">' in places["full"]
    assert '7 of 10 places taken <span class="cu-bar gl-few" aria-hidden="true"><span style="width:70%">' in places["few"]
    assert '2 of 20 places taken <span class="cu-bar" aria-hidden="true"><span style="width:10%">' in places["roomy"]
    assert '4 of 4 places taken <span class="cu-bar" aria-hidden="true">' in places["past"]  # over: no state
    assert places["called_off"] == "–" and "cu-bar" not in places["unlimited"]


def test_the_sessions_list_in_german(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = organisers_programme()
    html = listing(admin_client, headers=DE)
    assert badge("Ausgebucht, Warteliste offen", "full") in row_of(html, made.full)["session_column"]
    assert badge("Noch 3 Plätze frei", "few") in row_of(html, made.few)["session_column"]
    assert badge("Abgesagt", "bad") in row_of(html, made.called_off)["session_column"]
    assert badge("Hat stattgefunden") in row_of(html, made.past)["session_column"]


def coming_up_items(html):
    start = html.index('<section class="module coming-up"')
    section = html[start:html.index("</section>", start)]
    return {re.search(r'class="cu-title"[^>]*>([^<]+)</a>', item).group(1): item
            for item in re.findall(r"<li>(.*?)</li>", section, re.S)}


def test_coming_up_shows_the_room_chips_and_bars(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    organisers_programme()
    items = coming_up_items(listing(admin_client, "/admin/"))
    assert set(items) == {"Turnen", "Basteln", "Singen", "Waldtag"}  # no called-off or past session
    assert re.search(r'id="cu-title-\d+">Turnen</a>\s*<span class="gl-badge gl-full">Full, waiting list open</span>',
                     items["Turnen"])
    assert re.search(r'\(Example\)</span><span class="gl-badge gl-few">3 places left</span>', items["Basteln"]), \
        items["Basteln"]
    assert "gl-badge" not in items["Singen"] and "gl-badge" not in items["Waldtag"]
    assert '<span class="cu-bar gl-full" aria-hidden="true">' in items["Turnen"]
    assert '<span class="cu-bar gl-few" aria-hidden="true">' in items["Basteln"]
    assert '<span class="cu-bar" aria-hidden="true">' in items["Singen"]


def test_coming_up_in_german(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    organisers_programme()
    items = coming_up_items(listing(admin_client, "/admin/", headers=DE))
    assert '<span class="gl-badge gl-full">Ausgebucht, Warteliste offen</span>' in items["Turnen"]
    assert '<span class="gl-badge gl-few">Noch 3 Plätze frei</span>' in items["Basteln"]


def glance_heading(admin_client, session, headers=EN):
    from tests.test_session_at_a_glance import card, heading

    html = admin_client.get(reverse("admin:signups_session_change", args=[session.pk]), **headers).content.decode()
    return heading(html), card(html)


def test_the_change_pages_card_has_the_state_badge_and_bar(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = organisers_programme()
    heading, glance = glance_heading(admin_client, made.full)
    assert heading.endswith(" " + badge("Full, waiting list open", "full"))
    assert '<span class="cu-bar gl-full" aria-hidden="true">' in glance
    heading, glance = glance_heading(admin_client, made.few)
    assert heading.endswith(f' {badge("Example")} {badge("3 places left", "few")}')
    heading, _glance = glance_heading(admin_client, made.past)
    assert heading.endswith(" " + badge("Has taken place"))
    heading, _glance = glance_heading(admin_client, made.called_off)  # its error note says it
    assert "gl-badge" not in heading
    heading, _glance = glance_heading(admin_client, made.roomy)
    assert "gl-badge" not in heading


# The tokens: status.css's and site.css's own values (Ruling 4505).
SITE_TOKENS = {False: {"--warn": "#6b4e00", "--warn-bg": "#fdf3d8", "--bad": "#a3322b", "--bad-bg": "#fbeceb"},
               True: {"--warn": "#f1d38a", "--warn-bg": "#3a3118", "--bad": "#f0a39d", "--bad-bg": "#3a201f"}}
GL_FROM = {"--gl-few": "--warn", "--gl-few-bg": "--warn-bg", "--gl-few-edge": "--few-edge", "--gl-full": "--wait",
           "--gl-full-bg": "--wait-bg", "--gl-full-edge": "--wait-edge", "--gl-bad": "--bad", "--gl-bad-bg": "--bad-bg"}


def family_tokens(dark: bool) -> dict:
    from tests.test_status_chips import CHOSEN_DARK, LIGHT, SITE_CSS, status_css, tokens

    context = CHOSEN_DARK if dark else LIGHT
    return {**tokens(SITE_CSS.read_text(encoding="utf-8"), context), **tokens(status_css(), context)}


def test_the_site_tokens_are_as_written_here():
    for dark in (False, True):
        known = family_tokens(dark)
        assert {name: known[name] for name in SITE_TOKENS[dark]} == SITE_TOKENS[dark]


def glance_tokens(text: str) -> dict:
    return dict(part.split(":", 1) for part in text.split(";") if part.startswith("--"))


def test_the_organisers_tokens_equal_the_families_in_each_of_the_three_blocks():
    css = GLANCE.read_text(encoding="utf-8")
    light = glance_tokens(css_declarations(css, ':root,html[data-theme="light"]'))
    dark_auto = glance_tokens(block(block(css, "@media (prefers-color-scheme:dark)"), ":root"))
    dark_chosen = glance_tokens(css_declarations(css, 'html[data-theme="dark"]'))
    for found, dark in ((light, False), (dark_auto, True), (dark_chosen, True)):
        known = family_tokens(dark)
        assert {name: found[name] for name in GL_FROM} == {name: known[source] for name, source in GL_FROM.items()}
        assert found["--gl-list"] == known["--wait-edge"]  # the waiting dot is the waiting list's violet


def test_the_badges_and_bars_rules():
    css = GLANCE.read_text(encoding="utf-8")
    assert css_declarations(css, ".gl-badge.gl-few") == (
        "color:var(--gl-few);background:var(--gl-few-bg);border-color:var(--gl-few-edge)")
    assert css_declarations(css, ".gl-badge.gl-full") == (
        "color:var(--gl-full);background:var(--gl-full-bg);border-color:var(--gl-full-edge)")
    assert css_declarations(css, ".gl-badge.gl-bad") == (
        "color:var(--gl-bad);background:var(--gl-bad-bg);border-color:var(--gl-bad)")
    assert "background:var(--body-quiet-color)" in css_declarations(css, ".cu-bar span")
    assert "--link-fg" not in css_declarations(css, ".cu-bar span")
    assert css_declarations(css, ".cu-bar.gl-few span") == "background:var(--gl-few-edge)"
    assert css_declarations(css, ".cu-bar.gl-full span") == "background:var(--gl-full-edge)"


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
def test_the_badges_and_bars_read_on_the_admins_backgrounds(dark):
    from theming.palette import TEXT_MIN, UI_MIN, contrast
    from theming.theme import ADMIN_DARK_BACKGROUNDS, ADMIN_LIGHT_BACKGROUNDS

    known = family_tokens(dark)
    backgrounds = ADMIN_DARK_BACKGROUNDS if dark else ADMIN_LIGHT_BACKGROUNDS
    track = "#212121" if dark else "#f8f8f8"  # Django's --darkened-bg
    for text, fill, edge in (("--warn", "--warn-bg", "--few-edge"), ("--wait", "--wait-bg", "--wait-edge"),
                             ("--bad", "--bad-bg", "--bad")):
        assert contrast(known[text], known[fill]) >= 6.0
        assert min(contrast(known[edge], colour) for colour in backgrounds) >= UI_MIN + 1  # ≥ 4.14
    for fill in ("--few-edge", "--wait-edge"):
        assert contrast(known[fill], track) >= TEXT_MIN
    grey = "#d0d0d0" if dark else "#666666"  # Django's --body-quiet-color
    assert contrast(grey, track) >= 5


# --- «Add session» is the sessions list's main button (Rulings 4506, 4526) ------------------------

ADD_RULE = (".model-session .object-tools a.addlink{--button-fg:inherit;--object-tools-fg:var(--button-fg);"
            "--object-tools-bg:var(--button-bg);--object-tools-hover-bg:var(--button-hover-bg)}")


def test_the_add_link_comes_first(admin_client):
    html = listing(admin_client)
    tools = re.search(r'<ul class="object-tools">(.*?)</ul>', html, re.S).group(1)
    items = re.findall(r'<li>\s*<a href="([^"]+)"( class="addlink")?', tools)
    assert items[0] == (reverse("admin:signups_session_add"), ' class="addlink"')
    assert [href for href, _cls in items[1:]] == [reverse("admin:signups_session_programme"),
                                                    reverse("admin:signups_penalties"),
                                                    reverse("admin:signups_session_year")]
    assert '<body class=' in html and re.search(r'<body class="[^"]*\bmodel-session\b', html)


def test_the_add_link_is_the_main_button_by_its_rule():
    assert GLANCE.read_text(encoding="utf-8").count(ADD_RULE) == 1


def test_the_add_link_in_german(admin_client):
    html = listing(admin_client, headers=DE)
    assert re.search(r'class="addlink">\s*Anlass hinzufügen\s*</a>', html)


# --- the code review (Rulings 4561a-4561e) ---------------------------------------------------------

SENT_CHIP = re.compile(r'<p class="centred">\s*<span class="(chip [^"]+)">(<svg .*?</svg>)([^<]*)</span>\s*</p>', re.S)
FULL_NOW = "The session is full at the moment. When you confirm, you are put on the waiting list."
TOO_FEW = "Not enough places are left for your party at the moment. When you confirm, you are put on the waiting list."
STEP_TO_WAIT = "Tap the link in it to join the waiting list."


def icon(name: str) -> str:
    return (TEMPLATES / "icons" / f"{name}.svg").read_text(encoding="utf-8")


def sent(client, session, query="") -> str:
    return client.get(reverse("signup_sent", args=[session.public_id]) + query, **EN).content.decode()


@pytest.mark.parametrize("max_people, taken, party, chip, symbol, words", [
    (10, 8, 4, "chip chip-few", "alert", "2 places left"),  # the review's case: room, but too little
    (10, 3, 8, "chip chip-free", "users", "7 places left"),
    (4, 4, 1, "chip chip-wait", "list-numbered", "Full, waiting list open"),  # violet only when full
])
def test_the_sent_page_shows_the_sessions_real_room(client, max_people, taken, party, chip, symbol, words):
    """A party bigger than the places left waits while the session still has room: the sent page
    shows the session page's chip, and its second step says the party goes on the waiting list
    (Ruling 4561a)."""
    session = a_session(max_people, taken)
    html = sent(client, session, f"?wait={party}")
    assert [(found.group(1), found.group(2), found.group(3)) for found in SENT_CHIP.finditer(html)] == [
        (chip, icon(symbol), words)]
    assert ("Full, waiting list open" in html) == (chip == "chip chip-wait")
    assert STEP_TO_WAIT in html
    assert html.index('class="hint centred"') < html.index(words) < html.index('class="sent-to')


def test_the_sent_page_of_a_party_that_fits_shows_no_chip(client):
    html = sent(client, a_session(10, 8), "?wait=2")
    assert not SENT_CHIP.search(html) and STEP_TO_WAIT not in html


def test_the_sent_page_reads_the_places_left_once(client, django_assert_max_num_queries):
    session = a_session(10, 8)
    with django_assert_max_num_queries(10) as queries:
        assert "2 places left" in sent(client, session, "?wait=4")
    assert len([q for q in queries.captured_queries if "SUM" in q["sql"].upper()]) == 1


def manage(client, signup) -> str:
    return client.get(reverse("manage", args=[signup.token]), **EN).content.decode()


@pytest.mark.parametrize("max_people, taken, party, full", [(10, 8, 4, False), (4, 4, 1, True), (4, 3, 2, False)])
def test_the_manage_page_says_full_only_when_no_place_is_left(client, max_people, taken, party, full):
    """«The session is full at the moment» only at 0 places left; with places left, too few for
    the party, its own sentence (Ruling 4561a). Both before the button to join the waiting list."""
    signup = make_signup(a_session(max_people, taken), status=Signup.Status.PENDING, adults=party, children=0)
    html = manage(client, signup)
    sentence = FULL_NOW if full else TOO_FEW
    assert html.count(sentence) == 1 and (TOO_FEW if full else FULL_NOW) not in html
    assert f'</span>\n    <p>{sentence}</p>' in html  # right under the violet chip, as before
    assert html.count("Waiting list · not confirmed yet") == 1
    assert html.index(sentence) < html.index('value="confirm"')


def test_the_manage_pages_sentence_costs_no_query_more(client, django_assert_max_num_queries):
    signup = make_signup(a_session(10, 8), status=Signup.Status.PENDING, adults=4, children=0)
    manage(client, signup)
    with django_assert_max_num_queries(30) as queries:
        assert TOO_FEW in manage(client, signup)
    assert len([q for q in queries.captured_queries if "SUM" in q["sql"].upper()]) == 1


@pytest.mark.parametrize("status", [Signup.Status.CONFIRMED, Signup.Status.WAITING])
@pytest.mark.parametrize("ended, symbol", [(True, "flag"), (False, "clock")])
def test_the_manage_pages_notice_takes_the_flag_once_the_session_has_taken_place(client, status, ended, symbol):
    """The flag says «has taken place», as on the session page; under way, the clock still says it
    started (Ruling 4561d)."""
    start = timezone.now() - timedelta(hours=3 if ended else 1)
    session = make_session(max_people=10, starts_at=start, ends_at=start + timedelta(hours=2))
    html = manage(client, make_signup(session, status=status))
    notice = re.search(r'<p class="notice">(<svg .*?</svg>)<span>The session has started', html, re.S)
    assert notice.group(1) == icon(symbol)


# One count in the first screen on a laptop (Ruling 4561c, revising 4521): from 60rem the open card
# stands beside the facts with the same chip, so the chip under the facts carries the open state's
# class and session-columns.css hides it there.
from tests.test_organisers_pages_tidy import in_chromium, needs_chromium, site  # noqa: E402

FACTS_CHIP = re.compile(r'<p class="(room-chip[^"]*)">')


@pytest.mark.parametrize("taken, classes", [(0, ["room-chip is-open", "room-chip"]), (9, ["room-chip is-open", "room-chip"]),
                                            (10, ["room-chip"])])
def test_only_the_open_states_chip_under_the_facts_carries_the_class(client, taken, classes):
    html = page(client, a_session(10, taken))
    assert FACTS_CHIP.findall(html) == classes
    assert FACTS_CHIP.findall(before_signup(html)) == classes[:1]


def test_the_previews_chip_under_the_facts_carries_it_too(admin_client):
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "session"}, **EN).content.decode()
    assert FACTS_CHIP.findall(html) == ["room-chip is-open", "room-chip"]


def test_the_columns_sheet_hides_it_from_60rem():
    from tests.test_the_session_page import WIDE, columns_css, comments_out, declarations, media_block

    wide = media_block(comments_out(columns_css()), WIDE)
    assert declarations(wide, ".room-chip.is-open") == "display: none;"
    assert comments_out(columns_css()).count(".room-chip") == 1


SHOWN = r"""async () => {
  const shown = (element) => !!element && getComputedStyle(element).display !== "none" && element.offsetHeight > 0;
  return { facts: shown(document.querySelector(".before-signup .room-chip")),
           card: shown(document.querySelector("#signup .room-chip")) };
}"""


@needs_chromium
def test_from_60rem_the_open_page_shows_one_chip_and_the_full_page_keeps_its_one(client):
    open_url = reverse("session_detail", args=[a_session(10, 8).public_id])
    full_url = reverse("session_detail", args=[a_session(4, 4, title="Singing").public_id])
    visits = [{"site": "en", "url": url, "width": width, "measure": SHOWN}
              for url in (open_url, full_url) for width in (390, 959, 960, 1280)]
    seen = in_chromium({"en": site(client, [open_url, full_url])}, visits)
    assert seen[:4] == [{"facts": True, "card": True}] * 2 + [{"facts": False, "card": True}] * 2
    assert seen[4:] == [{"facts": True, "card": False}] * 4


def test_the_change_pages_badges_keep_a_ring_on_the_coloured_bar():
    """On the club-coloured heading bar the badges' fills and edges fade; a ring in the admin's own
    page colour keeps their shape at 3:1 or more in both modes (Ruling 4561b)."""
    css = GLANCE.read_text(encoding="utf-8")
    assert css_declarations(css, ".session-glance h2 .gl-badge") == (
        "margin:0 0 0 .25em;font-size:.75rem;box-shadow:0 0 0 1.5px var(--body-bg)")


@pytest.mark.parametrize("accent", ["#b4462b", "#1f6f5c", "#f2c400"])
@pytest.mark.parametrize("background", ["plain", "tinted", "glow", "paper"])
def test_the_ring_reads_on_the_bar_in_both_modes(admin_client, accent, background):
    """The bar is --header-bg, the light link colour, in both modes (the header keeps its light
    colours); the ring is Django's --body-bg, #fff light and #121212 dark (Ruling 4561b). In
    Chromium: red 5.45 / 3.44, green 6.02 / 3.11, yellow 4.91 / 3.82."""
    from django.core.cache import cache

    from tests.test_appearance_admin import set_appearance
    from theming.palette import UI_MIN, contrast

    ring = css_declarations(GLANCE.read_text(encoding="utf-8"), ".session-glance h2 .gl-badge")
    assert ring.endswith(";box-shadow:0 0 0 1.5px var(--body-bg)")
    set_appearance(accent=accent, background=background)
    cache.clear()
    session = a_session(10, 8)
    html = admin_client.get(reverse("admin:signups_session_change", args=[session.pk]), **EN).content.decode()
    assert '<span class="gl-badge gl-few">' in html
    style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    [bar] = re.findall(r"--header-bg:(#[0-9a-f]{6});", style)
    assert contrast("#ffffff", bar) >= UI_MIN and contrast("#121212", bar) >= UI_MIN


# --- the confirmation email says it the same way (Ruling 4561g) ------------------------------------

from signups import messages  # noqa: E402

LEAD_IN = "Please confirm your sign-up by opening this link:"
JOIN = "Join the waiting list"


@pytest.fixture
def emails_in_english(settings):
    settings.LANGUAGE_CODE = "en"  # the installation's language, German unless set


@pytest.mark.usefixtures("emails_in_english")

@pytest.mark.parametrize("max_people, taken, party, full", [(10, 8, 4, False), (4, 4, 1, True), (4, 3, 2, False)])
def test_the_confirmation_email_says_full_only_when_no_place_is_left(settings, max_people, taken, party, full):
    """As the manage page (Ruling 4561a): «The session is full at the moment» only at 0 places
    left; with places left, too few for the party, its own sentence. Both parts of the email, in
    the same place as before; the subject and the button still say the waiting list."""
    signup = make_signup(a_session(max_people, taken), status=Signup.Status.PENDING, adults=party, children=0)
    message = messages.build_message(messages.CONFIRM, signup)
    sentence, other = (FULL_NOW, TOO_FEW) if full else (TOO_FEW, FULL_NOW)
    link = f"{settings.SITE_URL}/c/{signup.token}/"
    assert message.subject == f"Waiting list – please confirm your sign-up: {signup.session.title}"
    html, body = message.html, message.body
    assert html.count(sentence) == 1 and other not in html
    assert f'<p style="margin:0 0 16px;">{sentence}</p>\n<p style="margin:0;">{LEAD_IN}</p>\n<table' in html
    assert html.index("Hello ") < html.index(sentence) < html.index(link) and f">{JOIN}</a>" in html
    assert body.count(sentence) == 1 and other not in body
    assert body.startswith(f"Hello {signup.name},\n\n{sentence}\n\n{LEAD_IN}\n{link}\n\n")


@pytest.mark.usefixtures("emails_in_english")
def test_a_party_that_fits_hears_of_no_waiting_list():
    signup = make_signup(a_session(10, 8), status=Signup.Status.PENDING, adults=2, children=0)
    message = messages.build_message(messages.CONFIRM, signup)
    for text in (message.subject, message.body, message.html):
        assert FULL_NOW not in text and TOO_FEW not in text and "Waiting list" not in text and JOIN not in text


@pytest.mark.usefixtures("emails_in_english")
def test_the_emails_sentence_costs_no_query_more(django_assert_max_num_queries):
    """The places left are read once, as before (one SUM)."""
    signup = make_signup(a_session(10, 8), status=Signup.Status.PENDING, adults=4, children=0)
    with django_assert_max_num_queries(20) as queries:
        assert TOO_FEW in messages.build_message(messages.CONFIRM, signup).body
    assert len([q for q in queries.captured_queries if "SUM" in q["sql"].upper()]) == 1


def test_the_emails_too_few_sentence_points_to_the_manage_pages_comment():
    """One comment for translators per message (Ruling 4461f): the manage page's names the email too."""
    manage_page = source("manage.html")
    assert ("{# Translators: on the page of a sign-up not confirmed yet and in its confirmation email, when places "
            "are left but too few for the party: confirming puts it on the waiting list (Rulings 4561a, 4561g). #}"
            ) in manage_page
    pointer = "{# Its comment for translators is manage.html's, which names this email too: one per .po entry (Ruling 4461f). #}"
    for name in ("email/confirm_body.html", "email/confirm_body.txt"):
        text = source(name)
        assert text.count(TOO_FEW) == 1 and f'{pointer}{{% translate "{TOO_FEW}" %}}' in text, name
