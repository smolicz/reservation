"""Round 76, the organiser's pages, tidy (Rulings 3101-3110, builder check 3121-3131).

docs/superpowers/specs/2026-12-17-the-organisers-pages-tidy-design.md
"""
import base64
import json
import mimetypes
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import pytest
from django.urls import reverse

from tests.factories import make_session
from tests.test_plain_words import HELP_RULE, TOOLS_RULE, site_style

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def page(client, url, headers=EN):
    response = client.get(url, **headers)
    assert response.status_code == 200, url
    return response.content.decode()


# ---- in Chromium, with the scrollbars a desktop shows, a phone's none (Rulings 3152a, 3152b, 3152d, 5106) ----

# Node's Playwright, from the project or where npm puts the global packages.
FIND_CHROMIUM = r"""
const path = require("path");
const { chromium } = require(require.resolve("playwright", {
  paths: [process.cwd(), path.join(path.dirname(process.execPath), "..", "lib", "node_modules")],
}));
"""
# Each visit opens its page at its width, 900 px high, and returns what its `measure`
# (a JavaScript function) finds there. Chromium asks http://testserver for every file; the
# answers are the ones `site` collected, so no server runs. Phones up to 430 px get no
# scrollbars, as a phone's lie over the page: Playwright's own launch, so 320 lays out at 320,
# and the run stops if it does not. Wider visits get a desktop's scrollbars, 15 px wide, as
# Windows and Linux show them (Rulings 3152a, 5106, 5123); a wider visit may ask for a phone's
# with "overlay": true. A phone's width cannot be opted out of (Ruling 5161b).
PHONES = 430
VISIT = FIND_CHROMIUM + f"const PHONES = {PHONES};" + r"""
const fs = require("fs");
let input = "";
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", async () => {
  const { sites, visits } = JSON.parse(input);
  const browsers = {};
  const browserFor = async (overlay) => (browsers[overlay] ??= await chromium.launch(overlay ? {} : { ignoreDefaultArgs: ["--hide-scrollbars"] }));
  const seen = [];
  try {
    for (const visit of visits) {
      const files = sites[visit.site];
      const overlay = visit.width <= PHONES || visit.overlay === true;
      const browser = await browserFor(overlay);
      const context = await browser.newContext({ viewport: { width: visit.width, height: 900 } });
      await context.route("**/*", (route) => {
        const url = new URL(route.request().url());
        const file = url.host === "testserver" && (files[url.pathname + url.search] || files[url.pathname]);
        if (!file) return route.fulfill({ status: 404, body: "" });
        const body = file.path ? fs.readFileSync(file.path) : Buffer.from(file.body, "base64");
        return route.fulfill({ status: 200, contentType: file.type, body });
      });
      const page = await context.newPage();
      await page.goto("http://testserver" + visit.url);
      if (overlay) {
        const laidOut = await page.evaluate(() => document.documentElement.clientWidth);
        if (laidOut !== visit.width) throw new Error(`${visit.url} at ${visit.width} px laid out at ${laidOut} px`);
      }
      seen.push(await page.evaluate(`(${visit.measure})()`));
      await context.close();
    }
  } finally {
    for (const browser of Object.values(browsers)) await browser.close();
  }
  process.stdout.write(JSON.stringify(seen));
});
"""


def _chromium_found() -> bool:
    if shutil.which("node") is None:
        return False
    probe = FIND_CHROMIUM + 'process.exit(require("fs").existsSync(chromium.executablePath()) ? 0 : 1);'
    try:
        return subprocess.run(["node", "-e", probe], capture_output=True, timeout=60).returncode == 0
    except subprocess.TimeoutExpired:
        return False


needs_chromium = pytest.mark.skipif(not _chromium_found(), reason="node's Playwright and its Chromium are not installed")

# What a page asks for: stylesheets, scripts and pictures, and the files their CSS names.
ASKS_FOR = re.compile(r'<(?:link|script|img)\b[^>]*?\s(?:href|src)="([^"]*)"|url\(\s*["\']?([^"\')]+)')


def site(client, urls, headers=EN) -> dict:
    """The pages and every file they ask for, as Chromium is served them: the pages and our
    other addresses from the test client, the static files from where Django finds them."""
    from django.conf import settings
    from django.contrib.staticfiles import finders

    static = "/" + settings.STATIC_URL.lstrip("/")
    files, todo = {}, [f"http://testserver{url}" for url in urls]
    while todo:
        address = urlsplit(todo.pop())
        is_static = address.path.startswith(static)
        key = address.path if is_static or not address.query else f"{address.path}?{address.query}"
        if address.netloc != "testserver" or key in files:
            continue
        files[key] = None
        if is_static:
            found = finders.find(unquote(address.path[len(static):]))
            if not found:
                continue
            files[key] = {"path": found, "type": mimetypes.guess_type(found)[0] or "application/octet-stream"}
            body = Path(found).read_bytes()
        else:
            response = client.get(key, **headers)
            if response.status_code != 200:
                continue
            body = b"".join(response.streaming_content) if response.streaming else response.content
            files[key] = {"body": base64.b64encode(body).decode(), "type": response["Content-Type"]}
        # The CSS of every file, the files of the pages themselves (not of the pages they link to).
        if files[key]["type"].startswith("text/css") or key in urls:
            for asked in ASKS_FOR.findall(body.decode()):
                todo.append(urljoin(f"http://testserver{key}", unescape(asked[0] or asked[1])))
    return {key: file for key, file in files.items() if file}


def in_chromium(sites, visits) -> list:
    """What each visit's `measure` found, in the visits' order."""
    out = subprocess.run(["node", "-e", VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# ---- task 1: the tools row, sentence case, the header logo (Rulings 3121, 3130, 3131) ----

# Ruling 3121: from 768 px, where Django floats the tools up over the subtitle, they get a
# row of their own under the title and subtitle, right-aligned and wrapping.
# The space after the brace: «{#» would open a template comment (Ruling 3150j).
TOOLS_ROW_RULE = (
    "@media (min-width:768px){ "
    "#content-main>.object-tools{float:none;position:static;display:flex;flex-wrap:wrap;"
    "justify-content:flex-end;gap:6px;margin:0 0 1rem;padding:0}"
    "#content-main>.object-tools li{float:none;height:auto;margin:0}}"
)
# Ruling 3131 (and 3150a: the save button's selector outweighs forms.css, which comes later).
SENTENCE_CASE_RULE = (
    "form .submit-row input.default,.object-tools a:link,.object-tools a:visited"
    "{text-transform:none;letter-spacing:0}"
    ".object-tools a:link,.object-tools a:visited{font-size:.8125rem}"
)
# Ruling 3130: the logo 40 px high on a white plate, as the families' coloured header has it;
# the plate within the 40 px and a wide logo fitted whole, as there too (Ruling 3152b).
LOGO_RULE = (
    "#site-name img{block-size:40px;inline-size:auto;max-inline-size:100%;"
    "background:#fff;padding:4px;border-radius:8px;object-fit:contain;box-sizing:border-box}"
)


def admin_pages():
    session = make_session(title="Wintertreff im Wald mit Punsch, Geschichten am Feuer und Laternenspaziergang")
    return [
        reverse("admin:index"),
        reverse("admin:signups_session_changelist"),
        reverse("admin:signups_session_change", args=[session.pk]),
        reverse("admin:signups_session_attendance", args=[session.pk]),
        reverse("admin:signups_signup_changelist"),
        reverse("admin:signups_category_changelist"),
        "/admin/theming/appearance/1/change/",
    ]


@pytest.mark.parametrize("rule", [TOOLS_ROW_RULE, SENTENCE_CASE_RULE, LOGO_RULE])
def test_the_new_shared_rules_stand_before_the_help_rule_on_every_admin_page(admin_client, rule):
    for url in admin_pages():
        style = site_style(page(admin_client, url))
        assert rule in style, url
        assert style.index(rule) < style.index(HELP_RULE), url
        assert style.endswith(HELP_RULE + TOOLS_RULE), url  # the pinned tail (Rulings 821, 822)


# Where the title, the session's title and the tools row are drawn.
TOOLS_PLACE = r"""() => {
  const box = (selector) => {
    const { top, bottom } = document.querySelector(selector).getBoundingClientRect();
    return { top, bottom };
  };
  return { title: box("#content > h1"), subtitle: box("#content > h2"), tools: box("#content-main > .object-tools") };
}"""


@needs_chromium
def test_the_tools_row_is_drawn_under_the_title_and_the_subtitle(admin_client):
    """Measured in Chromium, not read from Django's markup order: from 768 px, where Django
    pulls the tools up beside the subtitle, the row starts below it (Rulings 3101, 3152d)."""
    s = make_session(title="Wintertreff im Wald mit Punsch, Geschichten am Feuer und Laternenspaziergang")
    url = reverse("admin:signups_session_change", args=[s.pk])
    visits = [{"site": "en", "url": url, "width": width, "measure": TOOLS_PLACE} for width in (768, 1280)]
    for visit, seen in zip(visits, in_chromium({"en": site(admin_client, [url])}, visits)):
        assert seen["subtitle"]["top"] >= seen["title"]["bottom"], visit["width"]
        assert seen["tools"]["top"] >= seen["subtitle"]["bottom"], (visit["width"], seen)


def test_the_header_logo_is_40px_high(admin_client):
    from theming.models import Appearance
    from theming.theme import current_theme

    appearance = Appearance.load()
    appearance.logo = b"\x89PNG\r\n\x1a\n" + b"0" * 10
    appearance.logo_type = "image/png"
    appearance.save()
    html = page(admin_client, reverse("admin:index"))
    assert f'<img src="{current_theme().logo_url}" alt="" height="40">' in html
    assert 'height="32"' not in html
    # The name stays beside the logo, in the same link.
    assert re.search(r'<div id="site-name"><a href="/admin/"><img [^>]+>[^<]+</a></div>', html)


# The header's logo: the picture's own shape, the shape of the box it is drawn in, how it is
# fitted there, its white plate and the header around it.
LOGO_PLACE = r"""() => {
  const img = document.querySelector("#site-name img");
  const style = getComputedStyle(img);
  const px = (name) => parseFloat(style[name]);
  const plate = img.getBoundingClientRect();
  const header = document.getElementById("header").getBoundingClientRect();
  return {
    natural: img.naturalWidth / img.naturalHeight,
    box: (img.clientWidth - px("paddingLeft") - px("paddingRight")) / (img.clientHeight - px("paddingTop") - px("paddingBottom")),
    fit: style.objectFit,
    sizing: style.boxSizing,
    plate: { height: plate.height, left: plate.left, right: plate.right },
    header: { left: header.left, right: header.right },
    page: { scroll: document.scrollingElement.scrollWidth, client: document.scrollingElement.clientWidth },
  };
}"""


@needs_chromium
def test_a_wide_logo_keeps_its_shape_on_a_phone(admin_client):
    """A 10:1 logo on a phone is drawn whole at its own shape, never squashed: where the header
    holds its box narrower (at 320 px), the picture is fitted into it. The 40 px include the
    white plate, as on the families' header, and it stays in the header (Ruling 3152b)."""
    import io

    from PIL import Image

    from theming.models import Appearance

    out = io.BytesIO()
    Image.new("RGB", (800, 80), "#c00").save(out, format="PNG")
    appearance = Appearance.load()
    appearance.logo, appearance.logo_type = out.getvalue(), "image/png"
    appearance.save()
    url = reverse("admin:index")
    visits = [{"site": "en", "url": url, "width": width, "measure": LOGO_PLACE} for width in (320, 390)]
    for visit, seen in zip(visits, in_chromium({"en": site(admin_client, [url])}, visits)):
        where = (visit["width"], seen)
        assert seen["natural"] == 10, where
        if visit["width"] == 320:
            assert seen["box"] < 9, where  # the header holds it in
        # At its own shape: its box has that shape, or the picture is fitted into it whole.
        assert seen["fit"] in ("contain", "scale-down") or seen["box"] == pytest.approx(10, rel=0.01), where
        assert seen["sizing"] == "border-box" and seen["plate"]["height"] == 40, where
        assert seen["header"]["left"] <= seen["plate"]["left"] < seen["plate"]["right"] <= seen["header"]["right"], where
        assert seen["page"]["scroll"] <= seen["page"]["client"], where


# ---- task 2: one way to the attendance list (Rulings 3102, 3122) ----

def object_tools(html) -> str:
    tools = html[html.index('<ul class="object-tools">'):]
    return tools[: tools.index("</ul>")]


def test_the_attendance_list_is_offered_once_in_the_card(admin_client):
    s = make_session(title="Forest afternoon")
    attendance = reverse("admin:signups_session_attendance", args=[s.pk])
    html = page(admin_client, reverse("admin:signups_session_change", args=[s.pk]))
    assert "Print attendance list" not in html
    assert attendance not in object_tools(html)
    assert html.count(f'href="{attendance}"') == 1
    card = html[html.index('<div class="gl-jobs">'):]
    assert f'<a href="{attendance}">Attendance list</a>' in card[: card.index("</div>")]


# ---- task 3: the sign-ups of a session fit the page (Rulings 3103, 3123) ----

# Ruling 3123 as built (3150e, 3150f) and amended (3152a): the status list as wide as its
# longest choice, the room taken from the name and email boxes and the answer's minimum;
# measured in Chromium (test_the_signup_table_fits_with_the_scrollbars_shown).
SIGNUPS_FIT_RULE = (
    "@media (min-width:768px){ "
    "#signups-group td input:not([type=checkbox]),#signups-group td select,#signups-group td textarea"
    "{box-sizing:border-box}"
    "#signups-group thead th:not(.original){padding:5px 4px;white-space:normal}"
    "#signups-group .form-row td:not(.original){padding-inline:4px}"
    "#signups-group .field-name input{width:7.25rem}"
    "#signups-group .field-email input{width:7.75rem}"
    "#signups-group .field-adults input,#signups-group .field-children input{width:3.25rem}"
    "#signups-group .field-status select{width:auto}"
    "#signups-group .field-answer textarea{width:100%;min-width:4rem}}"
)


def session_styles(html) -> str:
    return "".join(re.findall(r"<style>(.*?)</style>", html, re.S))


@pytest.mark.parametrize("question", ["", "What do you bring?"])
def test_the_signup_table_is_sized_to_fit_from_768px(admin_client, question):
    """CSS only: the widgets' markup is as it was (Ruling 3123). Below 768 px nothing changes."""
    from tests.factories import make_signup

    s = make_session(question=question)
    make_signup(s, answer="Cake" if question else "")
    html = page(admin_client, reverse("admin:signups_session_change", args=[s.pk]))
    css = session_styles(html)
    assert css.count(SIGNUPS_FIT_RULE) == 1
    # Django's own rules for the hidden first column and a saved row's 2em top are not
    # overridden: only the other cells' sides are set (Ruling 3150e).
    assert "#signups-group td{" not in css and "#signups-group thead th{" not in css
    # The answer column is there with a question, and only then (Ruling 3152d).
    assert ('<th class="column-answer">' in html) is bool(question)
    assert html.count('<td class="field-answer">') == (2 if question else 0)  # the row and the empty form
    assert '<input type="number" name="signups-0-adults" value="1" class="vIntegerField"' in html
    assert ('<input type="text" name="signups-0-name" value="' in html
            and 'class="vTextField" maxlength="200"' in html)
    # The add page's table, empty until «Add another sign-up», too (Ruling 3150d).
    assert SIGNUPS_FIT_RULE in session_styles(page(admin_client, reverse("admin:signups_session_add")))


# The page, the sign-ups' box and the first row's status list. What the longest choice needs
# is measured twice: its words in the list's font, and a copy of the list left at its own
# width, which Chromium makes as wide as its longest choice, the arrow included.
SIGNUP_TABLE = r"""() => {
  const page = document.scrollingElement;
  const group = document.getElementById("signups-group");
  const select = group.querySelector("tbody tr.form-row:not(.empty-form) .field-status select");
  const style = getComputedStyle(select);
  const words = document.createElement("span");
  words.style.cssText = "position:absolute;visibility:hidden;white-space:pre";
  for (const name of ["fontFamily", "fontSize", "fontWeight", "fontStyle", "letterSpacing"]) words.style[name] = style[name];
  document.body.append(words);
  const longest = Math.max(...Array.from(select.options, (option) => {
    words.textContent = option.text;
    return words.getBoundingClientRect().width;
  }));
  words.remove();
  const copy = select.cloneNode(true);
  copy.removeAttribute("id");
  copy.removeAttribute("name");
  Object.assign(copy.style, { width: "auto", minWidth: "0", maxWidth: "none" });
  select.after(copy);
  const needs = copy.getBoundingClientRect().width;
  copy.remove();
  return {
    scrollbar: innerWidth - page.clientWidth,
    page: { scroll: page.scrollWidth, client: page.clientWidth },
    group: { scroll: group.scrollWidth, client: group.clientWidth, overflow: getComputedStyle(group).overflowX },
    answers: group.querySelector("thead th.column-answer") !== null,
    status: {
      width: select.getBoundingClientRect().width, needs, longest,
      room: select.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight),
    },
  };
}"""


@needs_chromium
def test_the_signup_table_fits_with_the_scrollbars_shown(admin_client):
    """Ruling 3152a, in German and English, with and without the answer column, the menu open
    and a desktop's scrollbar shown: the status list shows its longest choice whole at every
    width from 768 px; at 1280 and wider the table fits its column; narrower, it scrolls in its
    own box if it must. The page never scrolls sideways."""
    from tests.factories import make_signup

    asks = make_session(title="Waldtag", question="What do you bring?")
    plain = make_session(title="Basteln")
    for s in (asks, plain):
        for status in ("pending", "confirmed", "waiting", "cancelled"):
            make_signup(s, status=status, name="Alexandra Musterfrau-Beispiel", adults=2, children=3,
                        email=f"alexandra.{status}@example-verein.ch", answer="Kuchen und Tee" if s is asks else "")
    urls = {reverse("admin:signups_session_change", args=[s.pk]): s is asks for s in (asks, plain)}
    sites = {"en": site(admin_client, list(urls), EN), "de": site(admin_client, list(urls), DE)}
    visits = [{"site": language, "url": url, "width": width, "measure": SIGNUP_TABLE}
              for language in sites for url in urls for width in (768, 1024, 1280, 1440)]
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        where = (visit["site"], "answers" if urls[visit["url"]] else "no answers", visit["width"], seen)
        assert seen["scrollbar"] > 0, where
        assert seen["answers"] is urls[visit["url"]], where
        assert seen["status"]["width"] >= seen["status"]["needs"] - 0.01, where
        assert seen["status"]["longest"] <= seen["status"]["room"], where
        assert seen["page"]["scroll"] <= seen["page"]["client"], where
        if visit["width"] >= 1280:
            assert seen["group"]["scroll"] <= seen["group"]["client"], where
        else:
            assert seen["group"]["overflow"] == "auto", where


# ---- task 4: the list's order and «No category» (Rulings 3104, 3105, 3124, 3125) ----

def sessions_list(client, query="", headers=EN):
    return page(client, reverse("admin:signups_session_changelist") + query, headers)


def listed_titles(html):
    rows = re.findall(r'<th class="field-session_column"><a href="[^"]+">([^<]*?) <span', html)
    return [title.strip() for title in rows]


def at_hours(hours, **values):
    from datetime import timedelta

    from django.utils import timezone

    starts = (timezone.now() + timedelta(hours=hours)).replace(microsecond=0)
    return make_session(starts_at=starts, ends_at=starts + timedelta(hours=2), **values)


def test_the_list_starts_with_the_coming_sessions_soonest_first_then_the_past_latest_first(admin_client):
    """A session under way counts as coming, as `has_taken_place` has it (Ruling 3124)."""
    at_hours(-24 * 30, title="Long ago")
    at_hours(24 * 60, title="In two months")
    at_hours(-1, title="Under way")  # started an hour ago, ends in an hour
    at_hours(-24 * 2, title="Two days ago")
    at_hours(24, title="Tomorrow")
    at_hours(-3, title="Just over")  # ended an hour ago
    assert listed_titles(sessions_list(admin_client)) == [
        "Under way", "Tomorrow", "In two months", "Just over", "Two days ago", "Long ago",
    ]


def test_the_model_keeps_its_own_order():
    """Other code relies on it (Ruling 3124): only the admin list changes."""
    from signups.admin import SessionAdmin
    from signups.models import Session

    assert Session._meta.ordering == ["-starts_at"]
    assert SessionAdmin.ordering is None


def test_no_heading_claims_the_lists_own_order_and_each_still_sorts(admin_client):
    """The list's order is no column's, so no heading shows as sorted until it is clicked;
    a clicked heading sorts by its column, ties latest start first, as before (Ruling 3150g)."""
    at_hours(24 * 3, title="Bravo", max_people=10)
    at_hours(24 * 9, title="Alpha", max_people=10)
    at_hours(24 * 5, title="Alpha", max_people=10)
    at_hours(-24 * 4, title="Charlie", max_people=10)
    html = sessions_list(admin_client)
    assert "sorted ascending" not in html and "sorted descending" not in html
    assert 'class="sortremove"' not in html
    links = dict(re.findall(r'class="sortable column-(\w+)">\s*<div class="text"><a href="([^"]+)">', html))
    assert links == {"session_column": "?o=1", "when_column": "?o=2", "places_column": "?o=3"}
    by_title = sessions_list(admin_client, links["session_column"])
    assert listed_titles(by_title) == ["Alpha", "Alpha", "Bravo", "Charlie"]
    alphas = re.findall(r'href="/admin/signups/session/(\d+)/change/">Alpha', by_title)
    from signups.models import Session

    starts = [Session.objects.get(pk=pk).starts_at for pk in alphas]
    assert starts == sorted(starts, reverse=True)  # the later Alpha first
    assert "column-session_column sorted ascending" in by_title
    assert listed_titles(sessions_list(admin_client, links["when_column"])) == ["Charlie", "Bravo", "Alpha", "Alpha"]
    assert listed_titles(sessions_list(admin_client, "?o=-2")) == ["Alpha", "Alpha", "Bravo", "Charlie"]
    # «Remove from sorting» (an empty ?o=) gives the list's own order back.
    assert listed_titles(sessions_list(admin_client, "?o=")) == ["Bravo", "Alpha", "Alpha", "Charlie"]


def test_an_o_that_names_no_sortable_column_leaves_the_lists_own_order(admin_client):
    """The tick-box column (0), a stale number (9) or a word sort nothing: Django skips them,
    and the list keeps the organiser's order, not the latest start first (Ruling 3152e)."""
    at_hours(24 * 3, title="Bravo")
    at_hours(24 * 9, title="Alpha")
    at_hours(-24 * 4, title="Charlie")
    at_hours(-24 * 40, title="Delta")
    own = listed_titles(sessions_list(admin_client))
    assert own == ["Bravo", "Alpha", "Charlie", "Delta"]
    for query in ("?o=0", "?o=-0", "?o=9", "?o=0.9", "?o=x"):
        html = sessions_list(admin_client, query)
        assert listed_titles(html) == own, query
        assert "sorted ascending" not in html and "sorted descending" not in html, query
    # A sortable column among them still sorts, ties latest start first, as before.
    for query in ("?o=2", "?o=0.2", "?o=9.2"):
        assert listed_titles(sessions_list(admin_client, query)) == ["Delta", "Charlie", "Bravo", "Alpha"], query
    assert listed_titles(sessions_list(admin_client, "?o=-2")) == ["Alpha", "Bravo", "Charlie", "Delta"]
    assert listed_titles(sessions_list(admin_client, "?o=1")) == ["Alpha", "Bravo", "Charlie", "Delta"]


def test_the_date_hierarchy_stays(admin_client):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from django.utils import timezone

    coming = timezone.localdate().year + 4  # counted from today: always to come (Ruling 3152c)
    for year, title in ((coming, "Spring"), (coming + 1, "Next spring"), (coming + 1, "Next summer")):
        make_session(title=title, starts_at=datetime(year, 4 if "spring" in title.lower() else 7, 1, 10, tzinfo=ZoneInfo("Europe/Zurich")))
    html = sessions_list(admin_client)
    for year in (coming, coming + 1):
        assert f'<a href="?starts_at__year={year}">{year}</a>' in html
    assert listed_titles(sessions_list(admin_client, f"?starts_at__year={coming + 1}")) == ["Next spring", "Next summer"]


def test_the_order_costs_no_query(admin_client, django_assert_num_queries):
    """Eight, in its own order and sorted by a heading (Ruling 3152d): the login's session and
    user, the category filter's choices, the two counts, the rows, and the date hierarchy's two."""
    for hours in (-48, -1, 24, 72):
        at_hours(hours)
    sessions_list(admin_client)  # warm the caches
    for query in ("", "?o=2"):
        with django_assert_num_queries(8):
            sessions_list(admin_client, query)


def category_filter(html):
    part = html[html.index('<details data-filter-title="categories"'):]
    return part[: part.index("</details>")]


def test_the_category_filter_ends_with_no_category(admin_client):
    from signups.models import Category

    toddlers = Category.objects.create(name="Toddlers")
    at_hours(24, title="Gym").categories.add(toddlers)
    at_hours(48, title="Free")
    choices = re.findall(r'<a href="([^"]+)">([^<]+)</a>', category_filter(sessions_list(admin_client)))
    # The query strings are Django's as before; only the last choice's words change.
    assert choices == [("?", "All"), (f"?categories__id__exact={toddlers.pk}", "Toddlers"),
                       ("?categories__isnull=True", "No category")]
    assert listed_titles(sessions_list(admin_client, "?categories__isnull=True")) == ["Free"]


def test_the_category_filter_says_ohne_kategorie_in_german(admin_client):
    from signups.models import Category

    # Django leaves the filter out without a category to choose; the German title is «Kategorien».
    at_hours(24, title="Gym").categories.add(Category.objects.create(name="Kleinkinder"))
    at_hours(48, title="Free")
    html = sessions_list(admin_client, headers=DE)
    part = html[html.index('<details data-filter-title="Kategorien"'):]
    choices = re.findall(r'<a href="([^"]+)">([^<]+)</a>', part[: part.index("</details>")])
    assert choices[-1] == ("?categories__isnull=True", "Ohne Kategorie")


# ---- task 5: the attendance list (Rulings 3106-3108, 3126-3129, 3126b) ----

def crumbs_text(html) -> str:
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', html, re.S).group(1)
    return " ".join(re.sub(r"<[^>]+>", " ", crumbs).split()).replace("&rsaquo;", "›")


def crumb_links(html) -> list[tuple[str, str]]:
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', html, re.S).group(1)
    return re.findall(r'<a href="([^"]+)">([^<]+)</a>', crumbs)


def attendance_page(client, session, headers=EN):
    return page(client, reverse("admin:signups_session_attendance", args=[session.pk]), headers)


def test_the_attendance_list_shows_the_way_back_through_the_programme(admin_client):
    s = make_session(title="Eltern-Kind-Turnen")
    html = attendance_page(admin_client, s)
    assert crumbs_text(html) == "Home › Programme › Sessions › Eltern-Kind-Turnen › Attendance list"
    assert crumb_links(html) == [
        (reverse("admin:index"), "Home"),
        (reverse("admin:app_list", kwargs={"app_label": "signups"}), "Programme"),
        (reverse("admin:signups_session_changelist"), "Sessions"),
        (reverse("admin:signups_session_change", args=[s.pk]), "Eltern-Kind-Turnen"),
    ]


def test_the_note_and_call_off_pages_show_the_programme_too(admin_client):
    """Ruling 3126b; the several-sessions call-off page shares the template."""
    from tests.factories import make_signup

    s = make_session(title="Forest afternoon")
    make_signup(s)
    programme = (reverse("admin:app_list", kwargs={"app_label": "signups"}), "Programme")
    note = page(admin_client, reverse("admin:signups_session_note", args=[s.pk]))
    assert crumbs_text(note).startswith("Home › Programme › Sessions › Forest afternoon")
    assert crumb_links(note)[1] == programme
    cancel = page(admin_client, reverse("admin:signups_session_cancel", args=[s.pk]))
    assert crumbs_text(cancel) == "Home › Programme › Sessions › Forest afternoon › Call off"
    assert crumb_links(cancel)[1] == programme


def test_the_attendance_list_says_what_it_is_once(admin_client):
    """h1 «Attendance list», h2 the session, on screen and on paper; the tab title and the
    last crumb follow (Ruling 3127)."""
    s = make_session(title="Forest afternoon")
    html = attendance_page(admin_client, s)
    assert "<h1>Attendance list</h1>" in html and "<h2>Forest afternoon</h2>" in html
    assert html.count("Attendance list") == 3  # the tab title, the last crumb, the h1
    assert "<h1>Attendance</h1>" not in html and "<h2>Attendance list</h2>" not in html
    assert re.search(r"<title>Forest afternoon \| Attendance list \| ", html)
    assert html.index("<h1>Attendance list</h1>") < html.index("<h2>Forest afternoon</h2>")


def test_the_attendance_list_in_german(admin_client):
    s = make_session(title="Waldtag")
    html = attendance_page(admin_client, s, DE)
    assert "<h1>Anwesenheitsliste</h1>" in html and "<h2>Waldtag</h2>" in html
    assert crumbs_text(html) == "Start › Programm › Anlässe › Waldtag › Anwesenheitsliste"


def attendance_css(html) -> tuple[str, str]:
    [css] = [c for c in re.findall(r"<style>(.*?)</style>", html, re.S) if ".attendance-table" in c]
    screen, printed = css.split("@media print{", 1)
    return screen, printed


TOTAL_LINE = ".attendance-table tfoot th,.attendance-table tfoot td{border:0;border-top:1px solid var(--border-color)}"
TOTAL_PRINTED = ".attendance-table tfoot th,.attendance-table tfoot td{border:1px solid #000}"
PRINT_BUTTON = ".button[data-print]{box-sizing:border-box;min-block-size:44px;height:auto;line-height:1.25;padding:10px 15px}"


def test_the_total_rows_line_runs_the_full_width_on_screen_and_in_print(admin_client):
    from tests.factories import make_signup

    s = make_session()
    make_signup(s)
    screen, printed = attendance_css(attendance_page(admin_client, s))
    assert screen.count(TOTAL_LINE) == 1
    # In print every cell keeps its black frame: a later rule of the same weight.
    assert printed.count(TOTAL_PRINTED) == 1
    assert printed.index(".attendance-table,.attendance-table th,.attendance-table td{border:1px solid #000;") \
        < printed.index(TOTAL_PRINTED)
    # The pinned rules stay as they were.
    assert ".attendance-table tfoot th,.attendance-table tfoot td{padding:8px;font-size:.8125rem;font-weight:600;color:var(--body-fg)}" in screen
    assert ".attendance-table tfoot th,.attendance-table tfoot td{color:#000}" in printed
    assert ".attendance-no-shows .button{box-sizing:border-box;min-block-size:44px;" in screen


def test_the_print_button_is_44px_like_the_here_buttons(admin_client):
    s = make_session()
    html = attendance_page(admin_client, s)
    screen, _printed = attendance_css(html)
    assert screen.count(PRINT_BUTTON) == 1
    assert '<button type="button" class="button" data-print hidden>Print</button>' in html
