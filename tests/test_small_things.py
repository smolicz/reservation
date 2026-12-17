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
