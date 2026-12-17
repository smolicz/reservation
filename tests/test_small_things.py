"""Round 81: the small things the critique saw (Rulings 3601-3608; the builder's 3650a…).

docs/superpowers/specs/2026-12-17-the-small-things-design.md
"""
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone

from tests.factories import make_picture, make_session
from tests.test_appearance_admin import set_appearance
from tests.test_organisers_pages_tidy import in_chromium, needs_chromium, site

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "signups/static/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZURICH = ZoneInfo("Europe/Zurich")


@pytest.fixture(autouse=True)
def zurich(settings):
    settings.TIME_ZONE = "Europe/Zurich"


@pytest.fixture
def in_march_2030(monkeypatch):
    """It is 1 March 2030: the sessions below are all in the coming weeks."""
    monkeypatch.setattr(timezone, "now", lambda: datetime(2030, 3, 1, 8, 0, tzinfo=ZURICH))


def at(month, day, hour=15, year=2030):
    return datetime(year, month, day, hour, 0, tzinfo=ZURICH)


def block(text, opening):
    """The block that starts at ``opening`` (an at-rule or a selector up to its brace), whole."""
    start = text.index(opening)
    depth, i = 0, text.index("{", start)
    for i in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return text[start:i + 1]
    raise AssertionError(opening)


# ---- 1. Picture cards keep a tidy row (Ruling 3601) ----

CARDS_CSS = STATIC / "cards.css"
DATES_CSS = STATIC / "dates.css"
SUBGRID = "@supports (grid-template-rows: subgrid) {"


def test_the_cards_of_a_row_share_its_height_and_the_chips_hang_below_on_screen_only():
    css = CARDS_CSS.read_text(encoding="utf-8")
    assert ".session-cards > li { display: grid; align-content: start; }" in css
    screen = block(css, "@media screen {")
    assert css.count(SUBGRID) == 1 and SUBGRID in screen
    inside = block(screen, SUBGRID)
    assert re.search(r"\.session-cards \{ row-gap: 0; margin-bottom: -1\.25rem; \}", inside)
    assert re.search(r"\.session-cards > li \{ grid-row: span 2; grid-template-rows: subgrid; "
                     r"margin-bottom: 1\.25rem; \}", inside)
    # The gap the list loses is the one each item carries below it.
    assert re.search(r"\.session-cards \{[^}]*row-gap: 1\.25rem;", css)
    # Print keeps one card under the other.
    assert "subgrid" not in block(css, "@media print {")


def test_the_dates_sheet_no_longer_makes_the_card_fill_the_item():
    css = DATES_CSS.read_text(encoding="utf-8")
    assert "1fr auto" not in css and ".session-cards" not in css


def test_cards_css_may_grow_to_3700_bytes():
    assert len(CARDS_CSS.read_bytes()) <= 3700


ROW_OF_CARDS = """() => {
  const items = [...document.querySelectorAll(".session-cards > li")].slice(0, 3);
  return items.map((li) => {
    const card = li.querySelector(".session-card").getBoundingClientRect();
    const text = li.querySelector(".session-text").getBoundingClientRect();
    const chips = li.querySelector(".more-dates");
    return {top: card.top, height: card.height, content: text.bottom - card.top,
            chips: chips ? chips.getBoundingClientRect().top - card.bottom : null};
  });
}"""


@needs_chromium
def test_at_1280_a_series_card_does_not_stretch_its_row(client, in_march_2030):
    set_appearance(layout="cards", pattern="dots")
    make_picture(make_session(title="Lantern evening", place="Hall", starts_at=at(3, 4)))
    make_session(title="Singing for families with small children and their grandparents",
                 place="Community hall, room 2", starts_at=at(3, 5))
    series = [make_session(title="Forest afternoon", place="Forest hut", starts_at=at(3, 6) + timedelta(weeks=n))
              for n in range(10)]
    make_picture(series[0])
    (cards,) = in_chromium({"en": site(client, ["/"])}, [{"site": "en", "url": "/", "width": 1280,
                                                          "measure": ROW_OF_CARDS}])
    assert len({round(card["top"]) for card in cards}) == 1, cards  # one row
    heights = [card["height"] for card in cards]
    assert max(heights) - min(heights) <= 1, cards
    for card in cards:
        assert card["height"] <= card["content"] + 100, cards
    assert cards[0]["chips"] is None and cards[1]["chips"] is None
    assert 0 <= cards[2]["chips"] <= 12, cards  # below the card, .5rem away


# ---- 2. The month overview on a phone (Ruling 3602) ----

MONTH_CSS = STATIC / "month.css"
MONTH_JS = STATIC / "month.js"
NAV_SHOWN = ".month-box:has(.month-nav:not([hidden])"


def month_rules(context=()):
    from tests.test_card_style import rules

    return {selector: dict(declarations)
            for found, selector, declarations in rules(MONTH_CSS.read_text(encoding="utf-8")) if found == context}


def test_the_arrows_sit_at_the_end_of_the_months_caption_row():
    found = month_rules()
    assert found[".month-nav, .months"] == {"grid-area": "1 / 1"}
    # Level with the caption, which starts below the row's .375rem padding (Ruling 3650b).
    assert found[".month-box > .month-nav"] == {"place-self": "start end", "z-index": "1", "margin-top": ".375rem"}
    # While they show, a caption leaves them room and is as high as they are.
    assert found[NAV_SHOWN + ") caption"] == {"padding-block": ".75rem", "padding-inline-end": "6.5rem"}


def test_the_row_fades_only_while_the_script_says_a_month_is_cut_there():
    found = month_rules()
    # The right while «Next» can go on; the left at the end, where the month before peeks in.
    assert found[NAV_SHOWN + " > :last-child:not([aria-disabled])) .months"] == {"--fr": "var(--fade)"}
    # Ruling 3650a: the left only at the end; a month in the middle starts at the left edge.
    assert found[NAV_SHOWN + " > :first-child:not([aria-disabled]) + [aria-disabled]) .months"] == {
        "--fl": "var(--fade)"}
    css = MONTH_CSS.read_text(encoding="utf-8")
    # Only the narrow row has a mask; without the script the arrows stay hidden and nothing fades.
    assert css.count("mask-image") == 1 and "-webkit-mask" not in css
    assert css.count("--fr:") == 1 and css.count("--fl:") == 1


def test_today_keeps_its_own_rule_in_forced_colours():
    found = month_rules(("@media (forced-colors: active)",))
    assert found['.month-grid [aria-current="date"]'] == {"outline": "2px solid CanvasText", "outline-offset": "-2px"}


def test_month_js_says_its_aria_disabled_is_also_a_styling_hook():
    header = MONTH_JS.read_text(encoding="utf-8").split("(() => {", 1)[0]
    assert "aria-disabled" in header and "month.css" in header and "3602" in header
    assert MONTH_JS.stat().st_size <= 2100  # the script's cap (Ruling 2266) stays


MONTH_ROW = """async () => {
  const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  const box = document.querySelector(".month-box"), row = box.querySelector(".months");
  const nav = box.querySelector(".month-nav"), caption = row.querySelector("caption");
  // The fade's ends as lengths, measured by a probe in the row.
  const fades = () => {
    const probe = document.createElement("i");
    probe.style.cssText = "position:absolute;width:var(--fl, 0px);height:var(--fr, 0px)";
    row.append(probe);
    const found = [probe.offsetWidth, probe.offsetHeight];
    probe.remove();
    return found;
  };
  const today = getComputedStyle(row.querySelector('[aria-current="date"]')).boxShadow;
  const column = row.children[1].querySelector("th").getBoundingClientRect();
  const start = {fades: fades(), navShown: !nav.hidden, next: row.children[1].getBoundingClientRect().left,
                 nextColumn: (column.left + column.right) / 2,
                 rowRight: row.getBoundingClientRect().right, monthRight: row.children[0].getBoundingClientRect().right,
                 navTop: nav.getBoundingClientRect().top, captionTop: caption.getBoundingClientRect().top,
                 navBottom: nav.getBoundingClientRect().bottom, firstDayTop: row.querySelector("tbody").getBoundingClientRect().top,
                 mask: getComputedStyle(row).maskImage};
  row.scrollLeft = row.scrollWidth;
  // month.js marks the end once the scroll has stopped: a few frames, more on a busy machine.
  for (let n = 0; n < 60 && !nav.lastElementChild.hasAttribute("aria-disabled"); n++) await frame();
  await frame();
  return {start, today, end: {fades: fades(), next: nav.lastElementChild.getAttribute("aria-disabled"),
                              back: nav.firstElementChild.getAttribute("aria-disabled")}};
}"""


@needs_chromium
@pytest.mark.parametrize("width", [390, 320])
def test_on_a_phone_the_next_month_fades_and_the_arrows_sit_by_the_caption(client, in_march_2030, width):
    set_appearance(month_overview=True)
    for month in (3, 4, 5):
        make_session(title="Forest afternoon", place="Forest hut", starts_at=at(month, 12))
    make_session(title="Lantern evening", place="Hall", starts_at=at(3, 1, hour=18))  # today
    (seen,) = in_chromium({"de": site(client, ["/"], DE)}, [{"site": "de", "url": "/", "width": width,
                                                            "measure": MONTH_ROW}])
    start, end = seen["start"], seen["end"]
    assert start["navShown"]
    # The arrows' top is the caption's; they end above the first row of days.
    assert abs(start["navTop"] - start["captionTop"]) <= 2, start
    assert start["navBottom"] <= start["firstDayTop"], start
    # Today: a bar along the top of its cell, not a ring on four sides.
    assert re.fullmatch(r"rgb\([\d, ]+\) 0px 3px 0px 0px inset", seen["today"]), seen["today"]
    if width == 390:
        # The next month peeks in, its first column in the fade (2rem); the month shown is never faded.
        assert start["fades"] == [0, 32], start
        assert start["next"] < start["rowRight"], start
        assert start["rowRight"] - 32 <= start["nextColumn"] < start["rowRight"], start
        assert start["monthRight"] <= start["rowRight"] - 32, start
    else:
        # At 320 nothing peeks in, so nothing fades.
        assert start["fades"] == [0, 0], start
        assert start["next"] >= start["rowRight"], start
    # At the end «Next» is aria-disabled: no fade on the right; the left fades over the month
    # before where it peeks in.
    assert end["next"] == "true" and end["back"] is None
    assert end["fades"] == ([32, 0] if width == 390 else [0, 0]), end
