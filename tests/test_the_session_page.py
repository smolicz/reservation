"""Round 79, the session page, the way families read it (Rulings 3401-3404; the builder check's
3421-3425 bind where they differ; the builder's own 3450a-).

docs/superpowers/specs/2026-12-17-the-session-page-design.md
"""
import re
from pathlib import Path

import pytest
from django.urls import reverse

from tests.factories import make_picture, make_session
from tests.test_appearance_admin import set_appearance
from tests.test_organisers_pages_tidy import in_chromium, needs_chromium, site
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


def test_the_columns_sheet_is_small():
    assert len(COLUMNS_CSS.read_bytes()) <= 900  # Ruling 3421's cap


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

