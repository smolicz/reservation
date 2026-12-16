"""Round 35: a colour for each category (Rulings 408-437; §6 binds)."""
import re
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.urls import reverse
from django.utils import translation

from signups.models import COLOUR_CHOICES, COLOUR_HEX, Category
from tests.factories import make_session

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PALETTE = {  # Ruling 408: Okabe-Ito, without black
    "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73", "yellow": "#F0E442",
    "blue": "#0072B2", "red": "#D55E00", "purple": "#CC79A7",
}


# ---- The model (Rulings 408, 409, 431, 434) ----

def test_the_choices_in_order_with_no_colour_first():
    with translation.override("en"):
        assert [(key, str(label)) for key, label in COLOUR_CHOICES] == [
            ("", "No colour"), ("orange", "Orange"), ("sky", "Sky blue"), ("green", "Green"),
            ("yellow", "Yellow"), ("blue", "Blue"), ("red", "Red"), ("purple", "Purple"),
        ]


def test_the_hex_table_is_the_palette():
    assert COLOUR_HEX == PALETTE
    assert list(COLOUR_HEX) == [key for key, _label in COLOUR_CHOICES[1:]]


def test_the_field():
    field = Category._meta.get_field("colour")
    assert field.max_length == 10 and field.blank and field.default == ""
    assert field.choices == COLOUR_CHOICES
    with translation.override("en"):
        assert str(field.verbose_name) == "colour"


def test_no_colour_by_default():
    category = Category.objects.create(name="Toddlers")
    category.refresh_from_db()
    assert category.colour == "" and category.colour_hex == ""


@pytest.mark.parametrize("key", list(PALETTE))
def test_colour_hex_comes_from_the_table(key):
    category = Category.objects.create(name="Toddlers", colour=key)
    category.refresh_from_db()
    assert category.colour_hex == PALETTE[key]


@pytest.mark.parametrize("stored", ["teal", "ORANGE", "#ff0000", "red;x", " "])
def test_a_key_this_version_does_not_know_has_no_colour(stored):
    category = Category.objects.create(name="Toddlers")
    Category.objects.filter(pk=category.pk).update(colour=stored)
    category.refresh_from_db()
    assert category.colour_hex == ""


def test_the_migration_follows_the_name_key_one_only():
    loader = MigrationLoader(connection)
    migration = loader.get_migration("signups", "0012_category_colour")
    assert migration.dependencies == [("signups", "0011_category_name_key")]
    assert ("signups", "0012_category_colour") in loader.graph.leaf_nodes()


def test_the_migration_matches_the_model():
    call_command("makemigrations", "signups", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_the_migration_gives_existing_categories_no_colour():
    """Ruling 414: example categories already in a club's database are not coloured."""
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("signups", "0011_category_name_key")])
    try:
        Old = old.get_model("signups", "Category")
        Old.objects.create(name="Toddlers", slug="toddlers", name_key="toddlers", is_example=True)
        Old.objects.create(name="Crafts", slug="crafts", name_key="crafts", order=2)
        migrate([("signups", "0012_category_colour")])
        assert list(Category.objects.values_list("name", "colour")) == [("Toddlers", ""), ("Crafts", "")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# ---- The dot on the members' pages (Rulings 410-412, 430, 431) ----

def dot(key):
    return f'<i class="dot" aria-hidden="true" style="background:{PALETTE[key]}"></i>'


DOTS = re.compile(r'<i class="dot" aria-hidden="true" style="background:#[0-9A-F]{6}"></i>')


def label(name, key=""):
    return f'<span class="category-label" role="listitem">{dot(key) if key else ""}{name}</span>'


def chip(slug, name, key="", chosen=False):
    from django.template.loader import render_to_string

    current = ' aria-current="page"' if chosen else ""
    check = render_to_string("signups/icons/check.svg") if chosen else ""
    inner = check + (dot(key) if key else "") + name
    return f'<a class="category-chip" href="/?category={slug}"{current}><span>{inner}</span></a>'


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()


def home(client, query=""):
    response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return response.content.decode()


def session_page(client, session):
    return client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()


def coloured_club(*colours):
    """Toddlers, School children and Whole family with these colours; a session for each and
    one, "Gym", with Toddlers and Whole family."""
    names = ["Toddlers", "School children", "Whole family"]
    cats = [Category.objects.create(name=name, order=n, colour=colour)
            for n, (name, colour) in enumerate(zip(names, colours))]
    for category in cats:
        make_session(title=f"{category.name} session").categories.add(category)
    gym = make_session(title="Gym")
    gym.categories.add(cats[0], cats[2])
    return cats, gym


def card(html, title):
    return html.split(f"<strong>{title}</strong>", 1)[1].split("</a>", 1)[0]


def test_the_tag_gives_the_dot_or_nothing():
    from django.template import Context, Template

    template = Template("{% load categories %}[{% category_dot category %}]")
    assert template.render(Context({"category": Category(colour="orange")})) == f"[{dot('orange')}]"
    assert template.render(Context({"category": Category(colour="")})) == "[]"
    assert template.render(Context({"category": Category(colour="teal")})) == "[]"
    assert template.render(Context({"category": Category(colour='"><b>')})) == "[]"


def test_a_dot_before_each_name_in_the_chips(client):
    coloured_club("orange", "", "sky")
    html = home(client)
    nav = re.search(r'<nav class="category-row".*?</nav>', html, re.S).group(0)
    assert chip("toddlers", "Toddlers", "orange") in nav
    assert chip("school-children", "School children") in nav
    assert chip("whole-family", "Whole family", "sky") in nav
    assert len(DOTS.findall(nav)) == 2  # "All" has none
    chosen = re.search(r'<nav class="category-row".*?</nav>', home(client, "?category=whole-family"), re.S).group(0)
    assert chip("whole-family", "Whole family", "sky", chosen=True) in chosen  # the check, the dot, the name


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_a_dot_before_each_coloured_label_on_the_home_page(client, layout):
    from tests.test_appearance_admin import set_appearance

    set_appearance(layout=layout)
    coloured_club("orange", "", "green")
    html = home(client)
    gym = card(html, "Gym")
    run = re.search(r'<span class="categories" role="list">(.*?)</span></span>$', gym, re.S | re.M).group(1)
    # «Toddlers · ● Whole family»: the CSS's «·» comes first, then the dot, then the name.
    assert run == label("Toddlers", "orange") + " " + label("Whole family", "green")
    assert label("School children") in card(html, "School children session")
    assert len(DOTS.findall(html)) == 2 + 2 + 2  # the chips, Gym's labels, the two sessions' own


def test_a_dot_before_each_coloured_label_on_the_session_page(client):
    _cats, gym = coloured_club("purple", "", "yellow")
    html = session_page(client, gym)
    run = re.search(r'<span class="categories" role="list">(.*?)</span></dd>', html, re.S).group(1)
    assert run == label("Toddlers", "purple") + " " + label("Whole family", "yellow")
    assert len(DOTS.findall(html)) == 2


def test_the_more_label_has_no_dot(client):
    names = ["Toddlers", "School children", "Whole family", "Parents", "Outdoors"]
    cats = [Category.objects.create(name=name, order=n, colour=key)
            for n, (name, key) in enumerate(zip(names, PALETTE))]
    make_session(title="Many").categories.add(*cats)
    many = card(home(client), "Many")
    assert len(DOTS.findall(many)) == 3
    assert ('<span class="category-label" role="listitem"><span aria-hidden="true">+2</span>'
            '<span class="vh">2 more</span></span>') in many


def without_token(html):
    """The page without its CSRF token, which is new on every response."""
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", html)


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_no_colour_gives_the_markup_as_before(client, layout):
    """Byte for byte: a page whose categories have no colour, or a colour this version does not
    know, is the page with the dots taken out of a coloured one."""
    from tests.test_appearance_admin import set_appearance

    set_appearance(layout=layout)
    cats, gym = coloured_club("orange", "sky", "red")
    pages = ["", "?category=toddlers"]
    coloured = [home(client, query) for query in pages] + [session_page(client, gym)]
    assert all(DOTS.search(html) for html in coloured)
    for stored in ("", "teal"):
        Category.objects.update(colour=stored)
        cache.clear()
        plain = [home(client, query) for query in pages] + [session_page(client, gym)]
        assert "<i " not in "".join(plain)
        assert [without_token(html) for html in plain] == [without_token(DOTS.sub("", html)) for html in coloured]
    # And as round 24 and Ruling 440 wrote it.
    assert ('<span class="categories" role="list"><span class="category-label" role="listitem">Toddlers'
            '</span> <span class="category-label" role="listitem">Whole family</span></span>') in plain[0]
    assert '<a class="category-chip" href="/?category=toddlers"><span>Toddlers</span></a>' in plain[0]


def test_the_dot_costs_no_query(client):
    cats, _gym = coloured_club("", "", "")
    home(client)
    plain = len(home_queries(client)), len(home_queries(client, "?category=toddlers"))
    Category.objects.update(colour="blue")
    cache.clear()
    home(client)
    assert DOTS.search(home(client))
    assert (len(home_queries(client)), len(home_queries(client, "?category=toddlers"))) == plain


def home_queries(client, query=""):
    from django.test.utils import CaptureQueriesContext

    with CaptureQueriesContext(connection) as queries:
        home(client, query)
    return queries.captured_queries


def test_no_dot_in_the_feed_or_the_confirmation_facts(client):
    from django.template.loader import render_to_string

    _cats, gym = coloured_club("orange", "sky", "green")
    assert b"dot" not in client.get(reverse("session_calendar", args=[gym.public_id])).content
    assert b"dot" not in client.get(reverse("club_calendar")).content
    assert 'class="dot"' not in render_to_string("signups/_session_facts.html", {"session": gym})


# ---- The members' CSS (Rulings 430, 432, 437) ----

def site_css():
    from pathlib import Path

    return (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text(encoding="utf-8")


def categories_block():
    css = site_css()
    block = css[css.index("/* Categories (round 24)"):]
    return block[: block.index("\n\n")]


def test_the_dot_is_a_round_ring_filled_by_its_style():
    from tests.test_design import css_rule

    block = categories_block()
    dot_rule = css_rule(block, ".dot")
    for part in ("display: inline-block", "inline-size: .75em", "block-size: .75em",
                 "border: 1px solid currentColor", "border-radius: 50%"):
        assert part in dot_rule
    # A border, not a shadow: forced colours drop shadows (Ruling 430).
    assert "box-shadow" not in dot_rule and "background" not in dot_rule
    assert "margin-inline-end: .3em" in css_rule(block, ".category-label .dot")  # the chip has its gap
    # Ruling 432: a dot never ends a line without its name.
    keep = css_rule(block, ".category-label:has(.dot)")
    assert "display: inline-block" in keep and "vertical-align: top" in keep


def test_the_dot_keeps_its_colour_in_forced_colours_after_the_chips_block():
    block = categories_block()
    media = [m.start() for m in re.finditer(r"@media \(forced-colors: active\)", block)]
    assert len(media) == 2
    assert block[media[0]:].startswith("@media (forced-colors: active) { .category-chip[aria-current] span {")
    assert block[media[1]:].startswith("@media (forced-colors: active) { .dot { forced-color-adjust: none; } }")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", block)  # the colours come from the page


def test_site_css_stays_in_its_budget():
    assert len(site_css().encode()) <= 19400  # Ruling 437
