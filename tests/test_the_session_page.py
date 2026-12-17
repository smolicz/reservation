"""Round 79, the session page, the way families read it (Rulings 3401-3404; the builder check's
3421-3425 bind where they differ; the builder's own 3450a-).

docs/superpowers/specs/2026-12-17-the-session-page-design.md
"""
import base64
import json
import re
import subprocess
from pathlib import Path

import pytest
from django.urls import reverse

from tests.factories import make_picture, make_session
from tests.test_appearance_admin import set_appearance
from tests.test_organisers_pages_tidy import VISIT, in_chromium, needs_chromium, site
from tests.test_within_reach import a_session, every_state, page

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "signups/static/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LONG = "\n\n".join(["Bring boots, a snack and something to drink; we walk to the hut and back."] * 30)


def head_of(html):
    return html[:html.index("</head>")]


def comments_out(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def media_block(css, query):
    """The whole ``@media query { ... }`` block of ``css``."""
    start = css.index(f"@media {query} {{")
    depth = 0
    for at in range(start, len(css)):
        depth += {"{": 1, "}": -1}.get(css[at], 0)
        if depth == 0 and css[at] == "}":
            return css[start:at + 1]
    raise AssertionError(query)


def declarations(css, selector):
    found = re.search(r"(?:^|[{}\n])\s*" + re.escape(selector) + r" \{([^{}]*)\}", css)
    assert found, selector
    return " ".join(found.group(1).split())


# --- task 1: two columns on a computer (Rulings 3401, 3421) ---------------------------------

COLUMNS_CSS = STATIC / "session-columns.css"
COLUMNS = '<link rel="stylesheet" href="/static/signups/session-columns.css">'
WIDE = "screen and (min-width: 60rem)"


def columns_css():
    return COLUMNS_CSS.read_text(encoding="utf-8")


def test_the_columns_sheet_stays_within_2100_bytes():
    # Ruling 4561c (2000 by 3452s, 1600 by 3452b, 900 by 3421)
    assert len(COLUMNS_CSS.read_bytes()) <= 2100


def test_every_rule_of_the_columns_sheet_is_for_a_wide_screen():
    """From 60rem, on a screen only: paper and anything narrower keep the one column."""
    css = comments_out(columns_css()).strip()
    assert css == media_block(css, WIDE)


def test_the_page_takes_the_wide_column_and_a_grid_only_with_a_sign_up_card():
    wide = media_block(columns_css(), WIDE)
    assert declarations(wide, "body:has(main > #signup)") == "--col: 64rem;"
    grid = declarations(wide, "main:has(> #signup)")
    for declaration in ("display: grid;", "grid-template-columns: minmax(0, 1fr) 22rem;",
                        "grid-template-rows: repeat(9, auto) 1fr;", "column-gap: 2rem;"):
        assert declaration in grid
    assert declarations(wide, "main:has(> #signup) > *") == "grid-column: 1;"


def test_the_card_stays_in_view_and_never_grows_taller_than_the_window():
    card = declarations(media_block(columns_css(), WIDE), "main:has(> #signup) > #signup")
    for declaration in ("grid-column: 2;", "grid-row: 1 / -1;", "align-self: start;", "position: sticky;",
                        "top: 1rem;", "scroll-margin-top: 1rem;", "overflow-y: auto;"):
        assert declaration in card
    # The small viewport's height where it is known, the classic one before it.
    assert "max-block-size: calc(100vh - 2rem); max-block-size: calc(100dvh - 2rem);" in card


@pytest.mark.parametrize("state", ["open", "full", "unlimited"])
def test_the_sheet_is_linked_once_after_site_css_with_a_sign_up_card(client, state):
    html = page(client, every_state()[state])
    head = head_of(html)
    assert head.count(COLUMNS) == 1 and html.count("session-columns") == 1
    assert head.index('href="/static/signups/site.css"') < head.index('href="/static/signups/status.css"') \
        < head.index(COLUMNS)
    assert '<section class="card" id="signup"' in html


@pytest.mark.parametrize("state", ["closed", "over", "cancelled"])
def test_a_page_without_a_card_keeps_its_one_column(client, state):
    html = page(client, every_state()[state])
    assert "session-columns" not in html and 'id="signup"' not in html


def test_the_editors_preview_links_the_sheet(admin_client):
    from tests.test_preview_home import get as get_preview

    html = get_preview(admin_client, mode="light", page="session")
    assert head_of(html).count(COLUMNS) == 1 and 'id="signup"' in html


def test_no_other_families_page_links_the_sheet(client):
    session = a_session()
    for url in ("/", reverse("privacy"), reverse("my_signups"), reverse("signup_sent", args=[session.public_id])):
        response = client.get(url, **EN)
        assert response.status_code == 200 and "session-columns" not in response.content.decode(), url


def test_the_card_keeps_its_place_in_the_markup(client):
    """No wrapper: the wrapper above the form, the card and the rule follow each other, and
    «More sessions» stays last (Rulings 501, 3421, 3425)."""
    session = a_session()
    a_session(title="Singing", place="Music room")
    html = page(client, session)
    main = re.search(r"<main[^>]*>(.*)</main>", html, re.S).group(1)
    assert re.search(r'</a>\s*</div>\s*<section class="card" id="signup"', main)
    assert re.search(r"</section>\s*<p class=\"rule\">", main)
    assert main.rstrip().endswith("</section>") and main.rindex('class="more-sessions"') > main.index('id="signup"')


# What Chromium draws: each box from the page's top, and whether the page scrolls sideways.
BOXES = r"""async () => {
  const box = (selector) => {
    const found = document.querySelector(selector);
    if (!found) return null;
    const { x, y, width, height } = found.getBoundingClientRect();
    return { x, y: y + scrollY, width, height, right: x + width };
  };
  const root = document.documentElement;
  const card = document.getElementById("signup");
  const seen = {
    brand: box(".brand"), h1: box("h1"), before: box(".before-signup"), card: box("#signup"),
    rule: box(".rule"), more: box(".more-sessions"), hero: box(".session-hero"),
    sideways: root.scrollWidth > root.clientWidth, clientWidth: root.clientWidth,
    cardScrolls: card ? card.scrollHeight > card.clientHeight : null,
    columns: getComputedStyle(document.querySelector("main")).gridTemplateColumns,
  };
  if (card) {
    scrollTo(0, Math.min(1200, root.scrollHeight - innerHeight));
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    seen.scrolled = scrollY;
    seen.cardTopWhenScrolled = card.getBoundingClientRect().top;
    seen.cardBottomWhenScrolled = card.getBoundingClientRect().bottom;
  }
  return seen;
}"""


def a_long_page(**extra):
    session = a_session(description=LONG, **extra)
    for n in range(3):
        a_session(title=f"Other {n}", place="Elsewhere")
    return session


@needs_chromium
def test_from_60rem_the_card_stands_beside_the_details_and_stays_in_view(client):
    session = a_long_page()
    make_picture(session)
    url = reverse("session_detail", args=[session.public_id])
    visits = [{"site": "en", "url": url, "width": width, "measure": BOXES} for width in (959, 960, 1280, 1440)]
    narrow, *wide = in_chromium({"en": site(client, [url])}, visits)
    # 959 px: one column, the card under the details, as before.
    assert narrow["card"]["y"] > narrow["before"]["y"] + narrow["before"]["height"] - 1
    assert abs(narrow["card"]["x"] - narrow["h1"]["x"]) < 1 and not narrow["sideways"]
    for visit, seen in zip(visits[1:], wide):
        width = visit["width"]
        assert not seen["sideways"], width
        # The details on the left, the card on the right, beside the picture and the title.
        assert seen["card"]["x"] >= seen["h1"]["right"] - 1 and seen["card"]["y"] < seen["h1"]["y"], width
        assert abs(seen["card"]["width"] - 22 * 16) < 1, width
        assert seen["before"]["right"] <= seen["card"]["x"] - 31, width  # the 2rem gap
        # Everything else in the left column: the rule and «More sessions» included.
        for part in ("hero", "before", "rule", "more"):
            assert abs(seen[part]["x"] - seen["h1"]["x"]) < 1, (width, part)
        # The page's column is 64rem wide where there is room: the card ends where the column does.
        assert abs(seen["card"]["right"] - (seen["clientWidth"] - seen["h1"]["x"])) < 1, width
        assert seen["card"]["right"] - seen["h1"]["x"] == min(64 * 16, seen["clientWidth"] - 32), width
        # Scrolled far down the details, the card is still in view, 1rem from the top.
        assert seen["scrolled"] > 600 and abs(seen["cardTopWhenScrolled"] - 16) < 1, width


@needs_chromium
def test_a_card_taller_than_the_window_scrolls_inside(client):
    """A failed sign-up with a question, in larger text: the card keeps 1rem above and below
    and scrolls inside; nothing scrolls sideways at 960 px (Ruling 3421)."""
    set_appearance(text_size="larger")
    session = a_long_page(question="Allergies?")
    url = reverse("session_detail", args=[session.public_id])
    data = {"name": "", "email": "nope", "adults": "0", "children": "0", "website": ""}
    failed = client.post(url, data, **EN)
    assert failed.status_code == 200 and "error-summary" in failed.content.decode()
    files = site(client, [url])
    import base64

    files[url] = {"body": base64.b64encode(failed.content).decode(), "type": failed["Content-Type"]}
    visits = [{"site": "en", "url": url + "#signup", "width": width, "measure": BOXES} for width in (960, 1280)]
    for visit, seen in zip(visits, in_chromium({"en": files}, visits)):
        width = visit["width"]
        assert not seen["sideways"], width
        assert seen["cardScrolls"], width
        assert seen["card"]["height"] <= 900 - 2 * 16 * 1.125 + 1, width  # 100dvh - 2rem, larger text
        # The left column still reads (Ruling 3421): 477 px at 960 beside a desktop's 15 px scrollbar.
        assert seen["before"]["width"] >= 470, width


FOCUSED = r"""() => {
  const at = document.activeElement;
  return { id: at.id, summary: at.classList.contains("error-summary"), card: at === document.getElementById("signup") };
}"""


@needs_chromium
def test_after_a_failed_sign_up_focus_is_on_the_summary_at_every_width(client):
    """From 60rem the card scrolls, so the fragment's step focuses the card itself; at load
    focus still goes to the error summary, as on a phone (Rulings 613, 626k, 3450h)."""
    import base64

    session = a_long_page(question="Allergies?")
    url = reverse("session_detail", args=[session.public_id])
    data = {"name": "", "email": "nope", "adults": "1", "children": "0", "website": ""}
    failed = client.post(url, data, **EN)
    assert failed.status_code == 200 and failed.content.decode().count("data-focus") == 1
    files = site(client, [url])
    files[url] = {"body": base64.b64encode(failed.content).decode(), "type": failed["Content-Type"]}
    visits = [{"site": "en", "url": url + "#signup", "width": width, "measure": FOCUSED} for width in (390, 960, 1280)]
    for visit, seen in zip(visits, in_chromium({"en": files}, visits)):
        assert seen["summary"] and not seen["card"], (visit["width"], seen)


# --- task 2: one call to sign up on a phone (Rulings 3402, 3422) ------------------------------

BAR_JS = STATIC / "signup-bar.js"
BAR_SCRIPT = '<script src="/static/signups/signup-bar.js" defer></script>'


def test_the_bars_script_stays_small():
    # Ruling 4661b: 500 before (Ruling 3452a; 450 before that, Ruling 3422), 27 bytes more for the
    # observer's root reaching far above the window (Ruling 4662a) and the rulings' numbers.
    assert len(BAR_JS.read_bytes()) <= 527


def test_the_script_hides_the_bar_once_any_part_of_the_form_is_on_screen_or_above_it():
    """An observer on the form, 16px below the window's edge and far above its top, so a form gone
    past counts as reached, jumped over or scrolled through (Ruling 4661b), that hides the bar
    (visibility, not display), and does nothing without the bar, the form or an observer."""
    js = BAR_JS.read_text(encoding="utf-8")
    assert "IntersectionObserver" in js and 'getElementById("signup")' in js and ".signup-bar" in js
    assert 'rootMargin: "99999px 0px 16px"' in js
    assert 'style.visibility = ' in js and '"hidden"' in js and "display" not in js
    assert '"IntersectionObserver" in window' in js


@pytest.mark.parametrize("state", ["open", "full", "unlimited"])
def test_the_script_is_deferred_and_comes_with_the_bar(client, state):
    html = page(client, every_state()[state])
    head = head_of(html)
    assert head.count(BAR_SCRIPT) == 1 and html.count("signup-bar.js") == 1
    sheet = '<link rel="stylesheet" href="/static/signups/signup-bar.css">'
    assert head.index(sheet) < head.index(BAR_SCRIPT)
    assert html.count('class="button signup-bar"') == 1


@pytest.mark.parametrize("state", ["closed", "over", "cancelled"])
def test_no_script_without_the_bar(client, state):
    assert "signup-bar.js" not in page(client, every_state()[state])


def test_no_script_in_the_editors_preview(admin_client):
    from tests.test_preview_home import get as get_preview

    html = get_preview(admin_client, mode="light", page="session")
    assert "signup-bar" not in html and 'id="signup"' in html


def test_the_bars_sheet_fixes_the_bar_and_stays_small():
    """Round 91 fixes the bar at the screen's foot, so hidden it takes no room (Ruling 4606); the
    sheet's pin (Ruling 3422) became a cap and these declarations (Ruling 4626), and the whole
    sheet, comments squeezed out, is the ruled one (Ruling 4661c)."""
    from tests.test_a_list_that_is_a_list import RULED_BAR, squeezed

    path = STATIC / "signup-bar.css"
    assert squeezed(path.read_text(encoding="utf-8")) == squeezed(RULED_BAR)
    css = comments_out(path.read_text(encoding="utf-8"))
    assert len(path.read_bytes()) <= 1100  # Ruling 4626 (pinned before)
    narrow = media_block(css, "(max-width: 47.99rem)")
    bar = declarations(narrow, ".signup-bar")
    assert "position: fixed;" in bar and "inset: auto max(1rem, (100% - var(--col)) / 2) 0;" in bar
    assert "z-index: 1;" in bar and "width: auto;" in bar and "sticky" not in css and "before-signup" not in css
    assert declarations(narrow, ".site-footer") == "padding-bottom: calc(5rem + env(safe-area-inset-bottom));"


# Scrolled down the page 40px at a time: where the bar and the form are, whether the bar shows.
SCROLLED = r"""async () => {
  const frames = () => new Promise((done) => setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(done)), 30));
  await frames();
  const bar = document.querySelector(".signup-bar"), form = document.getElementById("signup");
  const formTop = () => form.getBoundingClientRect().top + scrollY;
  const at = (y) => ({ y: scrollY, shown: getComputedStyle(bar).visibility === "visible",
    bar: bar.getBoundingClientRect().toJSON(), form: form.getBoundingClientRect().toJSON() });
  const seen = { landing: at(), formTop: formTop(), steps: [], height: innerHeight };
  if (location.hash) return seen;
  const end = document.documentElement.scrollHeight - innerHeight;
  for (let y = 0; y <= end + 40; y += 40) {
    scrollTo(0, y);
    await frames();
    seen.steps.push(at());
  }
  scrollTo(0, 0);
  await frames();
  seen.back = at();
  seen.formTopAfter = formTop();
  return seen;
}"""


@needs_chromium
def test_on_a_phone_the_bar_shows_only_while_the_form_is_below(client):
    """Ruling 4641 (4661b over 4625's «shows again» after the form): the bar shows while the form's
    top is below the window and the observer's 16 px, and nowhere else."""
    session = a_long_page()
    url = reverse("session_detail", args=[session.public_id])
    visits = [{"site": "en", "url": url, "width": 390, "measure": SCROLLED}]
    [seen] = in_chromium({"en": site(client, [url])}, visits)
    height = seen["height"]
    assert seen["landing"]["shown"] and abs(seen["landing"]["bar"]["bottom"] - height) < 1  # at the foot
    states = set()
    for step in seen["steps"]:
        form_below = step["form"]["top"] >= height + 16
        assert step["shown"] is form_below, step
        if step["shown"]:
            assert step["bar"]["bottom"] <= step["form"]["top"] - 16, step  # never just above the form
        states.add((step["shown"], step["form"]["bottom"] < 0))
    # Shown while the form is below, hidden while it is on screen, and still hidden once it has gone
    # past (Ruling 4661b: below the form the bar is no help and covers «More sessions»).
    assert states == {(True, False), (False, False), (False, True)}
    assert seen["back"]["shown"]
    assert seen["formTopAfter"] == seen["formTop"]  # nothing moved: the hidden bar takes no room (Ruling 4606)


@needs_chromium
def test_after_a_failed_sign_up_the_page_lands_on_the_form_without_the_bar(client):
    import base64

    session = a_long_page()
    url = reverse("session_detail", args=[session.public_id])
    data = {"name": "", "email": "nope", "adults": "1", "children": "0", "website": ""}
    failed = client.post(url, data, **EN)
    assert failed.status_code == 200 and BAR_SCRIPT in failed.content.decode()
    files = site(client, [url])
    files[url] = {"body": base64.b64encode(failed.content).decode(), "type": failed["Content-Type"]}
    visits = [{"site": "en", "url": url + "#signup", "width": 390, "measure": SCROLLED}]
    [seen] = in_chromium({"en": files}, visits)
    assert seen["landing"]["form"]["top"] < seen["height"] and not seen["landing"]["shown"]


# --- task 3: four other dates, after the description (Rulings 3403, 3423) ---------------------

DATES_CSS = STATIC / "dates.css"
OTHER_DATES = re.compile(r'<div class="more-dates" id="other-dates">.*?</ul>\s*(?:<details.*?</details>)?\s*</div>', re.S)


@pytest.fixture
def in_2030(monkeypatch, settings):
    """March 2030, the year of the dates below, so their chips name no year (Ruling 2926)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from django.utils import timezone

    settings.TIME_ZONE = "Europe/Zurich"
    monkeypatch.setattr(timezone, "now", lambda: datetime(2030, 3, 1, 8, 0, tzinfo=ZoneInfo("Europe/Zurich")))


def weekly(count, **values):
    from tests.test_dates_on_one_card import weekly as of_a_kind

    return of_a_kind(count, max_people=10, **values)


def test_a_session_page_shows_four_other_dates():
    from signups import dates

    assert dates.PAGE_DATES == 4


def test_the_four_are_the_following_dates_first_then_the_nearest_before(client):
    sessions = weekly(9)
    shown = client.get(reverse("session_detail", args=[sessions[6].public_id]), **EN).context["other_dates"]
    assert [row[0].pk for row in shown] == [s.pk for s in sessions[4:6] + sessions[7:9]]  # Ruling 1950f's order
    shown = client.get(reverse("session_detail", args=[sessions[0].public_id]), **EN).context["other_dates"]
    assert [row[0].pk for row in shown] == [s.pk for s in sessions[1:5]]


@pytest.mark.parametrize("count, disclosure", [(3, None), (5, None), (6, "All 5 dates"), (12, "All 11 dates")])
def test_all_dates_from_five_others_on(client, count, disclosure):
    html = page(client, weekly(count)[0])
    block = OTHER_DATES.search(html).group(0)
    first = re.search(r'<ul class="dates".*?</ul>', block, re.S).group(0)
    assert first.count('class="date-chip"') == min(count - 1, 4)
    if disclosure:
        assert f">{disclosure}</summary>" in block and block.count('class="date-chip"') == 4 + count - 1 + 1
    else:
        assert "<details" not in block


def test_other_dates_follow_the_description_above_the_places(client):
    html = page(client, weekly(5, description="Bring boots.")[1])
    assert re.search(r'<div class="description"><p>Bring boots.</p></div>\n<div class="more-dates" id="other-dates">',
                     html)
    assert html.index('class="add-to-calendar"') < html.index('class="description"') \
        < html.index('id="other-dates"') < html.index('class="capacity"') < html.index('class="button signup-bar"')


def test_without_a_description_they_follow_the_calendar_line(client):
    html = page(client, weekly(5)[1])
    assert 'class="description"' not in html
    assert re.search(r'</p>\n\n<div class="more-dates" id="other-dates">', html)
    assert html.index('class="add-to-calendar"') < html.index('id="other-dates"') < html.index('class="capacity"')


def test_the_two_template_lines_moved_unchanged():
    """The include and its condition moved together, below the description (Ruling 3423)."""
    source = (ROOT / "signups/templates/signups/session_detail.html").read_text(encoding="utf-8")
    moved = ('{% if session.description %}<div class="description">{{ session.description|linebreaks }}</div>'
             '{% endif %}{% if other_dates and not preview_mode %}\n'
             '{% include "signups/_more_dates.html" with rows=other_dates page=True every=all_other_dates %}'
             '{% endif %}\n'
             '{% if state != "cancelled" and state != "over" %}{% include "signups/_capacity.html" %}{% endif %}\n')
    assert source.count(moved) == 1


def test_the_dates_sheet_keeps_a_narrow_row_to_one_line():
    css = DATES_CSS.read_text(encoding="utf-8")
    assert len(DATES_CSS.read_bytes()) <= 2400  # Ruling 4605 (2000 before, Ruling 3423; 1800 before that)
    assert "#other-dates { margin: 0 0 1.25rem; container-type: inline-size; }" in css
    # With «All N dates», the fourth chip waits behind it below 40rem, the third too below 30rem:
    # the widths four and three chips with a year need (Ruling 3452c; 30rem and 20rem before); since
    # round 91 «All N dates» ends the row, and the second waits too below 20rem (Rulings 4605, 4629).
    assert "@container (width < 40rem) { #other-dates:has(details) > ul > :nth-child(4) { display: none; } }" in css
    assert "@container (width < 30rem) { #other-dates:has(details) > ul > :nth-child(3) { display: none; } }" in css
    assert "@container (width < 20rem) { #other-dates:has(details) > ul > :nth-child(2) { display: none; } }" in css


# Where each chip of «Other dates»' own row is drawn, and after opening «All N dates».
ROW = r"""async () => {
  const shown = (list) => [...list.querySelectorAll(":scope > li")].filter((li) => li.getClientRects().length)
    .map((li) => { const { left, top, right } = li.getBoundingClientRect(); return { left, top, right }; });
  const block = document.getElementById("other-dates"), row = block.querySelector(":scope > .dates");
  const label = block.querySelector(".dates-label").getBoundingClientRect();
  const seen = { box: block.clientWidth, row: shown(row), sideways: document.documentElement.scrollWidth > innerWidth };
  const summary = block.querySelector("summary");
  if (summary) {
    seen.summaryTop = summary.getBoundingClientRect().top;
    seen.summaryLeft = summary.getBoundingClientRect().left;
    summary.click();
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    seen.openRow = shown(row);
    seen.all = shown(block.querySelector("details .dates"));
    seen.allTop = block.querySelector("details .dates").getBoundingClientRect().top;
    seen.labelBottom = label.bottom;
    seen.description = document.querySelector(".description").getBoundingClientRect().bottom;
  }
  return seen;
}"""


@needs_chromium
@pytest.mark.parametrize("language", ["en", "de"])
def test_the_other_dates_take_one_row_and_open_the_rest_in_place(client, in_2030, language):
    sessions = weekly(9, description="Bring boots.")
    url = reverse("session_detail", args=[sessions[0].public_id])
    headers = {"HTTP_ACCEPT_LANGUAGE": language}
    visits = [{"site": language, "url": url, "width": width, "measure": ROW} for width in (320, 360, 390, 960, 1280)]
    found = in_chromium({language: site(client, [url], headers)}, visits)
    for visit, seen in zip(visits, found):
        width = visit["width"]
        assert not seen["sideways"], width
        assert len({round(chip["top"]) for chip in seen["row"]}) == 1, (width, seen["row"])  # one row
        # 3452c's steps, and one chip below 20rem since round 91 (Ruling 4629)
        assert len(seen["row"]) == (1 if seen["box"] < 320 else 2 if seen["box"] < 480 else 3 if seen["box"] < 640 else 4), width
        # «All 8 dates» ends that row (Ruling 4605): beside the last chip, not under the row.
        assert seen["row"][-1]["right"] < seen["summaryLeft"] and seen["summaryTop"] < seen["row"][0]["top"] + 44, width
        # Open, «All 8 dates» stands in for the row, under the label, above the description.
        assert seen["openRow"] == [] and len(seen["all"]) == 8, width
        # The summary is a chip of at least 44 px since round 91, .25rem above and .5rem below it open.
        assert seen["labelBottom"] <= seen["allTop"] < seen["summaryTop"] + 70, width


# --- task 4: one header width (Rulings 3404, 3424) --------------------------------------------

BASE_HTML = ROOT / "signups/templates/signups/base.html"
WIDTH = ' style="--col:64rem"'


def test_the_bands_and_the_footer_carry_the_wide_column_in_the_base():
    source = BASE_HTML.read_text(encoding="utf-8")
    assert source.count(WIDTH) == 4
    for tag in ('<div class="look-preview-band"' + WIDTH + "><p>",
                "{% endif %}\"" + WIDTH + "{% if preview_mode %} data-pick=\"header\"",
                '<section class="notice-band"' + WIDTH + " aria-label=",
                '<footer class="site-footer"' + WIDTH + "{% if preview_mode %} inert{% endif %}>"):
        assert source.count(tag) == 1, tag


def test_every_families_page_has_the_wide_header_notice_and_footer(client):
    from tests.test_club_notice import member_pages

    set_appearance(notice_text="Sommerpause")
    for name, html in member_pages(client).items():
        assert re.search(r'<header class="site-header[^"]*" style="--col:64rem">', html), name
        assert '<section class="notice-band" style="--col:64rem" aria-label=' in html, name
        assert '<footer class="site-footer" style="--col:64rem">' in html, name
        assert html.count(WIDTH) == 3, name  # and nothing else: main keeps its page's column


# Where the club's name, the notice's text, the page's heading and the footer's first words
# start, and whether anything scrolls sideways.
STARTS = r"""() => {
  const x = (selector) => { const found = document.querySelector(selector); return found ? found.getBoundingClientRect().x : null; };
  const root = document.documentElement;
  return { brand: x(".brand"), notice: x(".notice-band p"), footer: x(".site-footer p"), main: x("main > *"),
           sideways: root.scrollWidth > root.clientWidth, width: root.clientWidth };
}"""


@needs_chromium
def test_the_club_name_stays_put_on_every_families_page(client):
    from tests.factories import make_signup

    set_appearance(notice_text="Sommerpause", header="colour", pattern="dots", edge="wave")
    session = a_long_page()
    make_picture(session)
    cancelled = a_session(title="Called off", cancelled_at=session.starts_at)
    signup = make_signup(session)
    urls = {
        "home": "/", "session": reverse("session_detail", args=[session.public_id]),
        "called off": reverse("session_detail", args=[cancelled.public_id]),
        "manage": reverse("manage", args=[signup.token]), "sent": reverse("signup_sent", args=[session.public_id]),
        "privacy": reverse("privacy"), "my sign-ups": reverse("my_signups"),
    }
    files = site(client, list(urls.values()))
    visits = [{"site": "en", "url": url, "width": width, "measure": STARTS}
              for width in (320, 1280) for url in urls.values()]
    found = in_chromium({"en": files}, visits)
    wide = [seen for visit, seen in zip(visits, found) if visit["width"] == 1280]
    for visit, seen in zip(visits, found):
        assert not seen["sideways"], visit
        # The name, the notice and the footer start where a 64rem column does, on every page
        # (a page short enough to need no scrollbar is 15 px wider, so its column is 7.5 px on).
        assert seen["brand"] == seen["notice"] == seen["footer"] == (seen["width"] - min(1024, seen["width"] - 32)) / 2, visit
    starts = dict(zip(urls, (seen["main"] for seen in wide)))
    assert starts["session"] == wide[1]["brand"]  # the two-column page lines up with the header
    assert starts["home"] > wide[0]["brand"] + 200  # a list home page keeps its 34rem reading column
    set_appearance(layout="cards")
    files = site(client, ["/"])
    [cards] = in_chromium({"en": files}, [{"site": "en", "url": "/", "width": 1280, "measure": STARTS}])
    assert cards["brand"] == cards["main"] == (cards["width"] - 1024) / 2


# --- the code review (Rulings 3452a-3452j) ----------------------------------------------------

def test_the_bars_script_runs_on_older_iphones():
    """Ruling 3452e: Safari before 15.4 has no Array.prototype.at."""
    js = BAR_JS.read_text(encoding="utf-8")
    assert ".at(" not in js and "seen[seen.length - 1].isIntersecting" in js


# Tidy's visits, each played by its `play`, the body of an async function given Playwright's
# page, so keys can be pressed, in a window `height` high (900 without one).
PLAYED = VISIT.replace("{ viewport: { width: visit.width, height: 900 } }",
                       "{ viewport: { width: visit.width, height: visit.height || 900 } }").replace(
    "seen.push(await page.evaluate(`(${visit.measure})()`));",
    'seen.push(await new (async () => {}).constructor("page", visit.play)(page));')


def played(sites, visits) -> list:
    """What each visit's `play` returned, in the visits' order."""
    assert PLAYED.count("visit.play") == 1 and "visit.height" in PLAYED
    out = subprocess.run(["node", "-e", PLAYED], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_the_bar_stays_while_it_has_focus_and_looks_again_when_it_loses_it():
    """Ruling 3452a: never hidden while it is the focused element; the observer's last word is
    kept, and the bar's blur asks again."""
    js = BAR_JS.read_text(encoding="utf-8")
    assert "document.activeElement != bar" in js
    assert "bar.onblur = hide" in js


# The window ends 40 px above the form (out of the observer's 16 px), then Tab from «Add to
# calendar» onto the bar, Enter, and Tab again: where focus is, whether the bar shows, where
# the form is.
TAB_ONTO_THE_BAR = r"""
const top = await page.evaluate(() => document.getElementById("signup").getBoundingClientRect().top + scrollY);
await page.setViewportSize({ width: 390, height: Math.round(top) - 40 });
const state = () => page.evaluate(async () => {
  await new Promise((done) => setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(done)), 60));
  const bar = document.querySelector(".signup-bar"), form = document.getElementById("signup");
  const at = document.activeElement;
  return { y: scrollY, height: innerHeight, shown: getComputedStyle(bar).visibility === "visible",
    focus: at === bar ? "bar" : form.contains(at) ? "form" : at.tagName, form: form.getBoundingClientRect().toJSON() };
});
const seen = { landing: await state(), tabs: 0 };
await page.focus(".add-to-calendar .cal-link");
while (seen.tabs < 4 && !(await page.evaluate(() => document.activeElement.matches(".signup-bar")))) {
  await page.keyboard.press("Tab");
  seen.tabs++;
}
seen.onTheBar = await state();
await page.keyboard.press("Enter");
seen.entered = await state();
await page.keyboard.press("Tab");
seen.inTheForm = await state();
return seen;
"""


@needs_chromium
def test_on_a_phone_tab_onto_the_bar_keeps_it_and_enter_brings_the_form(client):
    """Ruling 3452a, at 390 px, on an open and a full session: the bar, fixed at the screen's foot
    since round 91, takes focus where it is, shown; Enter brings the form, and Tab goes into it,
    where the bar hides (Rulings 4606, 4625)."""
    states = every_state()
    urls = [reverse("session_detail", args=[states[state].public_id]) for state in ("open", "full")]
    visits = [{"site": "en", "url": url, "width": 390, "play": TAB_ONTO_THE_BAR} for url in urls]
    for url, seen in zip(urls, played({"en": site(client, urls)}, visits)):
        landing, on_the_bar = seen["landing"], seen["onTheBar"]
        assert landing["shown"] and landing["form"]["top"] > landing["height"] + 16, (url, landing)
        # The bar is in view where it is: focus moves nothing, and the bar keeps it, shown.
        assert on_the_bar["focus"] == "bar" and on_the_bar["shown"], (url, on_the_bar)
        assert on_the_bar["y"] == landing["y"] == 0, (url, on_the_bar)
        entered = seen["entered"]
        # The link's own #signup scrolls, with or without the script (Ruling 4660f).
        assert -1 < entered["form"]["top"] < entered["height"] / 2 and entered["y"] > on_the_bar["y"], (url, entered)
        in_the_form = seen["inTheForm"]
        assert in_the_form["focus"] == "form" and not in_the_form["shown"], (url, in_the_form)


# Ruling 3452d: the home card's «All N dates» (round 91; «+N more» before) opens every date on
# the page it leads to. Each page
# without its form's token, and the language switch's way back (the page's own address, its
# question included) the same.
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
OPENED = '<details class="all-dates" open>'


def served(client, url, query=""):
    html = CSRF.sub("", client.get(url + query, **EN).content.decode())
    way_back = f'<input type="hidden" name="next" value="{url}{query}">'
    assert html.count(way_back) == 1
    return html.replace(way_back, "")


def test_all_on_the_home_card_asks_for_every_date(client):
    sessions = weekly(12)
    html = client.get("/", **EN).content.decode()
    more = re.search(r'<a class="date-chip date-more" href="([^"]+)">All 11 dates</a>', html).group(1)
    assert more == reverse("session_detail", args=[sessions[0].public_id]) + "?dates=all#other-dates"


@pytest.mark.parametrize("query, opened", [
    ("", False), ("?dates=all", True), ("?dates=All", False), ("?dates=1", False), ("?dates=", False),
    ("?date=all", False), ("?dates=all+", False),
])
def test_all_dates_open_only_for_dates_all_and_nothing_else_changes(client, query, opened):
    url = reverse("session_detail", args=[weekly(12)[0].public_id])
    asked, plain = served(client, url, query), served(client, url)
    assert asked.count(OPENED) == opened and asked.count('<details class="all-dates"') == 1
    assert asked.replace(OPENED, '<details class="all-dates">') == plain


def test_without_all_dates_the_question_changes_nothing(client):
    url = reverse("session_detail", args=[weekly(5)[0].public_id])  # four others: no «All N dates»
    asked = served(client, url, "?dates=all")
    assert 'class="all-dates"' not in asked and asked == served(client, url)


# Ruling 3452g: from 60rem, where there is a card, the picture asks for the left column's width:
# 640 px drawn, 720 px with larger text, and less in a narrower window. Lengths in sizes are the
# browser's own rem, not the page's larger one, so 45rem is the larger text's 720 px.
WIDE_SIZES = "(min-width: 60rem) min(45rem, calc(100vw - 26rem)), "
ONE_COLUMN_SIZES = "(min-width: 36rem) 34rem, calc(100vw - 2rem)"


@pytest.mark.parametrize("state", ["open", "full", "closed", "over", "cancelled"])
def test_the_picture_asks_for_the_left_column_where_there_is_a_card(client, state):
    session = every_state()[state]
    make_picture(session)
    img = re.search(r'<img class="session-hero[^>]*>', page(client, session)).group(0)
    sizes = (WIDE_SIZES if state in ("open", "full") else "") + ONE_COLUMN_SIZES
    assert f'sizes="{sizes}"' in img


# The picture's drawn width, the file Chromium chose, and the width it asked for (a srcset
# picture's natural width is its file's width over the density the sizes gave it).
HERO = r"""() => {
  const hero = document.querySelector(".session-hero");
  return { drawn: hero.getBoundingClientRect().width, chosen: new URL(hero.currentSrc).pathname, asked: hero.naturalWidth };
}"""


@needs_chromium
def test_from_60rem_the_browser_never_stretches_a_smaller_file(client):
    """The picture's drawn width never exceeds the file Chromium chose (one pixel a CSS pixel),
    at normal and larger text: with 34rem asked, the larger text's 720 px drew the 640 px file."""
    from signups.pictures import picture_url

    session = a_long_page()
    picture = make_picture(session, size=(1600, 900))
    url = reverse("session_detail", args=[session.public_id])
    small = picture_url(session.public_id, "small", picture.updated_at)  # in srcset only: served too
    response = client.get(small)
    small_file = {"body": base64.b64encode(response.content).decode(), "type": response["Content-Type"]}
    sites = {"standard": {**site(client, [url]), small: small_file}}
    set_appearance(text_size="larger")
    sites["larger"] = {**site(client, [url]), small: small_file}
    visits = [{"site": text, "url": url, "width": width, "measure": HERO}
              for text in sites for width in (960, 1100, 1280, 1440)]
    files = {small.split("?")[0]: picture.small_width, reverse("session_picture", args=[session.public_id, "large"]): 1600}
    drawn = {}
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        assert files[seen["chosen"]] >= seen["drawn"] - 0.5, (visit, seen)
        # What it asked for: the left column or more, never less (100vw holds the scrollbar).
        assert seen["drawn"] - 0.5 <= seen["asked"] == min(720, visit["width"] - 26 * 16), (visit, seen)
        drawn[visit["site"], visit["width"]] = seen["drawn"]
    assert drawn["standard", 1440] == 640 and drawn["larger", 1440] == 720



# Ruling 3452c: «Other dates» with a year on every chip, across the new year (Wednesdays from 29
# December) and next May (the widest English chips, «Wed 10 May 2028» to «Wed 31 May 2028»),
# from 768 to 1440 px, every 4 px and either side of where the columns change.
SWEEP_WIDTHS = sorted({*range(768, 1441, 4), 959, 1055, 1187})
SWEEP_ROW = r"""
const seen = [];
for (const width of WIDTHS) {
  await page.setViewportSize({ width, height: 900 });
  seen.push(await page.evaluate(() => {
    const block = document.getElementById("other-dates"), row = block.querySelector(":scope > .dates");
    const shown = [...row.querySelectorAll(":scope > li")].filter((li) => li.getClientRects().length);
    return { width: innerWidth, box: block.clientWidth, rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
      count: shown.length, tops: [...new Set(shown.map((li) => Math.round(li.getBoundingClientRect().top)))],
      years: shown.every((li) => /20\d\d/.test(li.querySelector("span").textContent)),
      sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth };
  }));
}
return seen;
""".replace("WIDTHS", json.dumps(SWEEP_WIDTHS))


@needs_chromium
def test_four_dates_with_a_year_never_wrap_between_the_steps(client, monkeypatch, settings):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    from django.utils import timezone

    zurich = ZoneInfo("Europe/Zurich")
    settings.TIME_ZONE = "Europe/Zurich"
    # A year earlier since round 91: a chip names its year only a year or more away (Ruling 4603).
    monkeypatch.setattr(timezone, "now", lambda: datetime(2026, 12, 17, 9, 0, tzinfo=zurich))
    urls = []
    for title, first in (("Forest afternoon", datetime(2027, 12, 29, 15, tzinfo=zurich)),
                         ("Craft afternoon", datetime(2028, 5, 3, 15, tzinfo=zurich))):
        sessions = [make_session(title=title, place="Hut", max_people=10, starts_at=first + timedelta(weeks=n),
                                 ends_at=first + timedelta(weeks=n, hours=2)) for n in range(7)]
        urls.append(reverse("session_detail", args=[sessions[0].public_id]))
    sites = {}
    for text in ("standard", "larger"):
        set_appearance(text_size=text)
        for language in ("en", "de"):
            sites[f"{text} {language}"] = site(client, urls, {"HTTP_ACCEPT_LANGUAGE": language})
    visits = [{"site": key, "url": url, "width": 768, "play": SWEEP_ROW} for key in sites for url in urls]
    for visit, seen in zip(visits, played(sites, visits)):
        for at in seen:
            where = (visit["site"], visit["url"], at)
            assert at["years"] and not at["sideways"] and len(at["tops"]) == 1, where  # one row
            box, rem = at["box"], at["rem"]
            assert at["count"] == (2 if box < 30 * rem else 3 if box < 40 * rem else 4), where
        # Four where the left column is at its widest, 40rem.
        assert {at["count"] for at in seen if at["box"] == 40 * at["rem"]} == {4}, visit
        assert {at["count"] for at in seen} == ({3, 4} if visit["site"].startswith("standard") else {2, 3, 4}), visit


# Ruling 3452b: from 60rem a tall card's button stays at its foot, on the card's colour under a
# hairline while the card scrolls on, and a focused field scrolls clear of it.
SUBMIT = '#signup [type="submit"]'


def test_the_cards_button_sticks_to_its_foot_on_the_cards_colour():
    wide = media_block(columns_css(), WIDE)
    card = declarations(wide, "main:has(> #signup) > #signup")
    # The card's padding under the button, the button and the band above it (5.25rem), and a little.
    assert "scroll-padding-bottom: 6.5rem; container-type: scroll-state;" in card
    # The button's own shadow fills its corners; its ::before's square shadows, under it, the
    # card's padding around it and, 1px higher, the hairline.
    # Bold's own shadow first and the band 5px out, clear of it (Ruling 3452s).
    assert declarations(wide, SUBMIT) == (
        "position: sticky; bottom: 0; box-shadow: var(--bold, 0 0 #0000), 0 0 0 .75rem var(--card);")
    bold = '[data-buttons="bold"] ' + SUBMIT
    assert declarations(wide, bold) == "--bold: 3px 3px 0 var(--accent-edge);"
    assert declarations(wide, bold + ":hover") == "--bold: 4px 4px 0 var(--accent-edge);"
    assert declarations(wide, bold + ":active") == "--bold: 1px 1px 0 var(--accent-edge);"
    assert declarations(wide, bold + "::before") == "inset: -5px;"
    assert declarations(wide, SUBMIT + "::before") == (
        'content: ""; position: absolute; inset: -2px; z-index: -1; '
        "box-shadow: 0 .75rem 0 1.5rem var(--card), 0 calc(.75rem - 1px) 0 1.5rem var(--more, #0000);")
    # The line takes the border's colour only where the card says more of it is below; where it
    # says nothing is (at its end, a short card) neither line nor band is drawn. A browser that
    # cannot tell keeps the band and no line.
    assert ("@container scroll-state(scrollable: bottom) { " + SUBMIT + " { --more: var(--border); } }") in wide
    assert ("@container not scroll-state(scrollable: bottom) { " + SUBMIT + "::before { content: none; } }") in wide
    others = [sheet for sheet in STATIC.glob("*.css") if sheet != COLUMNS_CSS]
    assert others and not [sheet.name for sheet in others if "--more" in sheet.read_text(encoding="utf-8")]


# Tab from the name field to the button: each focused element and the button against the card's
# visible box (its padding box within the window); the hairline's pseudo; the button's place
# against its static one. A fresh page is scrolled first until the card sticks.
TAKEN_BACK = '#signup [type="submit"] { position: static !important; box-shadow: none !important; } ' \
    '#signup [type="submit"]::before { content: none !important; }'
# Where the button would be without this ruling's rules (Ruling 3452b): its static place.
STATIC_TOP = r"""
await page.evaluate((css) => {
  window.staticTop = (button) => {
    const style = document.head.appendChild(document.createElement("style"));
    style.textContent = css;
    const top = button.getBoundingClientRect().top;
    style.remove();
    return top;
  };
}, TAKEN_BACK);
""".replace("TAKEN_BACK", json.dumps(TAKEN_BACK))
TAB_THROUGH_THE_CARD = STATIC_TOP + r"""
await page.waitForTimeout(150);
const measure = () => page.evaluate(async () => {
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  const card = document.getElementById("signup"), button = card.querySelector('[type="submit"]');
  const c = card.getBoundingClientRect(), b = button.getBoundingClientRect(), at = document.activeElement;
  const top = c.top + card.clientTop, bottom = top + card.clientHeight;
  const placed = b.top, still = staticTop(button);
  const f = at.getBoundingClientRect();
  return { visible: { top: Math.max(0, top), bottom: Math.min(innerHeight, bottom), cardTop: top, cardBottom: bottom },
    button: { top: b.top, bottom: b.bottom }, stuck: Math.abs(placed - still) > 0.5,
    line: getComputedStyle(button).getPropertyValue("--more").trim() !== "",
    band: getComputedStyle(button, "::before").content !== "none", scrolls: card.scrollHeight > card.clientHeight,
    focus: { id: at.id || at.className, top: f.top, bottom: f.bottom, inCard: card.contains(at), button: at === button,
      typed: at.matches("input, textarea") } };
});
const seen = { load: await measure(), walk: [] };
if (!location.hash) {
  await page.evaluate(() => scrollTo(0, 400));
  seen.scrolled = await measure();
}
await page.focus("#id_name");
seen.walk.push(await measure());
for (let i = 0; i < 25 && !seen.walk[seen.walk.length - 1].focus.button; i++) {
  await page.keyboard.press("Tab");
  seen.walk.push(await measure());
}
await page.evaluate(() => { const card = document.getElementById("signup"); card.scrollTop = card.scrollHeight; });
seen.end = await measure();
return seen;
""".replace("location.hash", "page.url().includes('#')")


def inside(box, visible):
    return visible["top"] - 0.5 <= box["top"] and box["bottom"] <= visible["bottom"] + 0.5


@needs_chromium
def test_in_a_tall_card_the_button_and_a_focused_field_stay_in_view(client):
    """At 1440×780 in German (bold cards) and 1366×657 in English, with a question, fresh and
    after a failed sign-up (the error summary on top): the whole button inside the card's visible
    box, the hairline while the card scrolls on, every field the keyboard reaches clear of the
    button and its band, and at the card's end the button where it always was, without line or band."""
    cases = [("de", 1440, 780, "bold", "Hat Ihr Kind Allergien?"), ("en", 1366, 657, "soft", "Allergies?")]
    sites, visits = {}, []
    for language, width, height, style, question in cases:
        set_appearance(card_style=style)
        session = a_long_page(question=question)
        url = reverse("session_detail", args=[session.public_id])
        headers = {"HTTP_ACCEPT_LANGUAGE": language}
        files = site(client, [url], headers)
        data = {"name": "", "email": "nope", "adults": "1", "children": "0", "website": ""}
        failed = client.post(url, data, **headers)
        assert failed.status_code == 200 and "error-summary" in failed.content.decode()
        sites[f"{language} fresh"] = files
        sites[f"{language} failed"] = {**files, url: {"body": base64.b64encode(failed.content).decode(),
                                                      "type": failed["Content-Type"]}}
        for kind, address in (("fresh", url), ("failed", url + "#signup")):
            visits.append({"site": f"{language} {kind}", "url": address, "width": width, "height": height,
                           "play": TAB_THROUGH_THE_CARD})
    for visit, seen in zip(visits, played(sites, visits)):
        where = visit["site"]
        # At load: the card scrolls inside, and its button lies in its padding box; once the card
        # stands in the window (after a failed sign-up at once, else once the page is scrolled),
        # wholly in its visible box, under the hairline.
        landed = seen["load"] if visit["url"].endswith("#signup") else seen["scrolled"]
        load = seen["load"]
        assert load["scrolls"] and load["stuck"] and load["line"] and load["band"], (where, load)
        assert load["visible"]["cardTop"] - 0.5 <= load["button"]["top"], (where, load)
        assert load["button"]["bottom"] <= load["visible"]["cardBottom"] + 0.5, (where, load)
        assert landed["visible"]["cardBottom"] <= visit["height"] and inside(landed["button"], landed["visible"]), (where, landed)
        assert landed["line"] and landed["band"] and landed["stuck"], (where, landed)
        # Every field Tab reaches is in view above the band (.75rem and the 1px line): a button
        # wholly; a box to type in from its top through its first line (3rem, a text field's
        # height), as Chromium brings a focused box's caret into view, the card's 6.5rem scroll
        # padding included, not all of a taller answer box.
        fields = [step for step in seen["walk"] if not step["focus"]["button"]]
        assert [step["focus"]["id"] for step in fields][-1] == "id_answer", (where, fields)
        for step in fields:
            focus, clear = step["focus"], {"top": step["visible"]["top"], "bottom": step["button"]["top"] - 13}
            seen_part = {"top": focus["top"], "bottom": focus["top"] + 48} if focus["typed"] else focus
            assert focus["inCard"] and inside(seen_part, clear), (where, step)
        last = seen["walk"][-1]
        assert last["focus"]["button"] and inside(last["button"], last["visible"]), (where, last)
        # At the card's end the button is where it always was, without the line.
        end = seen["end"]
        assert not (end["stuck"] or end["line"] or end["band"]) and inside(end["button"], end["visible"]), (where, end)


# A short card as it loads: whether its button is moved and the line drawn, and the card drawn as
# it is and with this ruling's button rules taken back.
SHORT_CARD = STATIC_TOP + r"""
await page.waitForTimeout(150);
const card = await page.$("#signup");
const seen = await page.evaluate(() => {
  const card = document.getElementById("signup"), button = card.querySelector('[type="submit"]');
  const placed = button.getBoundingClientRect().top, still = staticTop(button);
  return { scrolls: card.scrollHeight > card.clientHeight, moved: placed - still,
    line: getComputedStyle(button).getPropertyValue("--more").trim() !== "",
    band: getComputedStyle(button, "::before").content !== "none", sticky: getComputedStyle(button).position };
});
seen.now = (await card.screenshot()).toString("base64");
await page.addStyleTag({ content: TAKEN_BACK });
await page.waitForTimeout(50);
seen.before = (await card.screenshot()).toString("base64");
return seen;
""".replace("TAKEN_BACK", json.dumps(TAKEN_BACK))


@needs_chromium
def test_a_short_card_looks_as_before(client):
    """1280×900, no question: the card does not scroll, its button stays where it was (sticky, not
    moved), no line, and the card is drawn as without this ruling's button rules (the sticky
    button's own layer may shade an edge pixel by a level or two), in the soft, outlined and bold
    card styles, light and dark, soft and round corners."""
    import io

    from PIL import Image, ImageChops

    looks = [("soft", "off", "soft"), ("outline", "off", "soft"), ("bold", "off", "round"), ("bold", "on", "soft")]
    sites, visits = {}, []
    for style, dark, corners in looks:
        set_appearance(card_style=style, dark_mode=dark, corners=corners)
        session = a_session(title=f"Short {style} {dark}")
        url = reverse("session_detail", args=[session.public_id])
        sites[url] = site(client, [url])
        visits.append({"site": url, "url": url, "width": 1280, "height": 900, "play": SHORT_CARD})
    for look, seen in zip(looks, played(sites, visits)):
        now, before = (Image.open(io.BytesIO(base64.b64decode(seen.pop(key)))).convert("RGB") for key in ("now", "before"))
        assert seen == {"scrolls": False, "moved": 0, "line": False, "band": False, "sticky": "sticky"}, (look, seen)
        assert now.size == before.size and max(high for _low, high in ImageChops.difference(now, before).getextrema()) <= 2, look
