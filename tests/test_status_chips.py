"""Round 80: a status that speaks for itself (Rulings 3501-3504, 3521-3526, 3550a-).

The chips that tell a family whether they can still come have fixed meanings that never
come from the club colour: places free (an outline), few left (amber), full with a waiting
list (violet), in their own sheet, status.css."""
import re
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.models import Category, Signup
from tests.factories import make_session, make_signup
from tests.test_card_style import rules
from theming.palette import BLACK, PAPER_ALPHA, TEXT_MIN, UI_MIN, WHITE, _box, build_palettes, contrast, mix

ROOT = Path(__file__).resolve().parent.parent
STATUS_CSS = ROOT / "signups/static/signups/status.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
BASE = ROOT / "signups/templates/signups/base.html"
SITE_LINK = '<link rel="stylesheet" href="/static/signups/site.css">'
STATUS_LINK = '<link rel="stylesheet" href="/static/signups/status.css">'
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}

LIGHT = ()
SYSTEM_DARK = ("@media screen and (prefers-color-scheme: dark)",)
CHOSEN_DARK = ("@media screen",)
TOKEN_BLOCKS = {LIGHT: ":root", SYSTEM_DARK: ':root:not([data-mode="light"])', CHOSEN_DARK: ':root[data-mode="dark"]'}


def status_css() -> str:
    return STATUS_CSS.read_text(encoding="utf-8")


def tokens(css: str, context: tuple) -> dict:
    """The custom properties ``css`` sets on the root in ``context``."""
    found = {}
    for where, selector, declarations in rules(css):
        if where == context and selector == TOKEN_BLOCKS[context]:
            found.update((name, value) for name, value in declarations if name.startswith("--"))
    return found


def declarations(selector: str) -> dict:
    [found] = [dict(body) for where, head, body in rules(status_css()) if head == selector and not where]
    return found


# --- the sheet (Ruling 3521) ---------------------------------------------------------------

def test_the_sheet_stays_within_its_cap():
    assert 0 < STATUS_CSS.stat().st_size <= 2450  # Ruling 3521; the bar in forced colours (Ruling 5101)


def test_site_css_is_untouched():
    assert SITE_CSS.stat().st_size == 20190


def test_the_sheet_reads_no_club_colour():
    """Ruling 3524: nothing in it comes from the club colour or the second colour."""
    css = status_css()
    read = set(re.findall(r"var\((--[\w-]+)", css))
    # The page's grey for a bar with room and a called-off or past date tile (Rulings 4502, 4503).
    assert read <= {"--text", "--border", "--warn", "--warn-bg", "--few-edge", "--wait", "--wait-bg", "--wait-edge",
                    "--muted"}
    for name in ("--accent", "--second", "--link", "--accent-edge", "--on-accent", "--on-second", "--glow"):
        assert name not in css


def test_the_tokens_are_set_as_site_css_sets_its_own():
    """Light on the root; dark only on screen, by the system without data-mode="light" and by
    data-mode="dark": print stays light."""
    css = status_css()
    light, system, chosen = (tokens(css, context) for context in (LIGHT, SYSTEM_DARK, CHOSEN_DARK))
    assert light == {"--few-edge": "#8f6400", "--wait": "#5a2a8c", "--wait-bg": "#f1e8fb", "--wait-edge": "#7b46b8"}
    assert system == chosen == {"--few-edge": "#d6a02f", "--wait": "#dcc6f5", "--wait-bg": "#2c2140",
                                "--wait-edge": "#b394e2"}
    contexts = {where for where, _selector, _body in rules(css)}
    # The bar in forced colours sets no token (Ruling 5101).
    assert contexts == {LIGHT, SYSTEM_DARK, CHOSEN_DARK, ("@media (forced-colors: active)",)}


def test_each_state_has_its_own_rule_with_an_edge_drawn_as_a_border():
    """Ruling 3521: a border, not an inset shadow, so forced colours and print keep it."""
    assert declarations(".chip.chip-free") == {
        "color": "var(--text)", "background": "none", "border": "1px solid var(--border)"}
    assert declarations(".chip-few") == {
        "color": "var(--warn)", "background": "var(--warn-bg)", "border": "1px solid var(--few-edge)"}
    # Ruling 3526: the manage page's «On the waiting list» looks as the chip does.
    assert declarations(".chip-wait, .status-waiting") == {
        "color": "var(--wait)", "background": "var(--wait-bg)", "border": "1px solid var(--wait-edge)"}
    # Round 90's grey date tile (Ruling 4503) keeps site.css's inset edge, so the tile keeps its
    # size; no chip has one (Ruling 4560f).
    assert [head for _where, head, body in rules(status_css())
            if any(name == "box-shadow" and value.startswith("inset") for name, value in body)] == [".date-tile.is-off"]


def test_a_chip_with_an_edge_keeps_its_size():
    """The border takes its pixel from site.css's padding (.35rem .75rem), so a chip with an
    edge is as big as one without; the date chip's state keeps its own padding."""
    assert declarations(".chip:is(.chip-free, .chip-few, .chip-wait, .status-waiting)") == {
        "padding": "calc(.35rem - 1px) calc(.75rem - 1px)"}


def test_a_date_chip_with_an_edged_state_is_as_tall_as_its_neighbours():
    """Ruling 3550c: a date chip's state has no padding above or below to give the border's
    pixel, so a negative margin does: measured in Chromium, every date chip 46.4px high, few
    left and waiting list too (48.4px without it). The roomy state draws no edge."""
    assert declarations(".date-state:is(.chip-few, .chip-wait)") == {"margin-block": "-1px"}
    assert not [head for _where, head, _body in rules(status_css()) if "date-state" in head and "chip-free" in head]


# --- the colours on every background any look can give (Rulings 3501, 3521) ---------------

# The builder check's 8 club colours and violet, the waiting list's own edge (Ruling 3552b).
ACCENTS = ("#1f6f5c", "#f4a300", "#2e7d32", "#d52b1e", "#1f4e8c", "#6b6b6b", "#ffffff", "#000000", "#7b46b8")
SECONDS = (None, "#f4a300", "#ffffff", "#000000")


@lru_cache(maxsize=1)
def looks():
    """(light, dark) palettes with the backgrounds each draws: the builder check's set, its 8
    club colours and violet, plain or tinted, plain, glow or paper, 4 second colours. A glow's
    backgrounds are the corners of its boxes, paper's its strongest speck; the cards are #fff
    and #1b2225."""
    found = []
    for accent in ACCENTS:
        for tinted in (False, True):
            for background in ("plain", "glow", "paper"):
                for second in SECONDS:
                    pair = build_palettes(accent, tinted, False, second, glow=background == "glow",
                                          paper=background == "paper")
                    for palette, towards, alpha in zip(pair, (BLACK, WHITE), PAPER_ALPHA):
                        drawn = [palette.bg, palette.card]
                        if palette.glow_a:
                            drawn += [*_box(palette.glow_a, palette.bg), *_box(palette.glow_b, palette.bg)]
                        if background == "paper":
                            drawn.append(mix(towards, palette.bg, alpha))
                        found.append((palette, drawn))
    return found


def backgrounds(dark: bool) -> set:
    return {colour for palette, drawn in looks() if (palette.card == "#1b2225") == dark for colour in drawn}


def resolve(value: str, known: dict) -> str:
    name = re.fullmatch(r"(?:1px solid )?var\((--[\w-]+)\)", value).group(1)
    return known[name]


def known_tokens(dark: bool) -> dict:
    site, status = SITE_CSS.read_text(encoding="utf-8"), status_css()
    context = CHOSEN_DARK if dark else LIGHT
    return {**tokens(site, context), **tokens(status, context)}


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
@pytest.mark.parametrize("selector", [".chip-few", ".chip-wait, .status-waiting"])
def test_text_reads_on_its_fill_and_the_edge_on_every_background(selector, dark):
    """Every text 6:1 on its fill; every edge 3:1 on the darkest and lightest page background
    and card any look gives (Ruling 3521; the amber edge's lowest is 3.145, on a glow's
    corner, Ruling 3550a)."""
    known, rule = known_tokens(dark), declarations(selector)
    text, fill, edge = (resolve(rule[name], known) for name in ("color", "background", "border"))
    assert contrast(text, fill) >= 6.0
    drawn = backgrounds(dark)
    assert len(drawn) > 50  # 67 light and 65 dark when the check ran; 76 and 73 with violet
    assert min(contrast(edge, colour) for colour in drawn) >= UI_MIN
    assert contrast(edge, "#1b2225" if dark else "#ffffff") >= 4.5  # on the card it sits on


def test_places_free_reads_in_every_look():
    """The outline chip takes the page's ink and line: 4.5:1 and 3:1 on every background."""
    for palette, drawn in looks():
        assert min(contrast(palette.text, colour) for colour in drawn) >= TEXT_MIN
        assert min(contrast(palette.border, colour) for colour in drawn) >= UI_MIN


def test_the_three_states_look_different_in_both_modes():
    for dark in (False, True):
        known = known_tokens(dark)
        few, wait = (resolve(declarations(selector)["background"], known)
                     for selector in (".chip-few", ".chip-wait, .status-waiting"))
        assert few != wait and declarations(".chip.chip-free")["background"] == "none"


# --- where it is linked ---------------------------------------------------------------------

def test_base_links_the_sheet_right_after_site_css():
    source = BASE.read_text(encoding="utf-8")
    site = "<link rel=\"stylesheet\" href=\"{% static 'signups/site.css' %}\">"
    status = "<link rel=\"stylesheet\" href=\"{% static 'signups/status.css' %}\">"
    assert source.count(status) == 1
    assert source[source.index(site) + len(site):].lstrip().startswith(status)


def head(html: str) -> str:
    return html[:html.index("</head>")]


@pytest.mark.django_db
def test_every_family_page_links_it_once_after_site_css(client):
    session = make_session(title="Crafts", max_people=10)
    signup = make_signup(session)
    for url in ("/", reverse("session_detail", args=[session.public_id]), reverse("manage", args=[signup.token]),
                reverse("privacy")):
        html = client.get(url, **EN).content.decode()
        assert html.count(STATUS_LINK) == 1, url
        assert head(html)[head(html).index(SITE_LINK) + len(SITE_LINK):].lstrip().startswith(STATUS_LINK), url


# --- the chips' markup (Rulings 3521, 3525, 3526) ------------------------------------------

TEMPLATES = ROOT / "signups/templates/signups"


def test_the_families_pages_use_the_three_states_and_no_green_or_red_chip():
    """chip-ok and chip-bad stay in site.css, unused by the families' pages (Ruling 3525)."""
    for template in TEMPLATES.rglob("*.html"):
        source = template.read_text(encoding="utf-8")
        assert "chip-ok" not in source and "chip-bad" not in source, template.name
    # The availability chain lives in its own partial since round 90 (Ruling 4501).
    chips = (TEMPLATES / "_room_chip.html").read_text(encoding="utf-8")
    assert 'chip-few">{% include "signups/icons/alert.svg" %}' in chips
    assert 'chip-free">{% include "signups/icons/users.svg" %}' in chips
    assert '<span class="chip chip-wait">{% include "signups/icons/list-numbered.svg" %}' in chips  # Ruling 4504
    date = (TEMPLATES / "_date_chip.html").read_text(encoding="utf-8")
    assert 'class="date-state chip-wait"' in date and "chip-few{% else %}chip-free" in date


@pytest.mark.django_db
def test_the_manage_pages_waiting_list_is_the_chips_violet(client):
    """Ruling 3526: «On the waiting list» takes the waiting list's colour; «Waiting for
    confirmation» stays amber (site.css)."""
    session = make_session(title="Crafts", max_people=2)
    make_signup(session, adults=1, children=1)
    waiting = make_signup(session, status=Signup.Status.WAITING)
    html = client.get(reverse("manage", args=[waiting.token]), **EN).content.decode()
    assert '<span class="chip status-waiting">' in html
    assert declarations(".chip-wait, .status-waiting")["background"] == "var(--wait-bg)"
    site = SITE_CSS.read_text(encoding="utf-8")
    assert (".status-pending, .status-waiting, .hero-wait, .chip-wait { color: var(--warn); "
            "background: var(--warn-bg); }") in site


@pytest.mark.django_db
def test_the_confirmation_pages_waiting_list_hero_is_the_violet_too(client):
    """Ruling 3550d: the hero on «You are on the waiting list» takes the waiting list's colours,
    as the manage page's chip does, and its icon, the numbered list since round 90 (Ruling 4504);
    the hero of a failed check (csrf_failure) stays amber."""
    assert declarations('[data-outcome="waiting"] .hero-wait') == {
        "color": "var(--wait)", "background": "var(--wait-bg)"}
    confirm = (TEMPLATES / "confirm_result.html").read_text(encoding="utf-8")
    assert '<div data-outcome="{{ outcome }}">' in confirm
    content = confirm[confirm.index("{% block content %}"):]
    start = content.index('{% elif outcome == "waiting" %}')
    waiting = content[start:content.index("{% else %}", start)]  # the «full» branch is gone (Ruling 5130)
    assert '<div class="hero hero-wait">{% include "signups/icons/list-numbered.svg" %}</div>' in waiting
    assert "data-outcome" not in (TEMPLATES / "csrf_failure.html").read_text(encoding="utf-8")


# --- the day words (Ruling 3522) ----------------------------------------------------------

SITE_SOON = (".chip-soon { color: var(--on-accent); background: var(--accent); "
             "box-shadow: inset 0 0 0 1.5px var(--accent-edge); }")


def test_the_day_words_are_a_quiet_label_in_the_ink_colour():
    """«Today», «Tomorrow», «Happening now»: ink text, the icon in currentColor, no fill, no
    edge, no padding at the sides, so they never look like the «Sign up» button."""
    assert declarations(".chip.chip-soon") == {
        "color": "var(--text)", "background": "none", "box-shadow": "none", "padding-inline": "0",
        "font-weight": "700"}


def test_site_css_keeps_its_rule_and_the_label_wins_by_weight():
    """site.css stays byte for byte, so its club-colour rule stays; two classes beat its one,
    wherever the sheets come."""
    assert SITE_SOON in SITE_CSS.read_text(encoding="utf-8")
    assert [head for _where, head, _body in rules(SITE_CSS.read_text(encoding="utf-8")) if "chip-soon" in head] == [
        ".chip-soon"]
    assert [head for _where, head, _body in rules(status_css()) if "chip-soon" in head] == [".chip.chip-soon"]


def test_the_day_words_icons_follow_the_text():
    for name in ("calendar", "clock"):
        svg = (ROOT / f"signups/templates/signups/icons/{name}.svg").read_text(encoding="utf-8")
        assert 'stroke="currentColor"' in svg and "fill=\"none\"" in svg


# --- «More sessions» show whether there is room (Ruling 3523) ------------------------------

ZH = ZoneInfo("Europe/Zurich")
NOW = datetime(2026, 12, 16, 9, 0, tzinfo=ZH)


def at(days, hour=15, **values):
    starts = (NOW + timedelta(days=days)).replace(hour=hour, minute=0)
    return make_session(starts_at=starts, ends_at=starts + timedelta(hours=2), **values)


def section(html: str) -> str:
    found = re.search(r'<section class="more-sessions" aria-labelledby="more-heading">(.*?)</section>', html, re.S)
    return found.group(1)


def row_of(html: str, session) -> str:
    url = reverse("session_detail", args=[session.public_id])
    found = re.search(rf'<a class="card session-card" href="{url}">.*?</a>', html, re.S)
    return re.sub(r"\s+", " ", found.group(0))


def chip_classes(html: str) -> list:
    return re.findall(r'<span class="(chip [^"]*)">', html)


@pytest.fixture
def frozen(monkeypatch, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    monkeypatch.setattr(timezone, "now", lambda: NOW)


@pytest.mark.django_db
def test_more_sessions_rows_show_the_day_word_the_example_and_the_room(client, frozen):
    own = at(9, title="Own", max_people=10)
    today = at(0, hour=18, title="Tonight", max_people=10, is_example=True)
    tomorrow = at(1, title="Tomorrow's", max_people=4)
    make_signup(tomorrow, adults=1, children=1)  # 2 left
    full = at(2, title="Packed", max_people=2)
    make_signup(full, adults=1, children=1)
    part = section(client.get(reverse("session_detail", args=[own.public_id]), **EN).content.decode())
    assert chip_classes(row_of(part, today)) == ["chip chip-soon", "chip chip-neutral", "chip chip-free"]
    assert ">Today</span>" in row_of(part, today) and "10 places left" in row_of(part, today)
    assert chip_classes(row_of(part, tomorrow)) == ["chip chip-soon", "chip chip-few"]
    assert ">Tomorrow</span>" in row_of(part, tomorrow) and "2 places left" in row_of(part, tomorrow)
    assert chip_classes(row_of(part, full)) == ["chip chip-wait"]
    assert "Full, waiting list open" in row_of(part, full)


@pytest.mark.django_db
def test_a_row_without_a_maximum_or_a_word_has_no_chips(client, frozen):
    own = at(9, title="Own")
    plain = at(5, title="Plain")
    part = section(client.get(reverse("session_detail", args=[own.public_id]), **EN).content.decode())
    assert '<span class="chips"' not in row_of(part, plain)


@pytest.mark.django_db
def test_a_more_sessions_row_is_the_home_lists_row_without_its_transition_name(client, frozen):
    own = at(9, title="Own", max_people=10)
    others = [at(0, hour=18, title="Tonight", max_people=10), at(3, title="Few", max_people=3)]
    home = client.get("/", **EN).content.decode()
    page = client.get(reverse("session_detail", args=[own.public_id]), **EN).content.decode()
    for other in others:
        name = f' style="view-transition-name:date-{other.public_id}"'
        assert row_of(home, other).count(name) == 1
        assert row_of(section(page), other) == row_of(home, other).replace(name, "")


@pytest.mark.django_db
def test_the_context_pairs_each_session_with_its_places_left(client, frozen):
    own = at(9, title="Own", max_people=10)
    roomy, few, open_ended = at(1, title="Roomy", max_people=10), at(2, title="Few", max_people=3), at(3, title="Any")
    make_signup(few)  # 1 left
    response = client.get(reverse("session_detail", args=[own.public_id]), **EN)
    assert [s.pk for s in response.context["more_sessions"]] == [roomy.pk, few.pk, open_ended.pk]
    assert [(s.pk, left) for s, left in response.context["more_rows"]] == [
        (roomy.pk, 10), (few.pk, 1), (open_ended.pk, None)]
    assert all(row[0] is s for row, s in zip(response.context["more_rows"], response.context["more_sessions"]))


QUERIES = 8  # as before round 80: the places left come from the rows the page has (Ruling 3523)


@pytest.mark.django_db
def test_the_places_left_cost_no_query(client, frozen, django_assert_num_queries):
    music = Category.objects.create(name="Music", colour="green")
    own = at(1, title="Own", max_people=10)
    own.categories.set([music])
    make_signup(own)
    for days in range(2, 7):
        other = at(days, title=f"Day {days}", max_people=5)
        other.categories.set([music])
        make_signup(other)
    url = reverse("session_detail", args=[own.public_id])
    client.get(url, **EN)  # the appearance is read once per process
    with django_assert_num_queries(QUERIES):
        assert client.get(url, **EN).status_code == 200


# --- «More sessions» shows a series at a date with room (Ruling 3552a) ---------------------

def forest(days, places=None, taken=0, hour=16, **values):
    """A date of one series (Ruling 1901): «Forest afternoon» at the hut, ``days`` from NOW at
    ``hour``, with ``places`` places of which one family takes ``taken``."""
    session = at(days, hour=hour, title="Forest afternoon", place="Forest hut", max_people=places, **values)
    if taken:
        make_signup(session, adults=1, children=taken - 1)
    return session


def more_of(client, own):
    response = client.get(reverse("session_detail", args=[own.public_id]), **EN)
    return [(s.pk, left) for s, left in response.context["more_rows"]], section(response.content.decode())


def tile(session) -> str:
    """The row's date tile, without its transition name, as the row has it."""
    when = timezone.localtime(session.starts_at)
    return f'<time datetime="{when.isoformat()}" class="date-tile">'


@pytest.mark.django_db
@pytest.mark.parametrize("places, chip, words", [(4, "chip chip-few", "2 places left"),
                                                 (12, "chip chip-free", "10 places left")])
def test_a_series_whose_next_date_is_full_shows_its_first_date_with_room(client, frozen, places, chip, words):
    """Its date, day word, chip and link are those of the first coming date with a place left."""
    own = at(9, title="Own", max_people=10)
    full, roomy, later = forest(0, places=2, taken=2), forest(1, places=places, taken=2), forest(7, places=12)
    rows, part = more_of(client, own)
    assert rows == [(roomy.pk, places - 2)]
    row = row_of(part, roomy)
    assert tile(roomy) in row and '<span class="day" aria-hidden="true">17</span>' in row
    assert chip_classes(row) == ["chip chip-soon", chip]
    assert ">Tomorrow</span>" in row and words in row and "Full, waiting list open" not in part
    for other in (full, later):
        assert reverse("session_detail", args=[other.public_id]) not in part


@pytest.mark.django_db
def test_a_series_without_room_shows_its_next_date_with_the_waiting_list(client, frozen):
    own = at(9, title="Own", max_people=10)
    full = [forest(days, places=2, taken=2) for days in (1, 2, 8)]
    rows, part = more_of(client, own)
    assert rows == [(full[0].pk, 0)]
    row = row_of(part, full[0])
    assert tile(full[0]) in row and chip_classes(row) == ["chip chip-soon", "chip chip-wait"]
    assert ">Tomorrow</span>" in row and "Full, waiting list open" in row


@pytest.mark.django_db
def test_a_date_without_a_maximum_has_room(client, frozen):
    """Ruling 3552g: a date of the series without a limit can always be signed up for."""
    own = at(9, title="Own", max_people=10)
    forest(1, places=2, taken=2)
    open_ended = forest(4)
    forest(8, places=10)
    rows, part = more_of(client, own)
    assert rows == [(open_ended.pk, None)]
    assert tile(open_ended) in row_of(part, open_ended) and "chip" not in row_of(part, open_ended)


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["elsewhere", "past", "under way", "called off"])
def test_a_past_under_way_or_called_off_date_is_never_the_one_shown(client, frozen, page):
    """Each with room, each passed over: only dates that can still be signed up for count,
    whether the page is another session's or one of these dates' own."""
    past = forest(-7, places=10, hour=8)
    under_way = forest(0, places=10, hour=8)  # 08:00–10:00, and it is 09:00
    called_off = forest(1, places=10, hour=8, cancelled_at=NOW - timedelta(days=1))
    full, roomy = forest(2, places=2, taken=2, hour=8), forest(3, places=10, taken=3, hour=8)
    forest(5, places=10, hour=8)
    own = {"elsewhere": None, "past": past, "under way": under_way, "called off": called_off}[page]
    rows, part = more_of(client, own or at(9, title="Own", max_people=10))
    assert rows == [(roomy.pk, 7)]
    assert tile(roomy) in row_of(part, roomy) and chip_classes(row_of(part, roomy)) == ["chip chip-free"]
    assert reverse("session_detail", args=[full.public_id]) not in part


@pytest.mark.django_db
def test_a_series_takes_the_place_of_the_date_it_shows(client, frozen):
    """«More sessions» stays in date order: the series sits where its shown date does."""
    own = at(20, title="Own", max_people=10)
    forest(1, places=2, taken=2)
    roomy = forest(6, places=10)
    forest(8, places=10)
    between = at(3, title="Singing", max_people=10)
    rows, _part = more_of(client, own)
    assert rows == [(between.pk, 10), (roomy.pk, 10)]


@pytest.mark.django_db
def test_the_home_pages_card_of_the_series_is_unchanged(client, frozen):
    """The card stays its next date's, full, with the further dates' chips under it."""
    full, roomy, later = forest(1, places=2, taken=2), forest(2, places=10), forest(8, places=10)
    response = client.get("/", **EN)
    assert [(s.pk, left) for s, left in response.context["sessions"]] == [(full.pk, 0)]
    assert [(s.pk, left) for s, left in response.context["sessions"][0][0].more_dates] == [
        (roomy.pk, 10), (later.pk, 10)]
    html = response.content.decode()
    assert chip_classes(row_of(html, full)) == ["chip chip-soon", "chip chip-wait"]
    for other in (roomy, later):
        url = reverse("session_detail", args=[other.public_id])
        assert f'<a class="date-chip" href="{url}">' in html
        assert f'<a class="card session-card" href="{url}">' not in html


@pytest.mark.django_db
def test_the_series_date_with_room_costs_no_query(client, frozen, django_assert_num_queries):
    own = at(1, title="Own", max_people=10)
    forest(2, places=2, taken=2)
    for days in (3, 9, 16):
        forest(days, places=10, taken=2)
    url = reverse("session_detail", args=[own.public_id])
    client.get(url, **EN)  # the appearance is read once per process
    with django_assert_num_queries(QUERIES):
        response = client.get(url, **EN)
    assert [left for _s, left in response.context["more_rows"]] == [8]
