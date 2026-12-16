"""Categories on the home page and the session page (Rulings 223-228, §8.2-§8.6, §8.11, §8.12)."""
import re
import zoneinfo
from datetime import datetime, timedelta
from html import unescape

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups.models import Category
from tests.factories import make_session

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ZURICH = zoneinfo.ZoneInfo("Europe/Zurich")
EMPTY = "No sessions in this category right now."


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


def future(month, day=10):
    return datetime(timezone.now().year + 2, month, day, 18, 0, tzinfo=ZURICH)


def home(client, query=""):
    response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return response.content.decode()


def row(html):
    """The filter row's links as (label, href, current), or None without a row."""
    nav = re.search(r'<nav class="category-row" aria-label="Categories">(.*?)</nav>', html, re.S)
    if nav is None:
        return None
    links = re.findall(r'<a class="category-chip" href="([^"]*)"( aria-current="page")?>(.*?)</a>', nav.group(1), re.S)
    return [(unescape(re.sub(r"<[^>]+>", "", re.sub(r"<svg.*?</svg>", "", text, flags=re.S)).strip()), unescape(href), bool(current))
            for href, current, text in links]


def titles(html):
    return re.findall(r"<strong>(.*?)</strong>", html)


def page_title(html):
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1)


def categorised(*names):
    """Categories in the given order, one session each that uses it."""
    made = []
    for order, name in enumerate(names):
        category = Category.objects.create(name=name, order=order)
        make_session(title=f"{name} session").categories.add(category)
        made.append(category)
    return made


def test_row_hidden_with_one_category_in_use(client):
    toddlers, school = Category.objects.create(name="Toddlers"), Category.objects.create(name="School")
    make_session(title="Gym").categories.add(toddlers)
    now = timezone.now()
    make_session(title="Old", starts_at=now - timedelta(days=3)).categories.add(school)
    make_session(title="Off", cancelled_at=now).categories.add(school)
    html = home(client)
    assert row(html) is None and "category-chip" not in html
    make_session(title="Lanterns").categories.add(school)
    assert row(home(client)) is not None


def test_row_lists_all_then_categories_in_order(client):
    family, toddlers, school = (
        Category.objects.create(name="Whole family", order=3),
        Category.objects.create(name="Toddlers", order=1),
        Category.objects.create(name="School children", order=2),
    )
    Category.objects.create(name="Parents", order=0)  # no coming session: no chip
    make_session(title="Gym").categories.add(family, toddlers)
    make_session(title="Lanterns").categories.add(school, family)
    assert row(home(client)) == [
        ("All", "/", True),
        ("Toddlers", "/?category=toddlers", False),
        ("School children", "/?category=school-children", False),
        ("Whole family", "/?category=whole-family", False),
    ]


FOLDED = ["ältere Kinder", "Ausflüge", "basteln", "Zoo"]  # A, A, b, Z as people read them


def same_order_categories():
    """Four categories of one order whose names a database sorts by code: Z, a, b, ä."""
    return [Category.objects.create(name=name) for name in ("Zoo", "Ausflüge", "basteln", "ältere Kinder")]


def test_row_sorts_by_order_then_folded_name(client):
    """Ruling 296: in Python, by order, then the name without accents and case."""
    made = same_order_categories()
    first = Category.objects.create(name="Zwerge", order=-1)
    for category in [*made, first]:
        make_session(title=category.name).categories.add(category)
    assert [label for label, _href, _current in row(home(client))] == ["All", "Zwerge", *FOLDED]
    # A chosen category no coming session uses takes its place in the same order.
    Category.objects.create(name="Äpfel")
    labels = [label for label, _href, _current in row(home(client, "?category=apfel"))]
    assert labels == ["All", "Zwerge", "ältere Kinder", "Äpfel", "Ausflüge", "basteln", "Zoo"]


def test_labels_sort_by_order_then_folded_name(client):
    session = make_session(title="Many")
    session.categories.add(*same_order_categories())
    session.categories.add(Category.objects.create(name="Zwerge", order=-1))
    html = home(client)
    assert labels(card(html, "Many")) == ["Zwerge", *FOLDED[:2]]
    page = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    assert labels(page) == ["Zwerge", *FOLDED]
    # The organiser's list keeps the database's order.
    assert [c.name for c in Category.objects.all()] == ["Zwerge", "Ausflüge", "Zoo", "basteln", "ältere Kinder"]


def test_row_sits_between_the_heading_and_the_list(client):
    categorised("Toddlers", "Parents")
    html = home(client)
    assert html.index("<h1>") < html.index('<nav class="category-row"') < html.index('class="session-list"')
    assert '<ul role="list">' in html.split('<nav class="category-row"', 1)[1].split("</nav>", 1)[0]


def test_chosen_chip_has_aria_current_and_check(client):
    toddlers, parents = categorised("Toddlers", "Parents")
    html = home(client)
    assert html.count('aria-current="page"') == 1
    nav = html.split('<nav class="category-row"', 1)[1].split("</nav>", 1)[0]
    assert nav.count("<svg") == 1 and nav.index("<svg") < nav.index("All</span></a>")
    html = home(client, "?category=parents")
    assert html.count('aria-current="page"') == 1
    assert [label for label, _href, current in row(html) if current] == ["Parents"]
    nav = html.split('<nav class="category-row"', 1)[1].split("</nav>", 1)[0]
    chosen = re.search(r'<a [^>]*aria-current="page">(.*?)</a>', nav, re.S).group(1)
    assert '<svg class="icon"' in chosen and 'aria-hidden="true"' in chosen and "M20 6 9 17l-5-5" in chosen
    assert nav.count("<svg") == 1


def test_filter_shows_only_that_categorys_sessions(client):
    toddlers, parents = categorised("Toddlers", "Parents")
    make_session(title="Both").categories.add(toddlers, parents)
    make_session(title="Neither")
    assert titles(home(client, "?category=toddlers")) == ["Toddlers session", "Both"]
    assert sorted(titles(home(client))) == ["Both", "Neither", "Parents session", "Toddlers session"]


def test_filter_keeps_month_headings(client):
    toddlers, parents = Category.objects.create(name="Toddlers"), Category.objects.create(name="Parents")
    make_session(title="Jan toddlers", starts_at=future(1, 5)).categories.add(toddlers)
    make_session(title="Feb parents", starts_at=future(2, 5)).categories.add(parents)
    make_session(title="Mar toddlers", starts_at=future(3, 5)).categories.add(toddlers)
    html = home(client, "?category=toddlers")
    year = timezone.now().year + 2
    assert re.findall(r'<h2 class="month">(.*?)</h2>', html) == [f"January {year}", f"March {year}"]
    assert titles(html) == ["Jan toddlers", "Mar toddlers"]
    html = home(client, "?category=parents")  # one month left: no heading, as without a filter
    assert 'class="month"' not in html and titles(html) == ["Feb parents"]


def test_known_unused_category_gives_empty_state(client):
    categorised("Toddlers", "Parents")
    Category.objects.create(name="Babies", order=5)
    html = home(client, "?category=babies")
    assert EMPTY in html and titles(html) == []
    assert '<a href="/">Show all sessions</a>' in html
    assert "There are no upcoming sessions" not in html
    # The row stays, with the chosen category in its place, so families see what they chose.
    assert row(html) == [
        ("All", "/", False),
        ("Toddlers", "/?category=toddlers", False),
        ("Parents", "/?category=parents", False),
        ("Babies", "/?category=babies", True),
    ]
    assert html.count('aria-current="page"') == 1


@pytest.mark.parametrize(
    "query",
    ["?category=nope", "?category=%00", "?category=%3Cscript%3E", "?category=" + "a" * 500,
     "?category=", "?category=Toddlers", "?category=toddlers/", "?category=%C3%BC"],
    ids=["unknown", "nul", "script", "long", "empty", "capitals", "slash", "umlaut"],
)
def test_unknown_or_odd_slug_shows_all_without_error(client, query):
    categorised("Toddlers", "Parents")
    html = home(client, query)
    assert sorted(titles(html)) == ["Parents session", "Toddlers session"]
    assert [label for label, _href, current in row(html) if current] == ["All"]
    assert EMPTY not in html and "<script>" not in html
    assert "–" not in page_title(html)


def test_repeated_or_extra_parameters(client):
    categorised("Toddlers", "Parents")
    html = home(client, "?category=nope&category=parents")  # the last one counts
    assert titles(html) == ["Parents session"]
    html = home(client, "?utm_source=newsletter&category=toddlers&page=2")
    assert titles(html) == ["Toddlers session"]


def test_title_has_category(client, settings):
    settings.CLUB_NAME = "Familienzentrum"
    categorised("Toddlers", "Kids & <Teens>")
    Category.objects.create(name="Babies")
    assert "<title>Familienzentrum</title>" in home(client)
    assert "<title>Toddlers – Familienzentrum</title>" in home(client, "?category=toddlers")
    html = home(client, "?category=kids-teens")
    assert "<title>Kids &amp; &lt;Teens&gt; – Familienzentrum</title>" in html
    assert "Kids &amp; &lt;Teens&gt;</span></a>" in html and "<Teens>" not in html
    assert "<title>Babies – Familienzentrum</title>" in home(client, "?category=babies")
    assert "<title>Familienzentrum</title>" in home(client, "?category=nope")
    # The page still describes the club, not the category (§8.6).
    assert '<meta property="og:title" content="Familienzentrum">' in home(client, "?category=toddlers")


def test_category_ignored_with_one_in_use(client):
    (toddlers,) = categorised("Toddlers")
    make_session(title="Plain")
    Category.objects.create(name="Babies")
    for query in ("?category=toddlers", "?category=babies", "?category=nope"):
        html = home(client, query)
        assert row(html) is None and EMPTY not in html
        assert sorted(titles(html)) == ["Plain", "Toddlers session"]
        assert "–" not in page_title(html)


def test_language_switch_keeps_the_category(client):
    categorised("Toddlers", "Parents")
    html = home(client, "?category=toddlers")
    assert '<input type="hidden" name="next" value="/?category=toddlers">' in html


# ---- Labels (Ruling 225, §8.11) ----

def labels(fragment):
    return re.findall(r'<span class="category-label" role="listitem">([^<]+)</span>', fragment)


def card(html, title):
    return html.split(f"<strong>{title}</strong>", 1)[1].split("</a>", 1)[0]


def test_labels_max_three_plus_n(client):
    names = ["Toddlers", "School children", "Whole family", "Parents", "Outdoors"]
    cats = [Category.objects.create(name=name, order=n) for n, name in enumerate(names)]
    make_session(title="Many").categories.add(*cats)
    make_session(title="Four").categories.add(*cats[:4])
    make_session(title="Three").categories.add(*cats[:3])
    make_session(title="One").categories.add(cats[4])
    make_session(title="None")
    html = home(client)
    more = '<span class="category-label" role="listitem"><span aria-hidden="true">+{n}</span><span class="vh">{n} more</span></span>'
    many = card(html, "Many")
    assert labels(many) == names[:3] and more.format(n=2) in many
    assert labels(card(html, "Four")) == names[:3] and more.format(n=1) in card(html, "Four")
    assert labels(card(html, "Three")) == names[:3] and 'aria-hidden="true">+' not in card(html, "Three")
    assert labels(card(html, "One")) == ["Outdoors"]
    assert '<span class="categories" role="list">' in many and 'class="categories"' not in card(html, "None")


def test_labels_sit_after_the_meta_lines_and_before_the_chips(client):
    toddlers, parents = categorised("Toddlers", "Parents")
    session = make_session(title="Full", max_people=4)
    session.categories.add(parents)
    gym = card(home(client), "Full")
    assert gym.rindex('class="meta"') < gym.index('class="categories"') < gym.index('class="chips"')
    assert 'class="category-label" role="listitem">Parents</span>' in gym
    assert "<a" not in gym.split('class="categories"', 1)[1]  # plain text: the card is the link


def test_labels_on_session_page(client):
    session = make_session(title="Gym")
    names = ["Toddlers", "School children", "Whole family", "Parents"]
    session.categories.add(*[Category.objects.create(name=name, order=n) for n, name in enumerate(names)])
    html = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    assert labels(html) == names and 'aria-hidden="true">+' not in html  # all of them, no "+1"
    assert html.index('class="facts"') < html.index('class="categories"') < html.index('class="add-to-calendar"')
    plain = make_session(title="Plain")
    html = client.get(reverse("session_detail", args=[plain.public_id]), **EN).content.decode()
    # Gym's row among the more sessions carries its own labels (Ruling 497).
    assert 'class="categories"' not in html.split('<section class="more-sessions"')[0]


def test_labels_on_session_page_cost_one_query(client):
    session = make_session(title="Gym")
    session.categories.add(Category.objects.create(name="Toddlers"))
    url = reverse("session_detail", args=[session.public_id])
    client.get(url, **EN)
    with CaptureQueriesContext(connection) as queries:
        client.get(url, **EN)
    asked = [q["sql"] for q in queries.captured_queries if "signups_session_categories" in q["sql"]]
    # The page's own labels once; the list of more sessions asks for its rows' (Ruling 520).
    assert len([sql for sql in asked if " IN (" not in sql]) == 1
    assert len(asked) == 2


# ---- Cost (Ruling 227 as §8.3 reads it, §8.5) ----

def home_queries(client, query=""):
    with CaptureQueriesContext(connection) as queries:
        home(client, query)
    return [q["sql"] for q in queries.captured_queries]


def test_home_query_count_does_not_grow(client):
    toddlers = Category.objects.create(name="Toddlers")
    make_session(title="Only").categories.add(toddlers)
    home(client)  # warm up
    small = len(home_queries(client)), len(home_queries(client, "?category=toddlers"))

    others = [Category.objects.create(name=name) for name in ("Parents", "Family", "Babies", "Teens")]
    for n in range(9):
        make_session(title=f"Session {n}").categories.add(*([toddlers, others[0]] if n % 2 else [others[1]]))
    assert small[0] == small[1]  # one category in use: the parameter is ignored
    html = home(client)
    assert len(titles(html)) == 10 and len(row(html)) == 4  # All and three chips
    big = home_queries(client), home_queries(client, "?category=toddlers")
    assert [len(sql) for sql in big] == [small[0], small[0]]
    for sql in big:
        assert len([q for q in sql if "signups_session_categories" in q]) == 1
        assert len([q for q in sql if 'FROM "signups_session"' in q]) == 1
        assert not [q for q in sql if 'FROM "signups_category"' in q and "signups_session_categories" not in q]


def test_an_unused_slug_costs_one_query_more_and_odd_ones_none(client):
    categorised("Toddlers", "Parents")
    home(client)
    plain = len(home_queries(client))
    assert len(home_queries(client, "?category=nope")) == plain + 1
    assert len(home_queries(client, "?category=%3Cscript%3E")) == plain
    assert len(home_queries(client, "?category=" + "a" * 500)) == plain


def test_no_sessions_no_category_queries(client):
    Category.objects.create(name="Toddlers")
    home(client)
    sql = home_queries(client, "?category=toddlers")
    assert not [q for q in sql if "category" in q]
    assert "There are no upcoming sessions at the moment." in home(client)


def test_calendar_feed_unchanged_by_categories(client, monkeypatch):
    now = timezone.now()
    monkeypatch.setattr(timezone, "now", lambda: now)  # the feeds stamp the time they were made
    session = make_session(title="Gym")
    before = client.get(reverse("club_calendar")).content
    one = client.get(reverse("session_calendar", args=[session.public_id])).content
    session.categories.add(Category.objects.create(name="Toddlers"), Category.objects.create(name="Parents"))
    cache.clear()
    assert client.get(reverse("club_calendar")).content == before
    assert client.get(reverse("session_calendar", args=[session.public_id])).content == one


# ---- Styles (§8.11, §8.12, §8.15) ----

def test_css_block_follows_the_chips_rule_and_uses_the_club_colours():
    from pathlib import Path

    css = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text()
    chips = css.index(".session-text .chips {")
    block = css[css.index("/* Categories (round 24)"):]
    block = block[: block.index("\n\n")]
    assert css.index("/* Categories (round 24)") == css.index("\n", chips) + 2  # right after it
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", block)  # theme variables only
    chip = re.search(r"\.category-chip \{(.*?)\}", block, re.S).group(1)
    assert "min-height: 44px" in chip and "display: inline-flex" in chip
    pill = re.search(r"\.category-chip span \{(.*?)\}", block, re.S).group(1)
    assert "var(--radius-button)" in pill and "var(--border)" in pill  # a border: seen in forced colours
    chosen = re.search(r"\.category-chip\[aria-current\] span \{(.*?)\}", block, re.S).group(1)
    assert "var(--accent)" in chosen and "var(--on-accent)" in chosen and "var(--accent-edge)" in chosen
    assert re.search(r"\.category-row ul \{[^}]*flex-wrap: wrap", block)  # wraps, no sideways scrolling
    # Ruling 297 (§10): the labels are a fact line, muted text with dots, no box.
    assert not re.search(r"\.category-label \{", block)
    line = re.search(r"\.categories \{(.*?)\}", block, re.S).group(1)
    assert "color: var(--muted)" in line and "border" not in line and "background" not in line
    dot = re.search(r"\.category-label \+ \.category-label::before \{(.*?)\}", block, re.S).group(1)
    assert 'content: "·"; content: "·" / "";' in dot  # an older browser keeps the plain dot


def test_chosen_chip_has_a_thicker_border_in_forced_colours():
    """Ruling 298: forced colours drop the fill, so the chosen chip's border is 2px there."""
    from pathlib import Path

    css = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text()
    block = css[css.index("/* Categories (round 24)"):]
    block = block[: block.index("\n\n")]
    forced = re.search(r"@media \(forced-colors: active\) \{(.*?)\}\s*\}", block, re.S)
    assert forced and re.fullmatch(
        r"\s*\.category-chip\[aria-current\] span \{ border-width: 2px; ", forced.group(1)
    )


# ---- Ruling 297 (§10): the labels as a fact line ----

TAG = 'viewBox="0 0 24 24"'


def test_card_labels_are_a_meta_line_with_a_tag_icon(client):
    toddlers, parents = categorised("Toddlers", "Parents")
    session = make_session(title="Gym")
    session.categories.add(toddlers, parents)
    gym = card(home(client), "Gym")
    line = gym[gym.rindex('<span class="meta">'):gym.index('class="chips"') if 'class="chips"' in gym else None]
    assert line.index('<svg class="icon icon-tag"') < line.index('<span class="categories" role="list">')
    assert labels(line) == ["Toddlers", "Parents"]


def test_session_page_labels_are_a_row_of_the_facts(client):
    session = make_session(title="Gym", place="Hall")
    session.categories.add(*categorised("Toddlers", "Parents"))
    html = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    facts = html[html.index('<div class="facts">'):html.index("</dl>")]
    row = facts[facts.index('<dt class="vh">Categories</dt>'):]
    assert facts.index("Hall") < facts.index('<dt class="vh">Categories</dt>')
    assert row.index("<dd>") < row.index('<svg class="icon icon-tag"') < row.index('class="categories"')
    assert labels(row) == ["Toddlers", "Parents"]


def test_confirm_and_manage_facts_show_no_categories():
    from django.template.loader import render_to_string

    session = make_session(title="Gym")
    session.categories.add(*categorised("Toddlers"))
    html = render_to_string("signups/_session_facts.html", {"session": session})
    assert "categories" not in html and "Categories" not in html
