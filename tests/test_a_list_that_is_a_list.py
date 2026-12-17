"""Round 91, a list that is a list: the compact row on a phone, the home page's series row in
one row, the session page's «Other dates» in one row, the year on a chip only a year or more
away, and the sign-up bar that leaves no band (Rulings 4601-4609; the builder check's 4621-4639
and the main session's 4640-4642 bind over them; built 4660a-; the code review's 4661a-4661d, fixed
4662a).

docs/superpowers/specs/2026-12-17-a-list-that-is-a-list-design.md
"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.template import engines
from django.utils import timezone, translation

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "signups/static/signups"
TEMPLATES = ROOT / "signups/templates/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZURICH = ZoneInfo("Europe/Zurich")
UTC = ZoneInfo("UTC")


@pytest.fixture(autouse=True)
def zurich(settings):
    settings.TIME_ZONE = "Europe/Zurich"


def at(year, month, day, hour=15, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=ZURICH)


# --- task 1: the year on a chip when it is a year or more away (Rulings 4603, 4627) ---------------

def chip(when, now):
    """What the chip of ``when`` says in English, seen at ``now``, through a template (which
    takes the local time before the filter sees it, Ruling 2952d)."""
    from unittest import mock

    with mock.patch.object(timezone, "now", lambda: now), translation.override("en"):
        return engines["django"].from_string("{% load daywords %}{{ when|chip_date }}").render({"when": when})


def test_a_chip_names_the_year_only_from_the_same_day_next_year_on():
    seen = at(2026, 12, 17, 9)
    assert chip(at(2026, 12, 24), seen) == "Thu 24 Dec"
    assert chip(at(2027, 1, 7), seen) == "Thu 7 Jan"  # next January: «Do 7.1.» (Ruling 4603)
    assert chip(at(2027, 12, 16), seen) == "Thu 16 Dec"  # the day before the same day next year
    assert chip(at(2027, 12, 17), seen) == "Fri 17 Dec 2027"
    assert chip(at(2028, 1, 1), seen) == "Sat 1 Jan 2028"


def test_seen_on_29_february_the_year_starts_on_1_march():
    seen = at(2028, 2, 29, 9)
    assert chip(at(2029, 2, 28), seen) == "Wed 28 Feb"
    assert chip(at(2029, 3, 1), seen) == "Thu 1 Mar 2029"


def test_the_local_date_decides_both_the_day_and_today():
    # 00:30 on 17 December 2027 in Zurich is still the 16th in UTC: the chip's own date is local.
    late = at(2027, 12, 17, 0, 30)
    assert late.astimezone(UTC).day == 16
    assert chip(late.astimezone(UTC), at(2026, 12, 17, 9)) == "Fri 17 Dec 2027"
    # Seen at 00:30 on 17 December 2026 in Zurich (the 16th in UTC), today is the 17th: a date on
    # 16 December 2027 is under a year away.
    early = at(2026, 12, 17, 0, 30).astimezone(UTC)
    assert early.day == 16
    assert chip(at(2027, 12, 16), early) == "Thu 16 Dec"
    # 2952d's New Year's Day: 00:30 on 1 January 2027, under a year away, names no year.
    assert chip(at(2027, 1, 1, 0, 30).astimezone(UTC), at(2026, 12, 17, 9)) == "Fri 1 Jan"
    # Ruling 4660a: a date in an earlier year keeps its year. Chips are only of dates to come
    # (4627), but the sent page's date line may be of a date gone by, and in January «Thu 31 Dec»
    # would read as the coming one.
    assert chip(at(2026, 12, 31), at(2027, 1, 2, 9)) == "Thu 31 Dec 2026"
    # Ruling 4661d: every date before today names its year, yesterday too, so a chip without one
    # means today or the coming twelve months.
    assert chip(at(2027, 1, 1), at(2027, 1, 2, 9)) == "Fri 1 Jan 2027"


def test_a_date_earlier_this_year_names_its_year():
    """Ruling 4661d: 2 December seen on 17 December is gone by; without its year it would read as
    next December's. Today itself names none."""
    seen = at(2026, 12, 17, 9)
    assert chip(at(2026, 12, 2), seen) == "Wed 2 Dec 2026"
    assert chip(at(2026, 12, 16, 23, 30), seen) == "Wed 16 Dec 2026"
    assert chip(at(2026, 12, 17, 0, 30), seen) == "Thu 17 Dec"  # today, before now
    # The local date decides: 23:30 on 16 December in Zurich, seen at 00:30 on the 17th (both the
    # 16th in UTC), is yesterday.
    assert chip(at(2026, 12, 16, 23, 30).astimezone(UTC), at(2026, 12, 17, 0, 30).astimezone(UTC)) == "Wed 16 Dec 2026"
    from unittest import mock

    with mock.patch.object(timezone, "now", lambda: seen), translation.override("de"):
        template = engines["django"].from_string("{% load daywords %}{{ when|chip_date }}")
        assert template.render({"when": at(2026, 12, 2)}) == "Mi 2.12.2026"
        assert template.render({"when": at(2026, 12, 17)}) == "Do 17.12."


def test_the_words_and_the_rule_are_where_they_were():
    source = (ROOT / "signups/templatetags/daywords.py").read_text(encoding="utf-8")
    assert 'pgettext("date chip, another year", "D j M Y")' in source
    assert "4603" in source


def test_a_german_chip_next_january_is_short():
    from unittest import mock

    with mock.patch.object(timezone, "now", lambda: at(2026, 12, 17, 9)), translation.override("de"):
        template = engines["django"].from_string("{% load daywords %}{{ when|chip_date }}")
        assert template.render({"when": at(2027, 1, 7)}) == "Do 7.1."
        assert template.render({"when": at(2028, 1, 1)}) == "Sa 1.1.2028"


# --- task 2: the compact row on a phone (Rulings 4601, 4602, 4607, 4621-4623, 4631, 4632) ---------

import re  # noqa: E402
from datetime import timedelta  # noqa: E402

from django.urls import reverse  # noqa: E402

from signups.models import Category  # noqa: E402
from tests.factories import make_picture, make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_organisers_pages_tidy import VISIT, in_chromium, needs_chromium, site  # noqa: E402

ROWS_CSS = STATIC / "rows.css"
ROWS = '<link rel="stylesheet" href="/static/signups/rows.css">'
DATES = '<link rel="stylesheet" href="/static/signups/dates.css">'
LINES = '<link rel="stylesheet" href="/static/signups/lines.css">'
# Ruling 4601's sheet, exactly (the builder may only format it), and Ruling 4660c's first line: a
# list item may be narrower than its row's tile, gap and longest word, so the list's grid column never
# grows past the screen.
RULED_ROWS = """
@media screen and (max-width: 31.99rem) {
  .session-list > li { min-width: 0; }
  .session-list .session-card { align-items: center; gap: .125rem .75rem; padding: 1rem; }
  .session-list .session-text { display: contents; }
  .session-list .date-tile { width: 3rem; padding: .3rem 0 .35rem; margin-bottom: .25rem; }
  .session-list .date-tile .wd { font-size: .6875rem; }
  .session-list .date-tile .day { font-size: 1.375rem; }
  .session-list .date-tile .mon { font-size: .75rem; }
  .session-list .session-text > strong { flex: 1 1 calc(100% - 3.75rem); margin: 0 0 .25rem; }
  .session-list .session-text > .meta { font-size: .9375rem; gap: .375rem; }
  .session-list .session-text > .chips { flex: 1 1 100%; margin-top: .375rem; }
  .session-list .session-thumb { display: none; }
}
"""


def squeezed(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.sub(r"\s*([{};])\s*", r"\1", " ".join(css.split())).strip()


def head(html: str) -> str:
    return html[:html.index("</head>")]


def get(client, path, headers=EN) -> str:
    response = client.get(path, **headers)
    assert response.status_code == 200
    return response.content.decode()


def page_url(session) -> str:
    return reverse("session_detail", args=[session.public_id])


def test_the_rows_sheet_is_the_rulings_and_small():
    assert len(ROWS_CSS.read_bytes()) <= 1000  # Ruling 4601's cap (937 as drafted; 873 with 4660c's line)
    assert squeezed(ROWS_CSS.read_text(encoding="utf-8")) == squeezed(RULED_ROWS)


def test_only_the_rows_text_gives_up_its_box_and_it_has_no_role():
    """Ruling 4622: display:contents on the row's <span class="session-text"> alone, which has no
    role, no tabindex and is no landmark, so the reading order and the link's name stay."""
    css = ROWS_CSS.read_text(encoding="utf-8")
    assert re.findall(r"([^{};]+)\{[^}]*display:\s*contents", css) == ["\n  .session-list .session-text "]
    partial = (TEMPLATES / "_session_row.html").read_text(encoding="utf-8")
    assert partial.count('<span class="session-text">') == 1 and partial.count("session-text") == 1


def a_programme():
    """Three list rows as the r15check data has them (Ruling 4601's table), from 4 March 2030."""
    music = Category.objects.create(name="Music", colour="green", order=1)
    gym = make_session(title="Parent and child gym", place="Gym, Sonnenberg school", is_example=True,
                       fee_text="CHF 5 a family, cash at the door", max_people=20, starts_at=at(2030, 3, 4, 9),
                       ends_at=at(2030, 3, 4, 10, 30))
    forest = make_session(title="Forest afternoon with a fire", place="Forest hut by the pond", fee_text="Free",
                          max_people=15, starts_at=at(2030, 3, 6, 13), ends_at=at(2030, 3, 6, 16))
    forest.categories.set([music])
    full = make_session(title="Playgroup Sonnenberg – winter get-together with a snack for all",  # 60 characters
                        place="Parish hall, room 2", max_people=7, starts_at=at(2030, 3, 9, 8),
                        ends_at=at(2030, 3, 9, 10))
    make_signup(full, adults=3, children=4)
    for session in (gym, forest, full):
        make_picture(session)
    return gym, forest, full


@pytest.fixture
def on_4_march_2030(monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: at(2030, 3, 4, 8))


@pytest.mark.parametrize("layout, sessions, linked", [
    ("list", True, True), ("list", False, False), ("cards", True, False), ("cards", False, False)])
def test_the_home_page_links_the_sheet_where_list_rows_are(client, on_4_march_2030, layout, sessions, linked):
    set_appearance(layout=layout)
    if sessions:
        a_programme()
    for path in ("/", "/?category=music"):
        html = get(client, path)
        if path != "/" and not sessions:
            continue  # no category without sessions
        assert head(html).count(ROWS) == html.count("rows.css") == linked, (path, layout)
        if linked:
            # In the slot cards.css has: first in the scripts block, right after lines.css.
            assert f"{LINES}\n  {ROWS}" in html


def test_a_spotlight_alone_is_no_list(client, on_4_march_2030):
    make_session(title="Lantern evening", spotlight=True, starts_at=at(2030, 3, 6))
    html = get(client, "/")
    assert 'class="spotlight' in html and "session-list" not in html and "rows.css" not in html


@pytest.mark.parametrize("layout, linked", [("list", True), ("cards", False)])
def test_the_editors_home_preview_links_it_with_list_rows(on_4_march_2030, admin_client, layout, linked):
    from tests.test_preview_home import get as get_preview

    a_programme()
    set_appearance(layout=layout)
    html = get_preview(admin_client, mode="light", layout=layout)
    assert html.count('<ul class="session-list') >= 1
    assert head(html).count(ROWS) == html.count("rows.css") == linked


def test_a_session_page_links_it_on_its_own_line_after_dates_with_more_sessions(client, on_4_march_2030):
    gym, forest, full = a_programme()
    for n in range(1, 4):  # a kind of four: «Other dates» and dates.css
        make_session(title=forest.title, place=forest.place, fee_text="Free", max_people=15,
                     starts_at=forest.starts_at + timedelta(weeks=n),
                     ends_at=forest.ends_at + timedelta(weeks=n)).categories.set(forest.categories.all())
    html = get(client, reverse("session_detail", args=[forest.public_id]))
    assert 'class="more-sessions"' in html and head(html).count(ROWS + "\n") == html.count("rows.css") == 1
    assert f"{DATES}\n{ROWS}\n" in html
    html = get(client, reverse("session_detail", args=[gym.public_id]))
    assert "dates.css" not in html and head(html).count(ROWS + "\n") == html.count("rows.css") == 1


def test_a_session_page_without_more_sessions_and_the_preview_have_none(on_4_march_2030, client, admin_client):
    from tests.test_preview_home import get as get_preview

    session = make_session(title="Lantern evening", starts_at=at(2030, 3, 6))
    html = get(client, reverse("session_detail", args=[session.public_id]))
    assert "more-sessions" not in html and "rows.css" not in html
    make_session(title="Singing", starts_at=at(2030, 3, 7))
    assert "rows.css" in get(client, reverse("session_detail", args=[session.public_id]))
    assert "rows.css" not in get_preview(admin_client, mode="light", page="session")


def test_the_session_template_s_line(client):
    source = (TEMPLATES / "session_detail.html").read_text(encoding="utf-8")
    dates_line = ("{% if other_dates and not preview_mode %}<link rel=\"stylesheet\" href=\"{% static 'signups/dates.css' %}\">\n"
                  "{% endif %}")
    rows_line = ("{% if more_sessions and not preview_mode %}<link rel=\"stylesheet\" href=\"{% static 'signups/rows.css' %}\">\n"
                 "{% endif %}")
    assert source.count(dates_line + rows_line) == 1


# What Chromium draws of each list row (the .session-card link), and which pictures it fetched.
ROWS_SEEN = r"""async () => {
  await new Promise((done) => setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(done)), 300));
  const cards = [...document.querySelectorAll(".session-list .session-card")].map((card) => {
    const box = card.getBoundingClientRect(), tile = card.querySelector(".date-tile").getBoundingClientRect();
    const title = card.querySelector("strong").getBoundingClientRect(), thumb = card.querySelector(".session-thumb");
    return { height: box.height, tileRight: tile.right, titleLeft: title.left, titleTop: title.top, tileTop: tile.top,
      thumb: thumb && getComputedStyle(thumb).display, thumbWidth: thumb && thumb.getBoundingClientRect().width,
      thumbHeight: thumb && thumb.getBoundingClientRect().height };
  });
  const root = document.documentElement;
  return { cards, sideways: root.scrollWidth > root.clientWidth, page: root.scrollHeight,
    fetched: performance.getEntriesByType("resource").map((entry) => entry.name).filter((name) => name.includes("/picture/")) };
}"""
# Ruling 4621 (4641): every row at most this tall, Standard headings.
LIMITS = {(390, "standard"): 265, (390, "larger"): 340, (320, "standard"): 330, (320, "larger"): 400}


@needs_chromium
def test_on_a_phone_a_row_is_compact_without_its_picture(client, on_4_march_2030):
    a_programme()
    sites = {}
    for text in ("standard", "larger"):
        set_appearance(text_size=text)
        sites[text] = site(client, ["/"], DE)
    visits = [{"site": text, "url": "/", "width": width, "measure": ROWS_SEEN} for text in sites for width in (320, 390)]
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        where = (visit["site"], visit["width"])
        assert len(seen["cards"]) == 3 and not seen["sideways"], (where, seen)
        for card in seen["cards"]:
            assert card["height"] <= LIMITS[(visit["width"], visit["site"])], (where, card)
            assert card["thumb"] == "none" and card["titleLeft"] >= card["tileRight"], (where, card)
            assert card["titleTop"] < card["tileTop"] + 24, (where, card)  # beside the tile, not under it
        assert seen["fetched"] == [], (where, seen["fetched"])  # a hidden lazy picture is not fetched (4602)


# Ruling 4660c: titles with long words never widen the list past the screen, with round 88's
# headings and Larger text (the longest word set the row's narrowest width: tile, gap and word).
LONG_TITLES = ("Generalversammlung des Familienvereins mit Rückblick, Wahlen und Apéro im Familienzentrum",
               "Kinderkleiderbörsenvorbereitungsnachmittag mit Znüni")
WIDTHS = r"""async () => {
  await document.fonts.ready;
  const root = document.documentElement;
  return { sideways: root.scrollWidth - root.clientWidth, items: [...document.querySelectorAll(".session-list > li")]
    .map((li) => li.getBoundingClientRect().width - li.parentElement.getBoundingClientRect().width) };
}"""


@needs_chromium
def test_long_words_never_widen_the_list_past_the_screen(client, on_4_march_2030):
    gym, forest, full = a_programme()
    for title, day in zip(LONG_TITLES, (5, 7)):
        make_session(title=title, place="Familienzentrum Sonnenberg-Ost", starts_at=at(2030, 3, day))
    sites, visits = {}, []
    for style in ("standard", "large", "capitals"):
        for text in ("standard", "larger"):
            set_appearance(heading_style=style, text_size=text, font="classic", heading_font="same")
            sites[f"{style} {text}"] = site(client, ["/", page_url(forest)], DE)
            visits += [{"site": f"{style} {text}", "url": url, "width": width, "measure": WIDTHS}
                       for url in ("/", page_url(forest)) for width in (320, 390)]
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        where = (visit["site"], visit["url"], visit["width"])
        assert seen["sideways"] <= 0 and len(seen["items"]) >= 3 and max(seen["items"]) <= 0.5, (where, seen)


@needs_chromium
def test_from_32rem_the_row_is_as_before_with_its_square(client, on_4_march_2030):
    a_programme()
    visits = [{"site": "de", "url": "/", "width": 600, "measure": ROWS_SEEN}]
    (seen,) = in_chromium({"de": site(client, ["/"], DE)}, visits)
    for card in seen["cards"]:
        assert card["thumb"] == "block" and card["thumbWidth"] == card["thumbHeight"] == 88, card  # 5.5rem
    assert len(seen["fetched"]) == 3


# Ruling 4660b: round 88's fifteen-letter word (4329) stays whole in a compact row's title at
# 320 px as a phone draws it, its scrollbar over the page (Chromium's own default here, not the
# classic 15 px bar test_organisers_pages_tidy shows), in the four fonts and the three styles.
PHONE = VISIT.replace('chromium.launch({ ignoreDefaultArgs: ["--hide-scrollbars"] })', "chromium.launch()")
WORD_LINES = r"""async () => {
  await document.fonts.ready;
  return [...document.querySelectorAll(".session-list .session-card strong")].map((title) => {
    const range = document.createRange();
    range.selectNodeContents(title);
    const tops = new Set([...range.getClientRects()].filter((r) => r.width > 0).map((r) => Math.round(r.top)));
    const tile = title.closest(".session-card").querySelector(".date-tile").getBoundingClientRect();
    return { typed: title.textContent.trim(), lines: tops.size, width: title.getBoundingClientRect().width,
      beside: title.getBoundingClientRect().left >= tile.right, window: document.documentElement.clientWidth };
  });
}"""


def on_a_phone(sites, visits) -> list:
    import json
    import subprocess

    assert PHONE.count("chromium.launch()") == 1
    out = subprocess.run(["node", "-e", PHONE], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@needs_chromium
def test_on_a_phone_a_fifteen_letter_title_stays_whole_beside_the_tile(client, on_4_march_2030):
    for n in range(2):
        make_session(title="Kinderflohmarkt", place="Schulhof", starts_at=at(2030, 3, 6 + n * 3))
    sites, visits = {}, []
    for style in ("standard", "large", "capitals"):
        for font in ("standard", "rounded", "classic", "modern", "legible"):
            set_appearance(heading_style=style, font=font, heading_font="same")
            sites[f"{style} {font}"] = site(client, ["/"], DE)
            visits.append({"site": f"{style} {font}", "url": "/", "width": 320, "measure": WORD_LINES})
    for visit, seen in zip(visits, on_a_phone(sites, visits)):
        assert len(seen) == 2, visit
        for title in seen:
            assert title["window"] == 320 and title["beside"] and title["lines"] == 1, (visit["site"], title)


# --- task 3: the home page's series row, two chips and «All N dates» (Rulings 4604, 4628) ---------

from html import unescape  # noqa: E402

CHIP = re.compile(r'<a class="date-chip[^"]*"[^>]*>.*?</a>', re.S)
SERIES = re.compile(r'<div class="more-dates">.*?</ul>\s*</div>', re.S)


def visible(chip: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", re.sub(r'<span class="vh">.*?</span>', "", chip, flags=re.S))).split())


def a_series(count, first=None, **values):
    """``count`` dates of one kind, a week apart, from Thursday 7 March 2030 at 15:00."""
    first = first or at(2030, 3, 7)
    return [make_session(**{"title": "Forest afternoon", "place": "Forest hut", **values,
                            "starts_at": first + timedelta(weeks=n), "ends_at": first + timedelta(weeks=n, hours=2)})
            for n in range(count)]


def test_up_to_three_further_dates_are_all_chips(client, on_4_march_2030):
    sessions = a_series(4)
    (block,) = SERIES.findall(get(client, "/"))
    found = CHIP.findall(block)
    assert [visible(chip) for chip in found] == ["Thu 14 Mar", "Thu 21 Mar", "Thu 28 Mar"]
    assert "date-more" not in block and [re.search(r'href="([^"]+)"', c).group(1) for c in found] == [
        page_url(s) for s in sessions[1:]]


@pytest.mark.parametrize("count", [5, 12])
def test_more_than_three_are_two_chips_and_all_n_dates(client, on_4_march_2030, count):
    sessions = a_series(count)
    (block,) = SERIES.findall(get(client, "/"))
    found = CHIP.findall(block)
    assert [visible(chip) for chip in found] == ["Thu 14 Mar", "Thu 21 Mar", f"All {count - 1} dates"]
    assert found[2] == (f'<a class="date-chip date-more" href="{page_url(sessions[0])}?dates=all#other-dates">'
                        f"All {count - 1} dates</a>")
    assert block.count("<li>") == 3 and 'id="s-' not in block
    # That page's own «All N dates» says the same number, open (Ruling 3452d).
    target = get(client, f"{page_url(sessions[0])}?dates=all")
    if count - 1 > 4:
        assert f'<details class="all-dates" open>' in target and f">All {count - 1} dates</summary>" in target
    else:
        assert "<details" not in target and target.count('class="date-chip"') == count - 1  # Ruling 4628


def test_with_the_card_under_way_it_leads_to_the_next_date_and_counts_one_fewer(client):
    now = timezone.now().replace(microsecond=0)
    start = timezone.localtime(now - timedelta(minutes=30))
    sessions = a_series(12, first=start)
    (block,) = SERIES.findall(get(client, "/"))
    more = CHIP.findall(block)[-1]
    assert more == f'<a class="date-chip date-more" href="{page_url(sessions[1])}?dates=all#other-dates">All 10 dates</a>'
    assert ">All 10 dates</summary>" in get(client, f"{page_url(sessions[1])}?dates=all")


def test_with_the_overview_the_third_date_on_lands_on_the_all_chip(client, on_4_march_2030):
    sessions = a_series(12)
    set_appearance(month_overview=True)
    html = get(client, "/")
    (block,) = SERIES.findall(html)
    found = CHIP.findall(block)
    assert [re.search(r' id="([^"]+)"', chip).group(1) for chip in found[:2]] == [
        f"s-{s.public_id}" for s in sessions[1:3]]
    last = re.search(r'<li>((?:<span id="[^"]+"></span>)*)\s*<a class="date-chip date-more"', block)
    assert re.findall(r'id="([^"]+)"', last.group(1)) == [f"s-{s.public_id}" for s in sessions[3:]]
    for anchor in re.findall(r'href="#(s-[^"]+)"', html):
        assert html.count(f'id="{anchor}"') == 1, anchor


def test_the_spotlights_date_keeps_its_id_on_the_spotlight(client, on_4_march_2030):
    sessions = a_series(12)
    sessions[5].spotlight = True
    sessions[5].save()
    set_appearance(month_overview=True)
    html = get(client, "/")
    assert html.count(f'id="s-{sessions[5].public_id}"') == 1
    assert f'<span id="s-{sessions[5].public_id}"></span>' not in html


@pytest.mark.parametrize("count", [6, 12])
def test_with_the_spotlight_on_the_first_date_all_n_dates_counts_what_its_page_counts(client, on_4_march_2030, count):
    """Ruling 4661a: the spotlight on a series' first date takes it out of the list, so the card is
    the second date's and its chips start at the third; «All N dates» leads to the second date's
    page and says the number that page says, the spotlight's date among them."""
    sessions = a_series(count)
    sessions[0].spotlight = True
    sessions[0].save()
    (block,) = SERIES.findall(get(client, "/"))
    found = CHIP.findall(block)
    assert [visible(chip) for chip in found] == ["Thu 21 Mar", "Thu 28 Mar", f"All {count - 1} dates"]
    href = re.search(r'href="([^"]+)"', found[2]).group(1)
    assert href == f"{page_url(sessions[1])}?dates=all#other-dates"
    target = get(client, href.removesuffix("#other-dates"))
    assert f'<details class="all-dates" open>' in target and f">All {count - 1} dates</summary>" in target


def test_picture_cards_have_the_same_series_row(client, on_4_march_2030):
    sessions = a_series(12)
    make_picture(sessions[0])
    set_appearance(layout="cards")
    (block,) = SERIES.findall(get(client, "/"))
    assert [visible(chip) for chip in CHIP.findall(block)] == ["Thu 14 Mar", "Thu 21 Mar", "All 11 dates"]


def test_the_german_home_page_says_alle_11_termine(client, on_4_march_2030):
    """Ruling 4609: the existing words, «Alle %(count)s Termine», no new msgid."""
    a_series(12)
    (block,) = SERIES.findall(get(client, "/", DE))
    assert [visible(chip) for chip in CHIP.findall(block)] == ["Do 14.3.", "Do 21.3.", "Alle 11 Termine"]


def test_the_partial_reuses_the_words_with_a_comment_and_drops_more():
    partial = (TEMPLATES / "_more_dates.html").read_text(encoding="utf-8")
    assert "+{{ count }} more" not in partial and "4604" in partial
    words = "All {{ count }} dates{% plural %}All {{ count }} dates{% endblocktranslate %}"
    assert partial.count(words) == 2  # the home page's chip and the session page's summary
    assert re.search(r"\{# Translators: on the home page, the last chip under a card when it shows only the first "
                     r"two further dates: a link to every date, e\.g\. \"All 11 dates\"\. #\}\n", partial)


# --- task 4: «Other dates» in one row, and the home page's «All N dates» chip (Rulings 4605, 4629) ---

DATES_CSS = STATIC / "dates.css"
# Ruling 4605's block, with 4629's 20rem step for 4605's 17.5rem.
RULED_DATES = """
#other-dates:has(details) { display: flex; flex-wrap: wrap; align-items: center; gap: .25rem .5rem; }
#other-dates:has(details) > .dates-label, .all-dates[open] { flex: 1 0 100%; margin: 0; }
.date-more, .all-dates summary { max-width: 6.5rem; white-space: normal; text-align: center; }
.all-dates summary { display: list-item; align-content: center; cursor: pointer; }
.all-dates[open] summary { margin: .25rem 0 .5rem; }
.more-dates:has(.all-dates[open]) > .dates { display: none; }
@container (width < 40rem) { #other-dates:has(details) > ul > :nth-child(4) { display: none; } }
@container (width < 30rem) { #other-dates:has(details) > ul > :nth-child(3) { display: none; } }
@container (width < 20rem) { #other-dates:has(details) > ul > :nth-child(2) { display: none; } }
"""


def test_the_dates_sheet_has_the_one_row_block_and_stays_small():
    css = DATES_CSS.read_text(encoding="utf-8")
    assert len(DATES_CSS.read_bytes()) <= 2400  # Ruling 4605 (2000 before)
    assert squeezed(RULED_DATES) in squeezed(css)
    assert "line-height: 2.3" not in css and "17.5rem" not in css  # 1963's summary line; 4629's step


# Where «Other dates»' row is drawn: its chips, «All N dates», and after opening it.
OTHER_ROW = r"""async () => {
  const frames = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  await document.fonts.ready;
  const box = (el) => { const { top, bottom, left, right } = el.getBoundingClientRect(); return { top, bottom, left, right }; };
  const block = document.getElementById("other-dates"), row = block.querySelector(":scope > .dates");
  const shown = (list) => [...list.querySelectorAll(":scope > li")].filter((li) => li.getClientRects().length).map(box);
  const summary = block.querySelector("summary"), root = document.documentElement;
  const seen = { box: block.clientWidth, rem: parseFloat(getComputedStyle(root).fontSize), row: shown(row),
    summary: summary && box(summary), height: block.getBoundingClientRect().height,
    sideways: root.scrollWidth > root.clientWidth };
  if (summary) {
    summary.click();
    await frames();
    seen.openRow = shown(row).length;
    seen.all = shown(block.querySelector("details .dates")).length;
    seen.allTop = block.querySelector("details .dates").getBoundingClientRect().top;
    seen.label = box(block.querySelector(".dates-label"));
    seen.summaryOpen = box(summary);
  }
  return seen;
}"""


def one_row(items) -> bool:
    """Every item beside every other: each starts above where every other ends."""
    return max(item["top"] for item in items) < min(item["bottom"] for item in items)


@needs_chromium
@pytest.mark.parametrize("language", ["de", "en"])
def test_the_other_dates_are_one_row_with_all_n_dates_at_its_end(client, on_4_march_2030, language):
    sessions = a_series(12, max_people=10, description="Bring boots.")
    url = page_url(sessions[0])
    sites = {}
    for text in ("standard", "larger"):
        set_appearance(text_size=text)
        sites[text] = site(client, [url], {"HTTP_ACCEPT_LANGUAGE": language})
    widths = (320, 360, 375, 390, 412, 430, 600, 1280)
    visits = [{"site": text, "url": url, "width": width, "measure": OTHER_ROW} for text in sites for width in widths]
    for visit, seen in zip(visits, on_a_phone(sites, visits)):  # Ruling 4660d: as a phone draws it
        where = (language, visit["site"], visit["width"])
        rem, room = seen["rem"], seen["box"]
        assert not seen["sideways"], where
        chips = 1 if room < 20 * rem else 2 if room < 30 * rem else 3 if room < 40 * rem else 4
        assert len(seen["row"]) == chips, (where, seen)
        assert one_row(seen["row"] + [seen["summary"]]) and seen["summary"]["left"] > seen["row"][-1]["right"], (where, seen)
        assert seen["height"] <= (82 if visit["site"] == "standard" else 92), (where, seen["height"])  # 130 before
        # Open, «All 11 dates» stands in for the row, under the label.
        assert seen["openRow"] == 0 and seen["all"] == 11, where
        assert seen["label"]["bottom"] <= seen["summaryOpen"]["top"] < seen["allTop"], where


# The home page's series row: its chips' boxes, «All N dates» last.
SERIES_ROW = r"""async () => {
  await document.fonts.ready;
  const box = (el) => { const { top, bottom, left, right } = el.getBoundingClientRect(); return { top, bottom, left, right }; };
  const row = document.querySelector(".more-dates > .dates"), root = document.documentElement;
  const more = row.querySelector(".date-more");
  return { items: [...row.querySelectorAll(":scope > li")].map((li) => box(li.querySelector("a"))), height: row.getBoundingClientRect().height,
    lines: Math.round((more.clientHeight - parseFloat(getComputedStyle(more).paddingTop)
      - parseFloat(getComputedStyle(more).paddingBottom)) / parseFloat(getComputedStyle(more).lineHeight)),
    sideways: root.scrollWidth > root.clientWidth };
}"""


@needs_chromium
@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_home_series_row_is_one_row_in_german(client, on_4_march_2030, layout):
    a_series(12, max_people=10)
    sites = {}
    for text in ("standard", "larger"):
        set_appearance(text_size=text, layout=layout)
        sites[text] = site(client, ["/"], DE)
    widths = (320, 360, 390, 430, 600, 1024, 1280)
    visits = [{"site": text, "url": "/", "width": width, "measure": SERIES_ROW} for text in sites for width in widths]
    wrapped = []
    for visit, seen in zip(visits, on_a_phone(sites, visits)):  # Ruling 4660d: as a phone draws it
        where = (layout, visit["site"], visit["width"])
        assert len(seen["items"]) == 3 and not seen["sideways"], (where, seen)
        assert seen["lines"] <= 2, (where, seen)  # «Alle 11 Termine» wraps like a date chip
        if not one_row(seen["items"]):
            wrapped.append(where[1:])
    # Two rows, the fallback: Larger text at 320 (Ruling 4604); and with picture cards where a column
    # is narrower than the row (Ruling 4660e): two 276 px columns at 600 under the row's 284, three
    # 317 px columns at 1024 with Larger text under its 319.
    expected = [("standard", 600), ("larger", 320), ("larger", 1024)] if layout == "cards" else [("larger", 320)]
    assert wrapped == expected, wrapped


# --- task 5: the bar is fixed and leaves no band (Rulings 4606, 4624-4626, 4660f) ---------------

BAR_CSS = STATIC / "signup-bar.css"
# The whole sheet, as the rows' sheet is checked (Ruling 4661c): Ruling 4606's block, and what it
# keeps, hidden from 48rem and in print, the coloured header's ring (723), forced colours.
RULED_BAR = """
@media (max-width: 47.99rem) {
  html { scroll-padding-bottom: 5rem; }
  .site-footer { padding-bottom: calc(5rem + env(safe-area-inset-bottom)); }
  .signup-bar {
    --r: min(var(--radius-button), var(--radius));
    position: fixed; inset: auto max(1rem, (100% - var(--col)) / 2) 0; z-index: 1; width: auto;
    padding-bottom: calc(.625rem + env(safe-area-inset-bottom));
    border-radius: var(--r) var(--r) 0 0;
    box-shadow: 0 -2px 12px rgb(0 0 0 / .12);
  }
}
@media (min-width: 48rem), print { .signup-bar { display: none; } }
.signup-bar:focus-visible { outline: 3px solid var(--on-accent); outline-offset: -.35rem; }
@media (forced-colors: active) {
  .signup-bar { color: ButtonText; background: ButtonFace; border: 2px solid ButtonText; }
}
"""


def test_the_bar_sheet_is_the_rulings_and_small():
    """Ruling 4661c: the whole sheet, comments squeezed out, so an added rule fails here without
    Chromium (its SHA pin went in round 91, Ruling 4626)."""
    assert len(BAR_CSS.read_bytes()) <= 1100  # Ruling 4626 (1,036 as drafted)
    assert squeezed(BAR_CSS.read_text(encoding="utf-8")) == squeezed(RULED_BAR)
    assert "viewport-fit" not in (TEMPLATES / "base.html").read_text(encoding="utf-8")  # Ruling 4624a


# The bar at the landing, with the form in view, and at the page's end: its box, whether it shows,
# the gap from the last thing above the form to the form, and the footer's last link.
BAR_SEEN = r"""async () => {
  const frames = () => new Promise((done) => setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(done)), 60));
  await document.fonts.ready;
  await frames();
  const bar = document.querySelector(".signup-bar"), form = document.getElementById("signup");
  const main = document.querySelector("main"), root = document.documentElement;
  const box = (el) => { const { top, bottom, left, right, width, height } = el.getBoundingClientRect(); return { top, bottom, left, right, width, height }; };
  const above = [...document.querySelector(".before-signup").children].filter((el) => getComputedStyle(el).position !== "fixed");
  const formTop = () => form.getBoundingClientRect().top + scrollY;
  const style = getComputedStyle(main);
  const seen = { height: innerHeight, width: root.clientWidth, formTop: formTop(),
    gap: form.getBoundingClientRect().top - above[above.length - 1].getBoundingClientRect().bottom,
    column: [main.getBoundingClientRect().left + parseFloat(style.paddingLeft), main.getBoundingClientRect().right - parseFloat(style.paddingRight)],
    landing: { bar: box(bar), shown: getComputedStyle(bar).visibility === "visible" } };
  form.scrollIntoView({ block: "start" });
  await frames();
  seen.atTheForm = { shown: getComputedStyle(bar).visibility === "visible", formTop: formTop() };
  scrollTo(0, root.scrollHeight);
  await frames();
  const links = document.querySelectorAll(".site-footer a");
  seen.atTheEnd = { bar: box(bar), shown: getComputedStyle(bar).visibility === "visible",
    lastLink: box(links[links.length - 1]), formBottom: form.getBoundingClientRect().bottom };
  seen.sideways = root.scrollWidth > root.clientWidth;
  scrollTo(0, 0);
  await frames();
  seen.backAtTheTop = { shown: getComputedStyle(bar).visibility === "visible", formTop: form.getBoundingClientRect().top };
  return seen;
}"""


@needs_chromium
def test_on_a_phone_the_bar_leaves_no_band_above_the_form(client, on_4_march_2030):
    session = make_session(title="Waldnachmittag mit Feuerstelle", place="Waldhütte am Weiher", max_people=15,
                           description="\n\n".join(["Bitte gute Schuhe und etwas zu trinken mitbringen."] * 12),
                           starts_at=at(2030, 3, 6, 13), ends_at=at(2030, 3, 6, 16))
    full = make_session(title="Spielgruppe", max_people=4, description=session.description, starts_at=at(2030, 3, 7))
    make_signup(full, adults=2, children=2)
    for n in range(3):
        make_session(title=f"Anderer Anlass {n}", starts_at=at(2030, 3, 10 + n))
    urls = [page_url(session), page_url(full)]
    sites = {}
    for text in ("standard", "larger"):
        set_appearance(text_size=text)
        sites[text] = site(client, urls, DE)
    visits = [{"site": text, "url": url, "width": width, "measure": BAR_SEEN}
              for text in sites for url in urls for width in (320, 390)]
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        where = (visit["site"], visit["url"], visit["width"])
        landing, end = seen["landing"], seen["atTheEnd"]
        assert not seen["sideways"], where
        # No band above the form: the capacity line's or the notice's own margin (92 px before).
        assert 0 <= seen["gap"] <= 28, (where, seen["gap"])
        # At the window's foot, inside the column; shown while the form is below.
        assert landing["shown"] and abs(landing["bar"]["bottom"] - seen["height"]) < 1, (where, landing)
        assert abs(landing["bar"]["left"] - seen["column"][0]) < 1 and abs(landing["bar"]["right"] - seen["column"][1]) < 1, (where, seen)
        # Hidden with the form in view, and nothing moved.
        assert not seen["atTheForm"]["shown"] and seen["atTheForm"]["formTop"] == seen["formTop"], (where, seen)
        # At the page's end, past the form, the bar stays hidden (Ruling 4661b; it showed again before);
        # where it would be, under the footer's last link, it is when there is no script (4660f).
        assert not end["shown"] and end["formBottom"] < 0 and end["lastLink"]["bottom"] <= end["bar"]["top"], (where, end)
        # Back at the top, the form below again: it shows.
        back = seen["backAtTheTop"]
        assert back["shown"] and back["formTop"] > seen["height"], (where, back)


# Ruling 4661b: where the bar is after jumps over the form, as the End and Home keys or a link make
# them, and after scrolling through it: from the landing to the end, back, to the form, to the end, back.
PAST_THE_FORM = r"""async () => {
  const frames = () => new Promise((done) => setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(done)), 60));
  const bar = document.querySelector(".signup-bar"), form = document.getElementById("signup"), root = document.documentElement;
  const at = async (y) => {
    if (y === undefined) form.scrollIntoView({ block: "start" });
    else scrollTo(0, y);
    await frames();
    const { top, bottom } = form.getBoundingClientRect();
    return { y: scrollY, top, bottom, shown: getComputedStyle(bar).visibility === "visible" };
  };
  await document.fonts.ready;
  const seen = { height: innerHeight, landing: await at(0) };
  seen.jumpedToTheEnd = await at(root.scrollHeight);
  seen.jumpedBack = await at(0);
  seen.atTheForm = await at();
  seen.atTheEnd = await at(root.scrollHeight);
  seen.backAtTheTop = await at(0);
  return seen;
}"""


@needs_chromium
def test_on_a_phone_the_bar_stays_hidden_once_the_form_has_gone_past(client, on_4_march_2030):
    """Ruling 4661b (4641 over 4660f's reading of 4625): the bar shows only while the form's top is
    below the window. Past the form it is no help, the form one short scroll up, and it would cover
    «More sessions». A jump over the form counts as much as a scroll through it, either way."""
    session = make_session(title="Waldnachmittag mit Feuerstelle", place="Waldhütte am Weiher", max_people=15,
                           description="\n\n".join(["Bitte gute Schuhe und etwas zu trinken mitbringen."] * 12),
                           starts_at=at(2030, 3, 6, 13), ends_at=at(2030, 3, 6, 16))
    for n in range(3):
        make_session(title=f"Anderer Anlass {n}", starts_at=at(2030, 3, 10 + n))
    url = page_url(session)
    visits = [{"site": "de", "url": url, "width": width, "measure": PAST_THE_FORM} for width in (320, 390)]
    for visit, seen in zip(visits, in_chromium({"de": site(client, [url], DE)}, visits)):
        below = seen["height"] + 16  # the observer's margin under the window
        for step in ("landing", "jumpedBack", "backAtTheTop"):
            assert seen[step]["top"] > below and seen[step]["shown"], (visit["width"], step, seen[step])
        assert -1 < seen["atTheForm"]["top"] < 1 and not seen["atTheForm"]["shown"], (visit["width"], seen["atTheForm"])
        for step in ("jumpedToTheEnd", "atTheEnd"):
            assert seen[step]["bottom"] < 0 and not seen[step]["shown"], (visit["width"], step, seen[step])
