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
    return links[links.index("/static/signups/site.css") + 1]


def test_lines_css_comes_right_after_site_css_on_every_themed_page(client):
    session = make_session(title=LONG)
    for url in ("/", f"/s/{session.public_id}/", "/my/"):
        html = page(client, url)
        assert html.count("/static/signups/lines.css") == 1, url
        assert links_after_site_css(html) == "/static/signups/lines.css", url
    missing = client.get("/s/nothing-here/", **EN)
    assert missing.status_code == 404
    assert links_after_site_css(missing.content.decode()) == "/static/signups/lines.css"


def test_the_500_page_has_no_lines_css():
    from django.template.loader import get_template

    assert "lines.css" not in get_template("500.html").render()

