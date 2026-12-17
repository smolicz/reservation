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
    # No longer the last one: round 37's spotlight follows it.
    last = next(node for node in loader.graph.leaf_nodes() if node[0] == "signups")
    assert ("signups", "0012_category_colour") in loader.graph.forwards_plan(last)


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
    # The rows of more sessions below carry their own dots (Ruling 497).
    assert len(DOTS.findall(html.split('<section class="more-sessions"')[0])) == 2


def test_the_more_label_has_no_dot(client):
    names = ["Toddlers", "School children", "Whole family", "Parents", "Outdoors"]
    cats = [Category.objects.create(name=name, order=n, colour=key)
            for n, (name, key) in enumerate(zip(names, PALETTE))]
    make_session(title="Many").categories.add(*cats)
    many = card(home(client), "Many")
    assert len(DOTS.findall(many)) == 3
    assert ('<span class="category-label" role="listitem"><span aria-hidden="true">+2</span>'
            '<span class="vh">2 more</span></span>') in many


SIGNS_LINK = '<link rel="stylesheet" href="/static/signups/signs.css">'


def without_token(html):
    """The page without its CSRF token, which is new on every response."""
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", html)


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_no_colour_gives_the_markup_as_before(client, layout):
    """Byte for byte: a page whose categories have no colour, or a colour this version does not
    know, is the page with the dots taken out of a coloured one, and signs.css's link, which
    the dots bring since Ruling 2068 (on the session page on a line of its own)."""
    from tests.test_appearance_admin import set_appearance

    set_appearance(layout=layout)
    cats, gym = coloured_club("orange", "sky", "red")
    pages = ["", "?category=toddlers"]
    coloured = [home(client, query) for query in pages] + [session_page(client, gym)]
    assert all(DOTS.search(html) and html.count(SIGNS_LINK) == 1 for html in coloured)

    def without_dots(html):
        link = SIGNS_LINK + "\n" if "<h1>Gym</h1>" in html else SIGNS_LINK
        return without_token(DOTS.sub("", html).replace(link, ""))

    for stored in ("", "teal"):
        Category.objects.update(colour=stored)
        cache.clear()
        plain = [home(client, query) for query in pages] + [session_page(client, gym)]
        assert "<i " not in "".join(plain) and "signs.css" not in "".join(plain)
        assert [without_token(html) for html in plain] == [without_dots(html) for html in coloured]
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
    # In a chip, a name that wraps must not squeeze the dot into an oval (the browser check).
    assert "flex: none" in dot_rule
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
    # The hue stays; the ring is the forced text colour, as the chosen chip's own text colour
    # (white on the club colour) would vanish on the forced background (the browser check).
    assert block[media[1]:].startswith(
        "@media (forced-colors: active) { .dot { forced-color-adjust: none; border-color: CanvasText; } }"
    )
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", block)  # the colours come from the page


def test_site_css_stays_in_its_budget():
    assert len(site_css().encode()) <= 20200  # Ruling 437; Ruling 514 (the notice); 400 for the more sessions (Ruling 551), shared with printing always light (Ruling 545b)


# ---- The organiser area (Ruling 433) ----

def admin_page(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_category_form_offers_the_colours_as_radio_buttons_with_dots(admin_client):
    from django.contrib import admin as django_admin

    from signups.admin import CategoryAdmin

    assert CategoryAdmin.fields == ["name", "order", "colour", "sign"]  # the sign since round 64
    assert CategoryAdmin.radio_fields == {"colour": django_admin.HORIZONTAL, "sign": django_admin.HORIZONTAL}
    html = admin_page(admin_client, reverse("admin:signups_category_add"))
    # One group, named by the field's label, like the session's boxes (Ruling 300).
    assert '<label id="id_colour_label">Colour:</label>' in html
    group = re.search(r'<div id="id_colour" role="group" aria-labelledby="id_colour_label" '
                      r'class="radiolist inline">(.*?</label>\n</div>)\n</div>', html, re.S).group(1)
    assert re.findall(r'name="colour" value="([^"]*)"', group) == ["", *PALETTE]
    # No colour, chosen for a new category, has no dot: as Django writes it.
    assert re.search(r'<label for="id_colour_0"><input type="radio" name="colour" value=""[^>]* checked>\n '
                     r'No colour</label>', group)
    names = ["Orange", "Sky blue", "Green", "Yellow", "Blue", "Red", "Purple"]
    for n, (key, name) in enumerate(zip(PALETTE, names), start=1):
        # The radio, then the dot, then the name.
        assert re.search(rf'<label for="id_colour_{n}"><input type="radio" name="colour" value="{key}"[^>]*>\n '
                         rf'{re.escape(dot(key))}{name}</label>', group)
    assert group.count('class="dot"') == 7


def test_the_category_form_saves_a_colour_and_refuses_an_unknown_one(admin_client):
    url = reverse("admin:signups_category_add")
    assert admin_client.post(url, {"name": "Toddlers", "order": 1, "colour": "sky"}, **EN).status_code == 302
    assert Category.objects.get().colour == "sky"
    response = admin_client.post(url, {"name": "Parents", "order": 2, "colour": "teal"}, **EN)
    assert response.status_code == 200 and list(response.context["adminform"].form.errors) == ["colour"]
    change = reverse("admin:signups_category_change", args=[Category.objects.get().pk])
    assert admin_client.post(change, {"name": "Toddlers", "order": 1, "colour": ""}, **EN).status_code == 302
    assert Category.objects.get().colour == ""
    html = admin_page(admin_client, change)
    assert re.search(r'<input [^>]*value=""[^>]*checked', html)


def test_the_category_list_has_a_colour_column_after_the_name(admin_client):
    Category.objects.create(name="Toddlers", colour="orange", order=1)
    Category.objects.create(name="Parents", order=2)
    Category.objects.create(name="Old", order=3, colour="teal")
    html = admin_page(admin_client, reverse("admin:signups_category_changelist"))
    columns = re.findall(r'<th scope="col" class="[^"]*column-(\w+)', html)
    assert columns == ["name", "sign_column", "colour_column", "order", "coming_sessions"]  # round 64's sign
    assert '<th scope="col" class="column-colour_column">\n   \n   <div class="text"><span>Colour</span></div>' in html
    cells = re.findall(r'<td class="field-colour_column">(.*?)</td>', html)
    # On one line: at 320 px the cell would leave the dot alone (the browser check).
    assert cells == [f'<span class="nowrap">{dot("orange")}Orange</span>', "-", "-"]
    assert 'name="form-0-order"' in html and 'name="form-0-colour"' not in html  # the order alone


def test_the_sessions_category_boxes_show_the_dots(admin_client):
    toddlers = Category.objects.create(name="Toddlers", colour="red", order=1)
    parents = Category.objects.create(name="Parents", order=2)
    html = admin_page(admin_client, reverse("admin:signups_session_add"))
    group = re.search(r'<div id="id_categories"[^>]*>(.*?</label>\n</div>)\n</div>', html, re.S).group(1)
    assert re.search(
        rf'<label for="id_categories_0"><input type="checkbox" name="categories" value="{toddlers.pk}"[^>]*>\n '
        rf'{re.escape(dot("red"))}Toddlers</label>', group)
    # Without a colour, as Django writes it.
    assert re.search(
        rf'<label for="id_categories_1"><input type="checkbox" name="categories" value="{parents.pk}"[^>]*>\n '
        r'Parents</label>', group)
    assert group.count('class="dot"') == 1


def test_the_admin_has_one_dot_rule(admin_client):
    html = admin_page(admin_client, reverse("admin:signups_category_changelist"))
    rule = re.findall(r"\.dot\{([^}]*)\}", html)
    assert len(rule) == 1
    for part in ("display:inline-block", "inline-size:.75em", "block-size:.75em",
                 "border:1px solid currentColor", "border-radius:50%", "margin-inline-end:.3em",
                 "forced-color-adjust:none"):
        assert part in rule[0]


# ---- The examples (Rulings 414, 435) ----

def test_the_example_categories_have_colours(settings):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    assert list(Category.objects.values_list("name", "colour", "is_example")) == [
        ("Toddlers", "orange", True), ("School children", "sky", True), ("Whole family", "green", True),
    ]
    assert demo.remove_all_examples() == (5, True)
    assert Category.objects.count() == 0


@pytest.mark.parametrize("own_colour", ["purple", ""])
def test_a_clubs_own_category_of_an_examples_name_keeps_its_colour(settings, own_colour):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    own = Category.objects.create(name="WHOLE family", order=7, colour=own_colour)
    demo.create_examples()
    own.refresh_from_db()
    assert (own.colour, own.is_example) == (own_colour, False)
    assert dict(Category.objects.filter(is_example=True).values_list("name", "colour")) == {
        "Toddlers": "orange", "School children": "sky",
    }
    demo.remove_examples()
    assert list(Category.objects.all()) == [own] and own.colour == own_colour


def test_the_examples_show_their_dots_on_the_home_page(client, settings):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    nav = re.search(r'<nav class="category-row".*?</nav>', home(client), re.S).group(0)
    # Since round 64 they have signs too, in discs of their colours (Ruling 2029).
    assert re.findall(r'style="background:(#[0-9A-F]{6})', nav) == [PALETTE["orange"], PALETTE["sky"], PALETTE["green"]]
