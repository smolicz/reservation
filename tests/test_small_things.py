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


def test_cards_css_may_grow_to_3800_bytes():
    assert len(CARDS_CSS.read_bytes()) <= 3800  # Ruling 3654b: the chosen card's outline (3601: 3700)


def test_a_chosen_card_is_outlined_and_its_item_is_not():
    """Ruling 3654b: the item spans two rows (3601), so the overview's outline goes on the card."""
    css = CARDS_CSS.read_text(encoding="utf-8")
    assert "ul.session-cards > li:target { outline: 0; }" in css  # outweighs month.css, which comes later
    assert (".session-cards > :target > a { outline: 3px solid var(--accent-edge); outline-offset: 3px; }"
            in css)
    month = (STATIC / "month.css").read_text(encoding="utf-8")
    assert (".session-list > li:target, .spotlight-card:target { outline: 3px solid var(--accent-edge); "
            "outline-offset: 3px;") in month  # the list's rows keep theirs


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


# What the day's link outlines: every element with an outline, the item and its card.
OUTLINED = """() => {
  const item = document.querySelector(":target");
  const card = item.querySelector(".session-card");
  const drawn = (el) => getComputedStyle(el).outlineStyle !== "none" && parseFloat(getComputedStyle(el).outlineWidth) > 0;
  return {
    id: item.id,
    item: item.getBoundingClientRect().height,
    card: card.getBoundingClientRect().height,
    outlined: [...document.querySelectorAll("*")].filter(drawn).map((el) => {
      const style = getComputedStyle(el);
      return {card: el === card, item: el === item, height: el.getBoundingClientRect().height,
              outline: [style.outlineWidth, style.outlineStyle, style.outlineColor, style.outlineOffset].join(" ")};
    }),
  };
}"""


@needs_chromium
def test_at_1280_a_chosen_card_in_a_row_with_a_series_is_outlined_round_the_card(client, in_march_2030):
    """Ruling 3654b: the overview's outline hugs the card, not its item with the chips' row below."""
    set_appearance(layout="cards", pattern="dots", month_overview=True)
    lantern = make_session(title="Lantern evening", place="Hall", starts_at=at(3, 4))
    make_picture(lantern)
    make_session(title="Singing for families", place="Community hall, room 2", starts_at=at(3, 5))
    series = [make_session(title="Forest afternoon", place="Forest hut", starts_at=at(3, 6) + timedelta(weeks=n))
              for n in range(10)]
    make_picture(series[0])
    cards = site(client, ["/"])
    set_appearance(layout="list")
    rows = site(client, ["/"])
    chosen = [lantern, series[0]]
    visits = [{"site": "cards", "url": f"/#s-{session.public_id}", "width": 1280, "measure": OUTLINED}
              for session in chosen]
    visits.append({"site": "list", "url": f"/#s-{lantern.public_id}", "width": 1280, "measure": OUTLINED})
    *on_cards, on_rows = in_chromium({"cards": cards, "list": rows}, visits)
    for session, seen in zip(chosen, on_cards):
        assert seen["id"] == f"s-{session.public_id}", seen
        assert seen["item"] > seen["card"] + 40, seen  # the chips' row is part of the item
        (outlined,) = seen["outlined"]
        assert outlined["card"] and abs(outlined["height"] - seen["card"]) <= 1, seen
    # The list's rows keep the outline on the row, with the same width, colour and offset.
    (row,) = on_rows["outlined"]
    assert row["item"] and row["outline"] == outlined["outline"], (row, outlined)
    assert outlined["outline"].startswith("3px solid rgb(") and outlined["outline"].endswith(" 3px"), outlined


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


# ---- 3 and 5. The email on a phone (Ruling 3603); lines that break well (Ruling 3605) ----

NB = "\u00a0"
LONG = "Summer camp – sign-up evening"
ROOM = "Community hall, room 2"
LONG_KEPT = "Summer camp" + NB + "– sign-up evening"
ROOM_KEPT = "Community hall, room" + NB + "2"


def nobreak(value):
    from signups.templatetags.typography import nobreak

    return nobreak(value)


@pytest.mark.parametrize("text, kept", [
    ("Sommerlager – Anmeldung", "Sommerlager" + NB + "– Anmeldung"),  # en dash
    ("Sommerlager — Anmeldung", "Sommerlager" + NB + "— Anmeldung"),  # em dash
    ("Sommerlager - Anmeldung", "Sommerlager" + NB + "- Anmeldung"),  # a typed hyphen
    ("Kirchgemeindehaus, Saal 2", "Kirchgemeindehaus, Saal" + NB + "2"),
    ("Raum 12, 1. Stock", "Raum" + NB + "12, 1. Stock"),
    ("Gebäude 123.", "Gebäude" + NB + "123."),
    ("Kurs 3 – Teil 2", "Kurs" + NB + "3" + NB + "– Teil" + NB + "2"),
    ("Fest 2026", "Fest 2026"),  # a year is not a short number
    ("Saal 2a", "Saal 2a"),
    ("Eltern-Kind-Turnen", "Eltern-Kind-Turnen"),  # a hyphen inside a word
    ("Sommer -Fest", "Sommer -Fest"),
    ("Tag 1 2", "Tag" + NB + "1 2"),  # only after a word
    ("", ""),
])
def test_nobreak_keeps_a_dash_and_a_short_number_with_the_word_before(text, kept):
    assert nobreak(text) == kept


def test_nobreak_escapes_what_it_is_given_and_marks_it_safe():
    from django.utils.safestring import SafeData, mark_safe

    out = nobreak('<b>"Saal 2" & Raum 3</b>')
    assert isinstance(out, SafeData)
    assert out == "&lt;b&gt;&quot;Saal" + NB + "2&quot; &amp; Raum" + NB + "3&lt;/b&gt;"
    assert nobreak("Tom's & Jerry's – 'x'") == "Tom&#x27;s &amp; Jerry&#x27;s" + NB + "– &#x27;x&#x27;"
    # Already safe: not escaped again.
    assert nobreak(mark_safe("<i>A</i> – B")) == "<i>A</i>" + NB + "– B"


def page(client, url, headers=EN):
    response = client.get(url, **headers)
    assert response.status_code == 200, url
    return response.content.decode()


def title_tag(html):
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1)


def test_titles_and_places_keep_together_on_the_home_page(client):
    set_appearance(layout="cards")
    make_session(title="Lantern evening", starts_at=timezone.now() + timedelta(days=1))
    make_session(title=LONG, place=ROOM, spotlight=True, starts_at=timezone.now() + timedelta(days=2))
    html = page(client, "/")
    assert f"<strong>{LONG_KEPT}</strong>" in html  # the card
    assert f'id="spotlight-title" href=' in html and f">{LONG_KEPT}</a>" in html  # the spotlight
    assert html.count(f"<span>{ROOM_KEPT}</span>") == 2  # the card's place and the spotlight's
    assert LONG not in html.replace(LONG_KEPT, "") and ROOM not in html.replace(ROOM_KEPT, "")


def test_titles_and_places_keep_together_on_the_session_pages(client):
    from tests.factories import make_signup

    session = make_session(title=LONG, place=ROOM)
    make_session(title="Kurs 3 – Teil 2", place="Raum 12", starts_at=timezone.now() + timedelta(days=9))
    html = page(client, f"/s/{session.public_id}/")
    assert f"<h1>{LONG_KEPT}</h1>" in html
    assert f"<span>{ROOM_KEPT} <a class=\"map-link\"" in html  # the facts
    assert "Kurs" + NB + "3" + NB + "– Teil" + NB + "2" in html  # «More sessions»
    # Never in the page's title, its link preview or the text it shares.
    assert NB not in title_tag(html)
    assert f'data-title="{LONG}"' in html and NB not in re.search(r'data-text="([^"]*)"', html).group(1)
    assert NB not in "".join(re.findall(r'<meta [^>]*content="([^"]*)"', html))
    ics = client.get(f"/s/{session.public_id}/calendar.ics").content.decode()
    assert NB not in ics and LONG in ics
    sent = page(client, f"/s/{session.public_id}/sent/")
    assert f">{LONG_KEPT}</a></p>" in sent and NB not in title_tag(sent)
    signup = make_signup(session)
    for name in ("confirm", "manage"):
        shown = page(client, f"/{name[0]}/{signup.token}/")
        assert f'<p class="title"><a href="/s/{session.public_id}/">{LONG_KEPT}</a></p>' in shown, name
        assert NB not in title_tag(shown), name


def test_the_question_before_deregistering_keeps_the_title_together(client):
    from tests.factories import make_signup

    signup = make_signup(make_session(title=LONG, place=ROOM))
    html = client.post(f"/m/{signup.token}/", {"action": "cancel"}, **EN).content.decode()
    assert f"“{LONG_KEPT}”?</h2>" in html


def email_signup(**values):
    from tests.test_email_html import fixed_signup

    signup = fixed_signup(**values)
    signup.session.title, signup.session.place = LONG, ROOM
    signup.session.save()
    return signup


@pytest.fixture
def english(settings):
    """As tests/test_email_html.py's: the golden emails' settings."""
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


def test_the_html_email_keeps_titles_and_places_together_the_text_does_not(english):
    from signups import messages

    signup = email_signup()
    message = messages.build_message(messages.CONFIRM, signup)
    assert LONG_KEPT in message.html and ROOM_KEPT in message.html
    # Shown: the card's title and place, the footer's line; not the hidden preview line (as the subject).
    shown = re.sub(r'<div style="display:none;.*?</div>', "", message.html.split("<body", 1)[1], flags=re.S)
    assert LONG not in shown.replace(LONG_KEPT, "") and ROOM not in shown.replace(ROOM_KEPT, "")
    assert f"sign up for {LONG_KEPT}." in shown
    assert NB not in message.subject and LONG in message.body and ROOM in message.body
    assert NB + "–" not in message.body and "room" + NB not in message.body
    note = messages.build_message(messages.NOTE, signup, note="Bring shoes.")
    assert f"«{LONG_KEPT}»:" in note.html


def facts_table(html):
    """The facts' inner table of a confirmation email."""
    return re.search(r'<table role="presentation"[^>]*>\s*<tr><td style="padding:6px 0 0;.*?</table>', html, re.S).group(0)


def test_each_fact_is_a_label_row_above_a_value_row(english):
    from signups import messages

    html = messages.build_message(messages.CONFIRM, email_signup()).html
    assert "<style" not in html  # a mail may not carry a style sheet: no media query
    table = facts_table(html)
    assert "white-space:nowrap" not in table
    rows = re.findall(r"<tr><td style=\"([^\"]*)\">(.*?)</td></tr>", table, re.S)
    labels = [text for style, text in rows if "padding:6px 0 0;" in style]
    assert labels == ["When", "Where", "Admission fee", "Your sign-up"]
    for (label_style, _label), (value_style, _value) in zip(rows[::2], rows[1::2]):
        assert "padding:6px 0 0;" in label_style and "font-size:14px;" in label_style
        assert "padding:0 0 6px;" in value_style and "font-size:16px;" in value_style
    assert len(rows) == 8
    assert rows[-1][1] == "1 adult ·" + NB + "2 children"


@pytest.mark.parametrize("kind", ["confirm", "moved_up", "reminder"])
def test_the_counts_read_as_on_the_site_in_both_parts(english, kind):
    from signups import messages

    message = messages.build_message(kind, email_signup(adults=2, children=1))
    assert "2 adults ·" + NB + "1 child" in message.html
    assert "\nYour sign-up: 2 adults ·" + NB + "1 child\n" in message.body
    assert "Adults:" not in message.body and "Adults:" not in message.html


def test_the_my_signups_email_has_the_same_rows():
    from signups import messages
    from tests.factories import make_signup

    signup = make_signup(make_session(title=LONG, place=ROOM), adults=1, children=2)
    html = messages.build_my_signups([signup], 0, "en").html
    assert "<style" not in html and "white-space:nowrap" not in html
    assert LONG_KEPT in html and ROOM_KEPT in html
    labels = re.findall(r'<tr><td style="padding:6px 0 0;[^"]*">([^<]*)</td></tr>', html)
    assert labels == ["When", "Where", "Name", "Your sign-up"]


def test_the_german_email_counts_in_words(settings):
    from signups import messages
    from django.utils import translation
    from tests.test_email_html import fixed_signup

    settings.LANGUAGE_CODE = "de"
    with translation.override("de"):
        message = messages.build_message(messages.CONFIRM, fixed_signup(adults=2, children=1))
    assert "2 Erwachsene ·" + NB + "1 Kind" in message.html
    assert "2 Erwachsene ·" + NB + "1 Kind\n" in message.body


LINES_CSS = STATIC / "lines.css"
LINES_RULE = ("h1, h2, h3, .session-text strong, .spotlight-title, .title "
              "{ -webkit-hyphens: manual; hyphens: manual; text-wrap: balance; }")


def test_lines_css_balances_titles_without_hyphens():
    css = LINES_CSS.read_text(encoding="utf-8")
    assert LINES_RULE in css
    assert len(LINES_CSS.read_bytes()) <= 300


def links_after_site_css(html):
    head = html[:html.index("</head>")]
    links = re.findall(r'<link rel="stylesheet" href="([^"]+)"', head)
    return links[links.index("/static/signups/site.css") + 1:][:2]


# Right after site.css and round 80's status.css, which comes with it (Ruling 3653a).
AFTER_SITE_CSS = ["/static/signups/status.css", "/static/signups/lines.css"]


def test_lines_css_comes_right_after_site_css_and_status_css_on_every_themed_page(client):
    session = make_session(title=LONG)
    for url in ("/", f"/s/{session.public_id}/", "/my/"):
        html = page(client, url)
        assert html.count("/static/signups/lines.css") == 1, url
        assert links_after_site_css(html) == AFTER_SITE_CSS, url
    missing = client.get("/s/nothing-here/", **EN)
    assert missing.status_code == 404
    assert links_after_site_css(missing.content.decode()) == AFTER_SITE_CSS


def test_the_500_page_has_no_lines_css():
    from django.template.loader import get_template

    assert "lines.css" not in get_template("500.html").render()


# ---- 4. An error goes when it is fixed (Ruling 3604) ----

import json  # noqa: E402
import subprocess  # noqa: E402

from tests.test_mail_hint import needs_node  # noqa: E402

ERRORS_JS = STATIC / "errors.js"
ERRORS_TAG = '<script src="/static/signups/errors.js" defer></script>'

# A stand-in page: the fields of a failed sign-up as Django writes them, each error list with
# its id, the people's shared message in #people-error, and the summary at the top.
ERROR_PAGE = r"""
const listeners = {}, removed = [];
function element(id, attributes = {}) {
  return {
    id, attributes,
    getAttribute: (name) => name in attributes ? attributes[name] : null,
    setAttribute: (name, value) => { attributes[name] = String(value); },
    removeAttribute: (name) => { delete attributes[name]; },
    hasAttribute: (name) => name in attributes,
    remove() { removed.push(id); delete page[id]; },
  };
}
const page = {};
for (const [id, attributes] of Object.entries({
  id_name: {"aria-invalid": "true", "aria-describedby": "id_name_error"},
  id_email: {"aria-invalid": "true", "aria-describedby": "id_email_error email-help mail-hint"},
  id_adults: {"data-stepper": "", "aria-describedby": "people-error"},
  id_children: {"data-stepper": ""},
  id_answer: {},
  id_name_error: {}, id_email_error: {}, "people-error": {}, "error-summary": {},
})) page[id] = element(id, attributes);
global.document = {
  addEventListener: (type, fn) => { (listeners[type] = listeners[type] || []).push(fn); },
  getElementById: (id) => page[id] || null,
  querySelectorAll: (selector) => {
    if (selector !== "[data-stepper]") throw new Error("selector " + selector);
    return [page.id_adults, page.id_children].filter(Boolean);
  },
};
require(process.argv[1]);
const input = (id) => (listeners.input || []).forEach((fn) => fn({type: "input", target: page[id] || element(id)}));
const state = () => ({removed: removed.slice(), fields: Object.fromEntries(
  ["id_name", "id_email", "id_adults", "id_children"].map((id) => [id, page[id].attributes]))});
const result = (function () { SCENARIO })();
console.log(JSON.stringify(result));
"""


def on_error_page(scenario):
    out = subprocess.run(["node", "-e", ERROR_PAGE.replace("SCENARIO", scenario), str(ERRORS_JS)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


@needs_node
def test_typing_in_a_field_takes_only_its_own_error_away():
    seen = on_error_page('input("id_name"); return state();')
    assert seen["removed"] == ["id_name_error"]
    assert seen["fields"]["id_name"] == {}  # no aria-invalid, no description left
    assert seen["fields"]["id_email"]["aria-invalid"] == "true"
    assert seen["fields"]["id_adults"]["aria-describedby"] == "people-error"


@needs_node
def test_the_email_keeps_its_help_and_hint_in_its_description():
    seen = on_error_page('input("id_email"); input("id_email"); return state();')
    assert seen["removed"] == ["id_email_error"]
    assert seen["fields"]["id_email"] == {"aria-describedby": "email-help mail-hint"}


@needs_node
@pytest.mark.parametrize("number", ["id_adults", "id_children"])
def test_either_number_takes_the_peoples_shared_message_away(number):
    seen = on_error_page(f'input("{number}"); input("id_children"); return state();')
    assert seen["removed"] == ["people-error"]
    assert seen["fields"]["id_adults"] == {"data-stepper": ""}
    assert seen["fields"]["id_children"] == {"data-stepper": ""}
    assert seen["fields"]["id_name"]["aria-invalid"] == "true"


@needs_node
def test_a_field_without_an_error_and_the_summary_are_left_alone():
    seen = on_error_page('input("id_answer"); input("elsewhere"); return state();')
    assert seen["removed"] == []
    assert "error-summary" not in on_error_page('input("id_name"); input("id_email"); input("id_adults"); '
                                                'return state();')["removed"]


def test_errors_js_is_small_holds_no_words_and_listens_once():
    js = ERRORS_JS.read_text(encoding="utf-8")
    assert len(ERRORS_JS.read_bytes()) <= 1000
    code = re.sub(r"//[^\n]*", "", js)
    assert set(re.findall(r'"([^"]*)"', code)) <= {
        "use strict", "input", "aria-invalid", "true", "aria-describedby", "_error", " ", "", "data-stepper",
        "people-error", "[data-stepper]"}
    assert code.count("addEventListener") == 1 and "document.addEventListener(\"input\"" in code
    assert "innerHTML" not in code and "error-summary" not in code


def failed_signup(client, session, headers=EN, **changes):
    data = {"name": "", "email": "abc", "adults": "0", "children": "0", "website": "", **changes}
    response = client.post(f"/s/{session.public_id}/", data, **headers)
    assert response.status_code == 200
    return response.content.decode()


def head_of(html):
    return html[:html.index("</head>")]


def test_errors_js_loads_where_a_form_can_come_back_with_errors(client):
    from signups.models import Signup
    from tests.factories import make_signup

    open_session = make_session()
    html = head_of(failed_signup(client, open_session))
    assert html.count(ERRORS_TAG) == 1
    assert html.index("/static/signups/steppers.js") < html.index(ERRORS_TAG)
    full = make_session(max_people=1)
    make_signup(full, adults=1, children=0)
    assert head_of(failed_signup(client, full)).count(ERRORS_TAG) == 1
    manage = head_of(page(client, f"/m/{make_signup(open_session).token}/"))
    assert manage.count(ERRORS_TAG) == 1
    assert head_of(page(client, "/my/")).count(ERRORS_TAG) == 1
    # Not where nothing can be sent: a session over, a sign-up of one.
    over = make_session(starts_at=timezone.now() - timedelta(days=2))
    assert ERRORS_TAG not in page(client, f"/s/{over.public_id}/")
    gone = make_signup(over, status=Signup.Status.CONFIRMED)
    assert ERRORS_TAG not in page(client, f"/m/{gone.token}/")


def test_an_address_that_is_not_valid_gets_the_forms_own_sentence(client):
    from signups.forms import MySignupsForm, SignupForm

    for form in (SignupForm(), MySignupsForm()):
        assert str(form.fields["email"].error_messages["invalid"]) == "Enter a valid email address."
    assert "Enter a valid email address." in failed_signup(client, make_session())
    source = (ROOT / "signups/forms.py").read_text(encoding="utf-8")
    assert source.count('INVALID_EMAIL = _("Enter a valid email address.")') == 1
    assert source.count('"invalid": INVALID_EMAIL}') == 2


ERRORS_IN_THE_FORM = """async () => {
  const state = () => ({
    errors: [...document.querySelectorAll("form .errorlist")].map((list) => list.id || list.parentNode.id
      || (list.closest(".error-summary") ? "summary" : "?")),
    invalid: [...document.querySelectorAll("[aria-invalid]")].map((field) => field.id),
    name: document.getElementById("id_name").getAttribute("aria-describedby"),
    email: document.getElementById("id_email").getAttribute("aria-describedby"),
    adults: document.getElementById("id_adults").getAttribute("aria-describedby"),
  });
  const before = state();
  const name = document.getElementById("id_name");
  name.focus();
  name.value = "A";
  name.dispatchEvent(new Event("input", {bubbles: true}));
  const typed = state();
  document.querySelector('[aria-controls="id_children"]:last-of-type').click();
  const stepped = state();
  return {before, typed, stepped};
}"""


@needs_chromium
def test_in_the_browser_typing_in_the_name_clears_only_the_names_error(client):
    import base64

    session = make_session()
    url = f"/s/{session.public_id}/"
    files = site(client, [url], DE)
    # The page as it comes back after the failed post.
    files[url] = {"body": base64.b64encode(failed_signup(client, session, DE).encode()).decode(),
                  "type": "text/html; charset=utf-8"}
    (seen,) = in_chromium({"de": files}, [{"site": "de", "url": url, "width": 390, "measure": ERRORS_IN_THE_FORM}])
    before, typed, stepped = seen["before"], seen["typed"], seen["stepped"]
    assert before["errors"] == ["summary", "id_name_error", "id_email_error", "people-error"], before
    assert before["invalid"] == ["id_name", "id_email"] and before["adults"] == "people-error"
    assert typed["errors"] == ["summary", "id_email_error", "people-error"], typed
    assert typed["invalid"] == ["id_email"] and typed["name"] is None
    assert typed["email"] == "id_email_error email-help mail-hint"
    assert stepped["errors"] == ["summary", "id_email_error"], stepped
    assert stepped["adults"] is None


# Ruling 3654a: after a failed post the hint «Did you mean …?» shows at once (Ruling 616);
# taking it changes the field as typing would, so the address's error goes with it.
TAKE_THE_HINT = """async () => {
  const field = document.getElementById("id_email");
  const state = () => ({
    value: field.value,
    message: document.getElementById("id_email_error") !== null,
    invalid: field.getAttribute("aria-invalid"),
    described: field.getAttribute("aria-describedby"),
  });
  const before = state();
  const hint = document.querySelector("#mail-hint button");
  if (!hint) return {before, hint: null, after: null};
  const words = hint.textContent;
  hint.click();
  return {before, hint: words, after: state()};
}"""


@needs_chromium
def test_taking_the_address_hint_takes_the_addresses_error_away(client):
    import base64

    session = make_session()
    url = f"/s/{session.public_id}/"
    typo = "anna@gmail..com"
    failed = {url: failed_signup(client, session, name="Anna", email=typo, adults="1"),
              "/my/": client.post("/my/", {"email": typo, "website": ""}, **EN).content.decode()}
    sites, visits = {}, []
    for address, html in failed.items():
        files = site(client, [address])
        # The page as it comes back after the failed post.
        files[address] = {"body": base64.b64encode(html.encode()).decode(), "type": "text/html; charset=utf-8"}
        sites[address] = files
        visits.append({"site": address, "url": address, "width": 390, "measure": TAKE_THE_HINT})
    for address, seen in zip(failed, in_chromium(sites, visits)):
        before, after = seen["before"], seen["after"]
        assert seen["hint"] == "anna@gmail.com?", (address, seen)
        assert before["value"] == typo and before["message"] and before["invalid"] == "true", (address, before)
        assert "id_email_error" in before["described"].split(), (address, before)
        assert after["value"] == "anna@gmail.com", (address, after)
        assert not after["message"] and after["invalid"] != "true", (address, after)
        assert "id_email_error" not in (after["described"] or "").split(), (address, after)


# ---- 6. The 500 page's link colour (Ruling 3606) ----


def test_the_500_page_links_in_its_own_ink():
    """It has no club, so no club colour: its links are its text colour."""
    from django.template.loader import get_template

    style = re.search(r"<style>(.*?)</style>", get_template("500.html").render(), re.S).group(1)
    tokens = dict(re.findall(r"(--[\w-]+):([^;]+);", style))
    assert tokens["--link"] == tokens["--text"] == "#1b2327"
    assert tokens["--accent"] == "#1f6f5c"  # the button colour stays


# ---- 7. Home-screen icons from a wide logo (Ruling 3607) ----


def test_a_logo_wider_than_two_to_one_gives_the_letter_and_the_icons_are_drawn_again():
    from theming import icons, logo

    assert logo.MAX_LOGO_ASPECT == 2
    assert icons.ICONS_REVISION == 2  # was 1: a phone fetches the icons again


# ---- 8. A plain welcome beside the picture (Ruling 3608) ----

COVER_CSS = STATIC / "cover.css"
PLAIN_FLOOR = "  .welcome-beside > p ~ .cover { min-height: calc((100cqi + 1.25rem) * .28); }"


def test_beside_a_plain_welcome_the_picture_may_be_as_low_as_16_9():
    css = COVER_CSS.read_text(encoding="utf-8")
    wide = block(css, "@media screen and (min-width: 48rem) {")
    assert css.count(PLAIN_FLOOR) == 1 and PLAIN_FLOOR in wide
    # After Ruling 2070's 4 / 3, which a headline welcome and a logo alone keep.
    assert wide.index("min-height: calc((100cqi + 1.25rem) * .375)") < wide.index(PLAIN_FLOOR)
    assert len(COVER_CSS.read_bytes()) <= 1804  # 1,700, and 104 bytes for the large picture's floor (Ruling 4861c)


def welcome_section(client):
    html = client.get("/", **EN).content.decode()
    return re.search(r'<section class="card welcome welcome-beside".*?</section>', html, re.S).group(0)


def test_only_a_plain_welcome_puts_its_paragraph_right_in_the_card(client):
    from tests.test_cover_style import with_cover

    with_cover(cover_style="beside", welcome_text="Hello families")
    assert re.search(r'welcome-beside"[^>]*>\s*<p>Hello families</p>\s*<div class="cover cover-beside',
                     welcome_section(client))
    with_cover(cover_style="beside", welcome_text="Hello\nfamilies", welcome_style="headline")
    section = welcome_section(client)
    assert '<div class="welcome-words"><p class="welcome-lead">Hello</p>' in section
    assert not re.search(r'welcome-beside"[^>]*>\s*<p', section)


BESIDE = """() => {
  const cover = document.querySelector(".welcome-beside .cover").getBoundingClientRect();
  return {width: cover.width, height: cover.height,
          card: document.querySelector(".welcome-beside").getBoundingClientRect().height};
}"""


@needs_chromium
def test_at_1280_a_short_plain_welcome_is_16_9_and_a_headline_keeps_4_3(client, in_march_2030):
    from tests.test_cover_style import with_cover

    for day in (4, 5, 6):  # picture cards: the page 64rem wide
        make_session(title="Forest afternoon", place="Forest hut", starts_at=at(3, day))
    with_cover(cover_style="beside", layout="cards", welcome_text="Welcome to the club!")  # the wide card
    plain = site(client, ["/"])
    with_cover(cover_style="beside", layout="cards", welcome_text="Welcome\nto the club!", welcome_style="headline")
    headline = site(client, ["/"])
    found = in_chromium({"plain": plain, "headline": headline},
                        [{"site": name, "url": "/", "width": 1280, "measure": BESIDE} for name in ("plain", "headline")])
    (plain, headline) = found
    assert abs(plain["width"] / plain["height"] - 16 / 9) <= 16 / 9 * .02, plain
    assert abs(headline["width"] / headline["height"] - 4 / 3) <= 4 / 3 * .02, headline
    assert headline["card"] - plain["card"] >= 60, found  # was the same 4 / 3 card
