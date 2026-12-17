"""Round 80: a status that speaks for itself (Rulings 3501-3504, 3521-3526, 3550a-).

The chips that tell a family whether they can still come have fixed meanings that never
come from the club colour: places free (an outline), few left (amber), full with a waiting
list (violet), in their own sheet, status.css."""
import re
from functools import lru_cache
from pathlib import Path

import pytest
from django.urls import reverse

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
    assert 0 < STATUS_CSS.stat().st_size <= 2300  # Ruling 3521


def test_site_css_is_untouched():
    assert SITE_CSS.stat().st_size == 20190


def test_the_sheet_reads_no_club_colour():
    """Ruling 3524: nothing in it comes from the club colour or the second colour."""
    css = status_css()
    read = set(re.findall(r"var\((--[\w-]+)", css))
    assert read <= {"--text", "--border", "--warn", "--warn-bg", "--few-edge", "--wait", "--wait-bg", "--wait-edge"}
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
    assert contexts == {LIGHT, SYSTEM_DARK, CHOSEN_DARK}


def test_each_state_has_its_own_rule_with_an_edge_drawn_as_a_border():
    """Ruling 3521: a border, not an inset shadow, so forced colours and print keep it."""
    assert declarations(".chip.chip-free") == {
        "color": "var(--text)", "background": "none", "border": "1px solid var(--border)"}
    assert declarations(".chip-few") == {
        "color": "var(--warn)", "background": "var(--warn-bg)", "border": "1px solid var(--few-edge)"}
    # Ruling 3526: the manage page's «On the waiting list» looks as the chip does.
    assert declarations(".chip-wait, .status-waiting") == {
        "color": "var(--wait)", "background": "var(--wait-bg)", "border": "1px solid var(--wait-edge)"}
    assert "box-shadow: inset" not in status_css()


def test_a_chip_with_an_edge_keeps_its_size():
    """The border takes its pixel from site.css's padding (.35rem .75rem), so a chip with an
    edge is as big as one without; the date chip's state keeps its own padding."""
    assert declarations(".chip:is(.chip-free, .chip-few, .chip-wait, .status-waiting)") == {
        "padding": "calc(.35rem - 1px) calc(.75rem - 1px)"}


# --- the colours on every background any look can give (Rulings 3501, 3521) ---------------

ACCENTS = ("#1f6f5c", "#f4a300", "#2e7d32", "#d52b1e", "#1f4e8c", "#6b6b6b", "#ffffff", "#000000")
SECONDS = (None, "#f4a300", "#ffffff", "#000000")


@lru_cache(maxsize=1)
def looks():
    """(light, dark) palettes with the backgrounds each draws: the builder check's set, 8 club
    colours, plain or tinted, plain, glow or paper, 4 second colours. A glow's backgrounds are
    the corners of its boxes, paper's its strongest speck; the cards are #fff and #1b2225."""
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
    assert len(drawn) > 50  # 67 light and 65 dark when the check ran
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
        few, wait = (resolve(declarations(s)["background"], known) for s in (".chip-few", ".chip-wait, .status-waiting"))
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
    chips = (TEMPLATES / "_session_chips.html").read_text(encoding="utf-8")
    assert 'chip-few">{% include "signups/icons/alert.svg" %}' in chips
    assert 'chip-free">{% include "signups/icons/users.svg" %}' in chips
    assert '<span class="chip chip-wait">{% include "signups/icons/clock.svg" %}' in chips
    date = (TEMPLATES / "_date_chip.html").read_text(encoding="utf-8")
    assert 'class="date-state chip-wait"' in date and "chip-few{% else %}chip-free" in date


@pytest.mark.django_db
def test_the_manage_pages_waiting_list_is_the_chips_violet(client):
    """Ruling 3526: «On the waiting list» takes the waiting list's colour; «Waiting for
    confirmation» stays amber (site.css)."""
    from signups.models import Signup

    session = make_session(title="Crafts", max_people=2)
    make_signup(session, adults=1, children=1)
    waiting = make_signup(session, status=Signup.Status.WAITING)
    html = client.get(reverse("manage", args=[waiting.token]), **EN).content.decode()
    assert '<span class="chip status-waiting">' in html
    assert declarations(".chip-wait, .status-waiting")["background"] == "var(--wait-bg)"
    site = SITE_CSS.read_text(encoding="utf-8")
    assert ".status-pending, .status-waiting, .hero-wait, .chip-wait { color: var(--warn); background: var(--warn-bg); }" in site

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

