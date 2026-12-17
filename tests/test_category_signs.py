"""Round 64: a sign for each category (Rulings 2001-2012, amended by 2021-2030; §5 binds)."""
import re
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.template import Context, Template
from django.utils import translation

from signups.models import COLOUR_HEX, SIGN_CHOICES, Category, Session

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SPRITE = ROOT / "signups/static/signups/signs.svg"
SIGNS = ["ball", "brush", "note", "leaf", "book", "pram", "waves", "pot", "flask", "puzzle", "tent", "star"]
LABELS = ["Ball", "Brush", "Music", "Leaf", "Book", "Pram", "Water", "Cooking", "Science", "Games", "Tent", "Star"]
# Ruling 2021: each colour's contrast with black ink and with white ink, and the ink it gets.
INKS = {
    "orange": (9.32, 2.25, "#000"), "sky": (9.10, 2.31, "#000"), "green": (6.14, 3.42, "#000"),
    "yellow": (15.88, 1.32, "#000"), "blue": (4.05, 5.19, "#fff"), "red": (5.43, 3.87, "#000"),
    "purple": (6.86, 3.06, "#000"),
}
PAINT = ('fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true" focusable="false"')


def sign(key):
    """The bare sign as pages write it (Rulings 2003, 2030)."""
    return f'<svg class="sign" width="1em" height="1em" {PAINT}><use href="/static/signups/signs.svg#sign-{key}"/></svg>'


def disc(key, colour):
    hex_colour, ink = COLOUR_HEX[colour], INKS[colour][2]
    return f'<i class="sign-disc" aria-hidden="true" style="background:{hex_colour};color:{ink}">{sign(key)}</i>'


def dot(colour):
    return f'<i class="dot" aria-hidden="true" style="background:{COLOUR_HEX[colour]}"></i>'


# ---- The ink on each disc (Rulings 2004, 2021) ----

@pytest.mark.parametrize("colour", list(INKS))
def test_each_colour_gets_the_ink_with_the_higher_contrast(colour):
    from signups.templatetags.categories import ink_on
    from theming.palette import contrast

    hex_colour = COLOUR_HEX[colour]
    on_black, on_white, ink = INKS[colour]
    assert (round(contrast(hex_colour, "#000000"), 2), round(contrast(hex_colour, "#ffffff"), 2)) == (on_black, on_white)
    assert ink_on(hex_colour) == ink
    # Below 4.5 would be a failure to report, not a colour to tweak.
    assert max(on_black, on_white) >= 4.5


def test_the_table_covers_every_colour():
    assert list(INKS) == list(COLOUR_HEX)


@pytest.mark.parametrize("value", ["", "#e69f00", "#FFFFFF", "red", '"><b>'])
def test_the_ink_comes_only_for_a_colour_of_the_table(value):
    from signups.templatetags.categories import ink_on

    with pytest.raises(ValueError):
        ink_on(value)


# ---- The field (Rulings 2001, 2002, 2022, 2028) ----

def test_the_choices_in_order_with_no_sign_first():
    with translation.override("en"):
        assert [(key, str(label)) for key, label in SIGN_CHOICES] == [("", "No sign"), *zip(SIGNS, LABELS)]


def test_the_labels_carry_their_context():
    # «Water» or «Games» may name something else elsewhere: the twelve have their own context.
    source = (ROOT / "signups/models.py").read_text(encoding="utf-8")
    for key, label in zip(SIGNS, LABELS):
        assert f'("{key}", pgettext_lazy("category sign", "{label}")),' in source
    assert '("", _("No sign")),' in source


def test_the_field():
    field = Category._meta.get_field("sign")
    assert field.max_length == 20 and field.blank and field.default == ""
    assert field.choices == SIGN_CHOICES
    with translation.override("en"):
        assert str(field.verbose_name) == "sign"


def test_no_sign_by_default():
    category = Category.objects.create(name="Toddlers")
    category.refresh_from_db()
    assert category.sign == "" and category.sign_key == ""


@pytest.mark.parametrize("key", SIGNS)
def test_the_key_comes_from_the_fixed_twelve(key):
    category = Category.objects.create(name="Toddlers", sign=key)
    category.refresh_from_db()
    assert category.sign_key == key


@pytest.mark.parametrize("stored", ["moon", "BALL", "ball ", " ", "ball;x", '"><b>', "sign-ball"])
def test_a_key_this_version_does_not_know_has_no_sign(stored):
    category = Category.objects.create(name="Toddlers")
    Category.objects.filter(pk=category.pk).update(sign=stored)
    category.refresh_from_db()
    assert category.sign_key == ""


def test_the_migration_follows_the_question_one():
    loader = MigrationLoader(connection)
    migration = loader.get_migration("signups", "0017_category_sign")
    assert migration.dependencies == [("signups", "0016_session_question_signup_answer")]
    assert [key for key, _label in migration.operations[0].field.choices] == ["", *SIGNS]


def test_the_migration_matches_the_model():
    call_command("makemigrations", "signups", "--check", "--dry-run", stdout=StringIO())


# ---- The drawings (Rulings 2002, 2003, 2030) ----

def test_the_sprite_holds_the_twelve_and_nothing_else():
    assert SPRITE.stat().st_size <= 4000
    root = ElementTree.parse(SPRITE).getroot()
    svg = "{http://www.w3.org/2000/svg}"
    assert root.tag == f"{svg}svg"
    assert [child.tag for child in root] == [f"{svg}symbol"] * 12
    assert [child.get("id") for child in root] == [f"sign-{key}" for key in SIGNS]
    assert all(child.get("viewBox") == "0 0 24 24" for child in root)
    assert [element.get("id") for element in root.iter() if element.get("id")] == [f"sign-{key}" for key in SIGNS]


def test_the_drawings_have_no_paint_of_their_own():
    """The outer <svg> paints them, through <use> (Ruling 2030): line drawings in currentColor."""
    root = ElementTree.parse(SPRITE).getroot()
    shapes = {"path", "circle"}
    for symbol in root:
        assert symbol.attrib.keys() == {"id", "viewBox"}
        for element in symbol.iter():
            if element is symbol:
                continue
            assert element.tag.split("}")[1] in shapes, symbol.get("id")
            assert not {"fill", "stroke", "stroke-width", "style", "class", "transform"} & element.attrib.keys()


def test_the_drawings_keep_inside_the_grid():
    """About 2px from each edge, as the other icons: every point the paths name stays within 2-22."""
    root = ElementTree.parse(SPRITE).getroot()
    for symbol in root:
        for element in symbol.iter("{http://www.w3.org/2000/svg}circle"):
            cx, cy, r = (float(element.get(name)) for name in ("cx", "cy", "r"))
            assert 2 <= cx - r and cx + r <= 22 and 2 <= cy - r and cy + r <= 22, symbol.get("id")
        for element in symbol.iter("{http://www.w3.org/2000/svg}path"):
            for x, y in absolute_points(element.get("d")):
                assert 2 <= x <= 22 and 2 <= y <= 22, (symbol.get("id"), x, y)


def test_the_tent_is_a_triangle_without_crossed_poles():
    """Ruling 2064: at 1× in a 14 px disc the crossed poles merged with the door. The tent's top
    is its apex alone: one point, where the two sides meet, and no pole above it."""
    root = ElementTree.parse(SPRITE).getroot()
    tent = root.find("{http://www.w3.org/2000/svg}symbol[@id='sign-tent']")
    points = [point for path in tent.iter("{http://www.w3.org/2000/svg}path") for point in absolute_points(path.get("d"))]
    top = min(y for _x, y in points)
    assert [(x, y) for x, y in points if y < top + 2] == [(12, top)]


def absolute_points(d):
    """The end points of a path's commands, made absolute (enough for M, L, H, V, C, S, Q, A, Z)."""
    tokens = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|-?(?:\d+\.?\d*|\.\d+)", d)
    sizes = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7, "z": 0}
    x = y = start_x = start_y = 0.0
    command, i, points = None, 0, []
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
            if command in "Zz":
                x, y = start_x, start_y
                continue
        args = [float(t) for t in tokens[i:i + sizes[command.lower()]]]
        i += len(args)
        relative = command.islower()
        kind = command.lower()
        if kind == "h":
            x = x + args[0] if relative else args[0]
        elif kind == "v":
            y = y + args[0] if relative else args[0]
        else:
            ex, ey = args[-2], args[-1]
            x, y = (x + ex, y + ey) if relative else (ex, ey)
        if kind == "m":
            start_x, start_y = x, y
            command = "l" if relative else "L"  # further pairs are lines
        points.append((x, y))
    return points


def test_the_sprite_is_well_formed_for_the_browser():
    text = SPRITE.read_text(encoding="utf-8")
    assert text.startswith('<svg xmlns="http://www.w3.org/2000/svg">')
    assert "<!--" not in text and "<script" not in text and "href" not in text


# ---- The badge (Rulings 2004, 2022, 2030) ----

def render(category):
    return Template("{% load categories %}[{% category_dot category %}]").render(Context({"category": category}))


@pytest.mark.parametrize("colour", list(INKS))
def test_a_sign_with_a_colour_sits_in_its_disc(colour):
    assert render(Category(colour=colour, sign="pram")) == f"[{disc('pram', colour)}]"


@pytest.mark.parametrize("key", SIGNS)
def test_a_sign_without_a_colour_stands_alone(key):
    assert render(Category(sign=key)) == f"[{sign(key)}]"


@pytest.mark.parametrize("colour", list(INKS))
def test_a_colour_without_a_sign_keeps_its_dot_byte_for_byte(colour):
    from signups.templatetags.categories import colour_dot

    assert render(Category(colour=colour)) == f"[{dot(colour)}]" == f"[{colour_dot(COLOUR_HEX[colour])}]"


@pytest.mark.parametrize("stored", ["moon", "BALL", '"><b>'])
def test_an_unknown_sign_shows_as_none(stored):
    assert render(Category(colour="sky", sign=stored)) == f"[{dot('sky')}]"
    assert render(Category(sign=stored)) == "[]"
    assert render(Category(colour="teal", sign=stored)) == "[]"


def test_an_unknown_colour_with_a_sign_shows_the_sign_alone():
    assert render(Category(colour="teal", sign="star")) == f"[{sign('star')}]"


def test_the_badge_is_hidden_and_the_svg_can_draw_without_css():
    html = render(Category(colour="blue", sign="book"))
    assert html.count('aria-hidden="true"') == 2 and 'focusable="false"' in html
    assert 'width="1em" height="1em"' in html  # never 300×150 where signs.css is missing
    for paint in ('fill="none"', 'stroke="currentColor"', 'stroke-width="2"',
                  'stroke-linecap="round"', 'stroke-linejoin="round"'):
        assert paint in html


def test_the_markup_is_built_from_the_twelve_never_the_stored_value():
    from signups.templatetags import categories

    category = Category(sign="leaf")
    key = category.sign_key
    assert key == "leaf"
    assert categories.sign_svg("leaf") == sign("leaf")
    assert categories.sign_svg('leaf"><b>') == "" and categories.sign_svg("") == ""


# ---- The members' pages (Rulings 2023, 2024, 2027) ----

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LINK = '<link rel="stylesheet" href="/static/signups/signs.css">'
BADGE = re.compile(r'<i class="sign-disc" aria-hidden="true" style="[^"]*"><svg class="sign" .*?</svg></i>'
                   r'|<svg class="sign" .*?</svg>')


def label(name, mark=""):
    return f'<span class="category-label" role="listitem">{mark}{name}</span>'


def home(client, query=""):
    response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return response.content.decode()


def session_page(client, session):
    from django.urls import reverse

    response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
    assert response.status_code == 200
    return response.content.decode()


def signed_club(signs=("pram", "book", ""), colours=("orange", "", "sky")):
    """Toddlers, School children and Whole family with these signs and colours; a session for
    each, and «Gym» with Toddlers and Whole family."""
    from tests.factories import make_session

    names = ["Toddlers", "School children", "Whole family"]
    cats = [Category.objects.create(name=name, order=n, sign=key, colour=colour)
            for n, (name, key, colour) in enumerate(zip(names, signs, colours))]
    for category in cats:
        make_session(title=f"{category.name} session").categories.add(category)
    gym = make_session(title="Gym")
    gym.categories.add(cats[0], cats[2])
    return cats, gym


def card(html, title):
    return html.split(f"<strong>{title}</strong>", 1)[1].split("</a>", 1)[0]


def nav(html):
    return re.search(r'<nav class="category-row".*?</nav>', html, re.S).group(0)


def test_the_badges_in_the_row_of_categories(client):
    from django.template.loader import render_to_string

    signed_club()
    row = nav(home(client))
    assert f'<a class="category-chip" href="/?category=toddlers"><span>{disc("pram", "orange")}Toddlers</span></a>' in row
    assert f'<a class="category-chip" href="/?category=school-children"><span>{sign("book")}School children</span></a>' in row
    assert f'<a class="category-chip" href="/?category=whole-family"><span>{dot("sky")}Whole family</span></a>' in row
    check = render_to_string("signups/icons/check.svg")
    chosen = nav(home(client, "?category=toddlers"))
    assert f'aria-current="page"><span>{check}{disc("pram", "orange")}Toddlers</span></a>' in chosen


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_badges_before_the_labels_on_the_home_page(client, layout):
    from tests.test_appearance_admin import set_appearance

    set_appearance(layout=layout)
    signed_club()
    html = home(client)
    run = re.search(r'<span class="categories" role="list">(.*?)</span></span>$', card(html, "Gym"), re.S | re.M).group(1)
    assert run == label("Toddlers", disc("pram", "orange")) + " " + label("Whole family", dot("sky"))
    assert label("School children", sign("book")) in card(html, "School children session")
    assert html.count(LINK) == 1 and html.index(LINK) < html.index("</head>")


def test_the_badges_in_the_session_facts_and_more_sessions(client):
    cats, gym = signed_club(signs=("pram", "", "star"), colours=("", "", "blue"))
    html = session_page(client, gym)
    facts, more = html.split('<section class="more-sessions"')
    run = re.search(r'<span class="categories" role="list">(.*?)</span></dd>', facts, re.S).group(1)
    assert run == label("Toddlers", sign("pram")) + " " + label("Whole family", disc("star", "blue"))
    assert label("Toddlers", sign("pram")) in more and label("Whole family", disc("star", "blue")) in more
    assert html.count(LINK) == 1 and html.index(LINK) < html.index("</head>")


def test_more_sessions_alone_bring_the_link(client):
    from tests.factories import make_session

    plain = Category.objects.create(name="Parents")
    signed = Category.objects.create(name="Outdoors", sign="tent")
    own = make_session(title="Talk")
    own.categories.add(plain)
    make_session(title="Forest").categories.add(signed)
    html = session_page(client, own)
    assert LINK in html and label("Outdoors", sign("tent")) in html.split('<section class="more-sessions"')[1]


def test_the_link_only_where_a_sign_or_a_dot_shows(client):
    """Rulings 2024, 2068: neither a sign nor a colour, no link; nor for a colour this version
    does not know, which draws no dot. One sign or one dot in the row is enough."""
    from tests.factories import make_session

    signed_club(signs=("", "", ""), colours=("", "", ""))
    lonely = Category.objects.create(name="Unused", sign="star")  # on no session: shown nowhere
    pages = [home(client), home(client, "?category=toddlers"), session_page(client, make_session(title="Bare"))]
    assert all(LINK not in html and not BADGE.search(html) and '<i class="dot"' not in html for html in pages)
    Category.objects.exclude(pk=lonely.pk).update(colour="mauve")  # stored, but no colour of the table
    pages = [home(client), home(client, "?category=toddlers"), session_page(client, Session.objects.get(title="Gym"))]
    assert all(LINK not in html and '<i class="dot"' not in html for html in pages)
    # One sign in the row is enough, even while another category is chosen.
    Category.objects.filter(name="Whole family").update(sign="leaf")
    filtered = home(client, "?category=school-children")
    assert LINK in filtered and "Whole family session" not in filtered
    assert f"{sign('leaf')}Whole family" in nav(filtered)
    # So is one colour's dot.
    Category.objects.filter(name="Whole family").update(sign="", colour="sky")
    filtered = home(client, "?category=school-children")
    assert LINK in filtered and f"{dot('sky')}Whole family" in nav(filtered) and not BADGE.search(filtered)
    # A chosen category with a sign and no sessions keeps its chip, and the link.
    Category.objects.exclude(pk=lonely.pk).update(sign="", colour="")
    chosen = home(client, "?category=unused")
    assert LINK in chosen and f"{sign('star')}Unused" in nav(chosen)


def test_a_colour_alone_brings_the_link(client, admin_client):
    """Ruling 2068: before a label with a colour's dot the «·» goes too, by signs.css, so a club
    with colours and no signs links it: on the home page, on a category's page (the row's chips
    count: School children, chosen, has no colour), on a session's page and in the editor's home
    preview. Once, in the head, as for signs."""
    _cats, gym = signed_club(signs=("", "", ""), colours=("orange", "", "sky"))
    pages = [home(client), home(client, "?category=school-children"), session_page(client, gym),
             admin_client.get("/admin/theming/appearance/preview/", {"page": "home"}, **EN).content.decode()]
    for html in pages:
        assert html.count(LINK) == 1 and html.index(LINK) < html.index("</head>")
        assert '<i class="dot"' in html and not BADGE.search(html)
    assert "School children session" in pages[1] and "Gym" not in pages[1]


def test_any_mark_is_a_sign_or_a_colour_of_the_table():
    """Ruling 2071: from the keys the labels draw, never the stored value."""
    from signups import categories

    assert not hasattr(categories, "any_sign")
    assert categories.any_mark([Category(name="A", sign="leaf")])
    assert categories.any_mark([Category(name="B", colour="sky")])
    assert categories.any_mark([], [Category(name="C")], [Category(name="D", colour="blue")])
    assert not categories.any_mark([Category(name="E")], [Category(name="F", sign="moon", colour="mauve")])
    assert not categories.any_mark()


def test_the_link_without_a_row_of_categories(client):
    """Under two categories in use there is no row; the labels still show the sign."""
    from tests.factories import make_session

    make_session(title="Forest").categories.add(Category.objects.create(name="Outdoors", sign="leaf"))
    html = home(client)
    assert '<nav class="category-row"' not in html
    assert LINK in html and label("Outdoors", sign("leaf")) in html


def without_token(html):
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", html)


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_without_a_sign_the_pages_are_as_before_byte_for_byte(client, layout):
    """A page with signs, its badges put back to dots, is the page of the same club without
    signs, or with signs this version does not know; its dots keep the link (Ruling 2068). With
    neither signs nor colours (or only ones this version does not know), its badges and its link
    taken out, it is the page as before signs."""
    from tests.test_appearance_admin import set_appearance

    set_appearance(layout=layout)
    _cats, gym = signed_club(signs=("pram", "book", "leaf"), colours=("orange", "", "sky"))
    queries = ["", "?category=toddlers"]
    signed = [home(client, query) for query in queries] + [session_page(client, gym)]
    assert all(LINK in html for html in signed)

    def as_before(html, dots=True):
        if not dots:
            # The session page writes the link on a line of its own.
            html = html.replace(LINK + "\n", "") if "<h1>Gym</h1>" in html else html.replace(LINK, "")
        for key in ("pram", "book", "leaf"):
            for colour in COLOUR_HEX:
                html = html.replace(disc(key, colour), dot(colour) if dots else "")
            html = html.replace(sign(key), "")
        if not dots:
            for colour in COLOUR_HEX:
                html = html.replace(dot(colour), "")
        return without_token(html)

    for stored in ("", "moon"):
        Category.objects.update(sign=stored)
        plain = [home(client, query) for query in queries] + [session_page(client, gym)]
        assert [without_token(html) for html in plain] == [as_before(html) for html in signed]
        assert all(html.count(LINK) == 1 for html in plain)
    for stored_sign, stored_colour in (("", ""), ("moon", "mauve")):
        Category.objects.update(sign=stored_sign, colour=stored_colour)
        plain = [home(client, query) for query in queries] + [session_page(client, gym)]
        assert [without_token(html) for html in plain] == [as_before(html, dots=False) for html in signed]
        assert "sign" not in "".join(plain).replace("signup", "").replace("sign-up", "").replace("Sign up", "")


def queries_of(client, path):
    from django.test.utils import CaptureQueriesContext

    with CaptureQueriesContext(connection) as queries:
        assert client.get(path, **EN).status_code == 200
    return len(queries.captured_queries)


def test_signs_cost_no_query(client, admin_client, monkeypatch):
    """Ruling 2063: the same pages with the views' sign helpers stubbed to a constant cost as
    many queries, so a query per row cannot cancel out (with and without signs alike it
    would); and the club without signs costs as many, so the badges' markup costs none."""
    from django.urls import reverse

    import signups.views
    import theming.admin

    _cats, gym = signed_club(signs=("", "", ""))
    pages = [(client, "/"), (client, "/?category=toddlers"),
             (client, reverse("session_detail", args=[gym.public_id])),
             (admin_client, "/admin/theming/appearance/preview/?page=home")]

    def counts():
        return [queries_of(browser, path) for browser, path in pages]

    counts()  # warm the caches
    plain = counts()
    Category.objects.update(sign="puzzle")
    counts()
    signed = counts()
    with monkeypatch.context() as stub:
        for module in (signups.views, theming.admin):
            stub.setattr(module, "any_mark", lambda *groups: True)
            stub.setattr(module, "drawn_labels", lambda categories, card=False: [])
        stubbed = counts()
    assert signed == stubbed and plain == stubbed
    assert LINK in home(client)


def test_the_month_overview_keeps_its_plain_dots(client):
    from tests.test_appearance_admin import set_appearance

    set_appearance(month_overview=True)
    signed_club(signs=("pram", "book", "leaf"), colours=("orange", "", "sky"))
    html = home(client)
    overview = re.search(r'<table class="month-grid">.*?</table>', html, re.S).group(0)
    assert "sign" not in overview
    assert dot("orange") in overview and dot("sky") in overview


def test_no_sign_in_the_feeds(client):
    from django.urls import reverse

    _cats, gym = signed_club(signs=("pram", "book", "leaf"))
    assert b"signs.svg" not in client.get(reverse("session_calendar", args=[gym.public_id])).content
    assert b"signs.svg" not in client.get(reverse("club_calendar")).content


def test_the_editors_home_preview_links_the_signs_it_shows(admin_client):
    def preview():
        return admin_client.get("/admin/theming/appearance/preview/", {"page": "home"}, **EN).content.decode()

    signed_club(signs=("pram", "", ""))
    html = preview()
    assert BADGE.search(html) and html.count(LINK) == 1
    Category.objects.update(sign="")
    html = preview()
    assert html.count(LINK) == 1 and not BADGE.search(html) and '<i class="dot"' in html  # Ruling 2068
    Category.objects.update(colour="")
    html = preview()
    assert LINK not in html and not BADGE.search(html)


# ---- Only what a card draws counts (Ruling 2062) ----

MORE_ONE = ('<span class="category-label" role="listitem"><span aria-hidden="true">+1</span>'
            '<span class="vh">1 more</span></span>')


def four_and_plain(behind=None):
    """The review's case: «Four» has Aaa, Bbb, Ccc and, last in order, Zzz with the puzzle (or
    the sign and colour in `behind`), so a card or row draws the first three and «+1»; «Plain»
    has Ccc alone. The three drawn have no mark: a colour's dot would bring the link (Ruling 2068)."""
    from tests.factories import make_session

    aaa, bbb = Category.objects.create(name="Aaa"), Category.objects.create(name="Bbb")
    ccc = Category.objects.create(name="Ccc", order=0)
    zzz = Category.objects.create(name="Zzz", order=9, **(behind or {"sign": "puzzle"}))
    four = make_session(title="Four")
    four.categories.add(aaa, bbb, ccc, zzz)
    plain = make_session(title="Plain")
    plain.categories.add(ccc)
    return four, plain


def run_of(html, title):
    """The labels on the card or row of the session with this title."""
    return re.search(r'<span class="categories" role="list">(.*?)</span></span>$', card(html, title), re.S | re.M).group(1)


BEHIND = [{"sign": "puzzle"}, {"colour": "red"}]


@pytest.mark.parametrize("behind", BEHIND)
def test_a_sign_or_a_colour_behind_the_plus_brings_no_link(client, behind):
    _four, plain = four_and_plain(behind)
    html = session_page(client, plain)
    more = html.split('<section class="more-sessions"')[1]
    assert run_of(more, "Four") == " ".join([label("Aaa"), label("Bbb"), label("Ccc"), MORE_ONE])
    assert LINK not in html and not BADGE.search(html) and '<i class="dot"' not in html


@pytest.mark.parametrize("behind", BEHIND)
def test_the_editors_preview_counts_only_the_drawn_labels(admin_client, behind):
    four_and_plain(behind)
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "home"}, **EN).content.decode()
    assert run_of(html, "Four") == " ".join([label("Aaa"), label("Bbb"), label("Ccc"), MORE_ONE])
    assert LINK not in html and not BADGE.search(html) and '<i class="dot"' not in html


def test_the_home_row_still_draws_every_category(client):
    """The row shows every category in use, so the sign behind a card's «+1» is in it."""
    four_and_plain()
    html = home(client)
    assert f'<span>{sign("puzzle")}Zzz</span>' in nav(html) and run_of(html, "Four").endswith(MORE_ONE)
    assert html.count(LINK) == 1


def test_the_cards_and_the_link_take_one_count(client, admin_client, monkeypatch):
    """One number says how many labels a card draws, for the template and the views alike, so
    the link cannot drift from what is drawn."""
    from signups import categories

    assert categories.CARD_LABELS == 3
    _four, plain = four_and_plain()
    monkeypatch.setattr(categories, "CARD_LABELS", 4)
    html = session_page(client, plain)
    assert run_of(html.split('<section class="more-sessions"')[1], "Four").endswith(label("Zzz", sign("puzzle")))
    assert LINK in html
    preview = admin_client.get("/admin/theming/appearance/preview/", {"page": "home"}, **EN).content.decode()
    assert run_of(preview, "Four").endswith(label("Zzz", sign("puzzle"))) and LINK in preview


# ---- signs.css (Rulings 2007, 2025) ----

SIGNS_CSS = ROOT / "signups/static/signups/signs.css"


def signs_css():
    return SIGNS_CSS.read_text(encoding="utf-8")


def test_signs_css_stays_in_its_budget():
    assert len(signs_css().encode()) <= 1500  # Ruling 2071: 1,400 before the dots' rule


def test_the_sizes_and_the_spacing():
    css = re.sub(r"/\*.*?\*/", "", signs_css(), flags=re.S)
    css = css[:css.index("@media")]  # the forced colours' block has its own test
    rules = dict(re.findall(r"([^{}]+)\{([^{}]*)\}", css))
    rules = {selector.strip(): body for selector, body in rules.items()}
    assert "inline-size:1.125em" in rules[".sign"] and "block-size:1.125em" in rules[".sign"]
    assert "flex:none" in rules[".sign"] and "flex:none" in rules[".sign-disc"]
    disc_rule = rules[".sign-disc"]
    assert "inline-size:1.25em" in disc_rule and "block-size:1.25em" in disc_rule and "border-radius:50%" in disc_rule
    assert "background" not in disc_rule and "color" not in disc_rule  # the inline style's
    assert "inline-size:.875em" in rules[".sign-disc .sign"] and "block-size:.875em" in rules[".sign-disc .sign"]
    spacing = next(body for selector, body in rules.items() if "margin-inline-end:.3em" in body)
    assert spacing
    assert "display:inline-block" in rules[".category-label:has(.sign)"]


def test_no_dot_is_left_at_the_end_of_a_line():
    """Ruling 2067: a label with a sign is one inline block, and site.css puts the «·» inside the
    label before it, so a wrap left «Ganze Familie ·» at a line's end. Before a label that starts
    with a sign the dot goes (the sign separates them) and a space as wide stands in; between two
    labels without a sign the dot stays. Ruling 2068: a label with a colour's dot is an inline
    block too (site.css), so the same before a dot; before «+N», which has neither, it stays."""
    source = signs_css()
    assert "/* No dot before a sign or a colour (Rulings 2067, 2068) */" in source
    css = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    rules = {selector.strip(): body for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css[:css.index("@media")])}
    # (0,3,1) beats site.css's `.category-label:not(:last-child)::after` (0,2,1) in any order;
    # a disc holds its sign, so `+* :is(.sign,.dot)` finds all three kinds (Ruling 2071).
    before = ".categories .category-label:has(+* :is(.sign,.dot))"
    assert rules[before + "::after"] == "content:none"
    assert rules[before] == "margin-inline-end:.55em"
    assert css.count(":has(+*") == 2 and ":has(+* .sign)" not in css


def test_the_admin_grid_spaces_a_sign_as_a_colour_dot():
    """Ruling 2065: in the sign grid the drawing and its word were 7.8 px apart, the label's gap
    and the sign's own margin together, against 3.9 px after a colour dot. The gap alone now
    spaces them, as wide as the dot's margin."""
    css = re.sub(r"/\*.*?\*/", "", signs_css(), flags=re.S)
    rules = {selector.strip(): body for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css[:css.index("@media")])}
    base = (ROOT / "theming/templates/admin/base_site.html").read_text(encoding="utf-8")
    dot_margin = re.search(r"\.dot\{[^}]*margin-inline-end:([^;}]+)", base).group(1)
    assert re.search(r"(?:^|;)gap:([^;}]+)", rules["#id_sign label"]).group(1) == dot_margin == ".3em"
    assert re.search(r"(?:^|;)margin:0(?:;|$)", rules["#id_sign .sign"])


def test_forced_colours_keep_the_shape():
    css = signs_css()
    block = re.search(r"@media \(forced-colors: ?active\) ?\{(.*)\}\s*$", css, re.S).group(1)
    assert re.search(r"\.sign-disc\{[^}]*border:1px solid CanvasText", block)
    assert re.search(r"\.sign-disc \.sign\{[^}]*color:CanvasText", block)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", css)  # the colours come from the page


def test_a_printed_sign_is_bare_in_the_text_colour():
    """Ruling 2061: a browser drops backgrounds when it prints, so a blue disc's white sign would
    print white on white. In print every disc lets go of its colour and its ink, beating the
    inline style, and the sign prints bare in the text's colour, as Ruling 2006 meant."""
    css = signs_css()
    block = re.search(r"@media print\{(.*?\})\}", css, re.S).group(1)
    assert block == ".sign-disc{background:none!important;color:inherit!important}"


def test_site_css_is_not_touched():
    site = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    assert ".sign" not in site and "signs.css" not in site


# ---- The organiser area (Rulings 2008, 2026) ----

SIGNS_LINK = '<link href="/static/signups/signs.css" media="all" rel="stylesheet">'


def admin_page(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_category_form_has_the_signs_after_the_colours(admin_client):
    from django.contrib import admin as django_admin
    from django.urls import reverse

    from signups.admin import CategoryAdmin

    assert CategoryAdmin.fields == ["name", "order", "colour", "sign"]
    assert CategoryAdmin.radio_fields == {"colour": django_admin.HORIZONTAL, "sign": django_admin.HORIZONTAL}
    html = admin_page(admin_client, reverse("admin:signups_category_add"))
    assert html.index('id="id_colour_label"') < html.index('id="id_sign_label"')
    assert '<label id="id_sign_label">Sign:</label>' in html
    group = re.search(r'<div id="id_sign" role="group" aria-labelledby="id_sign_label" '
                      r'class="radiolist inline">(.*?</label>\n</div>)\n</div>', html, re.S).group(1)
    assert re.findall(r'name="sign" value="([^"]*)"', group) == ["", *SIGNS]
    # No sign first, chosen for a new category, without a picture: as Django writes it.
    assert re.search(r'<label for="id_sign_0"><input type="radio" name="sign" value=""[^>]* checked>\n '
                     r'No sign</label>', group)
    for n, (key, name) in enumerate(zip(SIGNS, LABELS), start=1):
        # The radio, then the sign, then its name.
        assert re.search(rf'<label for="id_sign_{n}"><input type="radio" name="sign" value="{key}"[^>]*>\n '
                         rf'{re.escape(sign(key))}{name}</label>', group)
    assert group.count('<svg class="sign"') == 12 and "sign-disc" not in group
    # The colours keep their seven dots, and no sign.
    colours = re.search(r'<div id="id_colour" role="group".*?</div>\n</div>', html, re.S).group(0)
    assert colours.count('class="dot"') == 7 and "sign" not in colours
    assert html.count(SIGNS_LINK) == 1


def test_the_category_form_saves_a_sign_and_refuses_an_unknown_one(admin_client):
    from django.urls import reverse

    url = reverse("admin:signups_category_add")
    response = admin_client.post(url, {"name": "Toddlers", "order": 1, "colour": "", "sign": "pram"}, **EN)
    assert response.status_code == 302 and Category.objects.get().sign == "pram"
    response = admin_client.post(url, {"name": "Parents", "order": 2, "colour": "", "sign": "moon"}, **EN)
    assert response.status_code == 200 and list(response.context["adminform"].form.errors) == ["sign"]
    # Left out, as a form from before this round posts it: no sign.
    assert admin_client.post(url, {"name": "Parents", "order": 2, "colour": ""}, **EN).status_code == 302
    assert Category.objects.get(name="Parents").sign == ""


def test_an_unknown_sign_shows_and_saves_as_no_sign(admin_client):
    """Ruling 2001: a later version's sign shows as «No sign», so a save never stops on it."""
    from django.urls import reverse

    category = Category.objects.create(name="Toddlers", colour="sky")
    Category.objects.filter(pk=category.pk).update(sign="moon")
    change = reverse("admin:signups_category_change", args=[category.pk])
    html = admin_page(admin_client, change)
    assert re.search(r'<input type="radio" name="sign" value=""[^>]* checked>', html)
    assert admin_client.post(change, {"name": "Toddlers", "order": 0, "colour": "sky", "sign": ""}, **EN).status_code == 302
    category.refresh_from_db()
    assert category.sign == "" and category.colour == "sky"


def test_the_category_list_has_a_sign_column_after_the_name(admin_client):
    from django.urls import reverse

    Category.objects.create(name="Toddlers", colour="orange", sign="pram", order=1)
    Category.objects.create(name="Parents", order=2)
    Category.objects.create(name="Old", order=3, sign="moon")
    Category.objects.create(name="Forest", order=4, sign="leaf")
    html = admin_page(admin_client, reverse("admin:signups_category_changelist"))
    columns = re.findall(r'<th scope="col" class="[^"]*column-(\w+)', html)
    assert columns == ["name", "sign_column", "colour_column", "order", "coming_sessions"]
    assert '<th scope="col" class="column-sign_column">\n   \n   <div class="text"><span>Sign</span></div>' in html
    cells = re.findall(r'<td class="field-sign_column">(.*?)</td>', html)
    # The bare sign, as the form shows it, and its name on one line; nothing for none.
    assert cells == [f'<span class="nowrap">{sign("pram")}Pram</span>', "-", "-", f'<span class="nowrap">{sign("leaf")}Leaf</span>']
    assert 'name="form-0-order"' in html and 'name="form-0-sign"' not in html  # the order alone
    assert html.count(SIGNS_LINK) == 1


def test_the_sessions_category_boxes_show_the_badges(admin_client):
    from django.urls import reverse

    disc_one = Category.objects.create(name="Toddlers", colour="red", sign="ball", order=1)
    bare = Category.objects.create(name="Crafts", sign="brush", order=2)
    dotted = Category.objects.create(name="Parents", colour="blue", order=3)
    plain = Category.objects.create(name="Grandparents", order=4)
    html = admin_page(admin_client, reverse("admin:signups_session_add"))
    group = re.search(r'<div id="id_categories"[^>]*>(.*?</label>\n</div>)\n</div>', html, re.S).group(1)
    for n, (category, mark) in enumerate([(disc_one, disc("ball", "red")), (bare, sign("brush")),
                                          (dotted, dot("blue")), (plain, "")]):
        assert re.search(
            rf'<label for="id_categories_{n}"><input type="checkbox" name="categories" value="{category.pk}"[^>]*>\n '
            rf'{re.escape(mark)}{category.name}</label>', group), category.name
    assert html.count(SIGNS_LINK) == 1


def test_the_admin_keeps_one_dot_rule_and_no_sign_rule_inline(admin_client):
    from django.urls import reverse

    html = admin_page(admin_client, reverse("admin:signups_category_changelist"))
    assert len(re.findall(r"\.dot\{([^}]*)\}", html)) == 1
    style = "".join(re.findall(r"<style>(.*?)</style>", html, re.S))
    assert ".sign" not in style


# ---- The examples (Ruling 2029) ----

def test_the_example_categories_have_signs(settings):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    assert list(Category.objects.values_list("name", "colour", "sign", "is_example")) == [
        ("Toddlers", "orange", "pram", True), ("School children", "sky", "book", True),
        ("Whole family", "green", "star", True),
    ]


@pytest.mark.parametrize("own_sign", ["tent", ""])
def test_a_clubs_own_category_of_an_examples_name_keeps_its_sign(settings, own_sign):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    own = Category.objects.create(name="toddlers", order=7, colour="", sign=own_sign)
    demo.create_examples()
    own.refresh_from_db()
    assert (own.sign, own.colour, own.is_example) == (own_sign, "", False)
    assert dict(Category.objects.filter(is_example=True).values_list("name", "sign")) == {
        "School children": "book", "Whole family": "star",
    }
    demo.remove_examples()
    assert list(Category.objects.all()) == [own] and own.sign == own_sign


def test_the_examples_show_their_badges_on_the_home_page(client, settings):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    demo.create_examples()
    html = home(client)
    assert [m.group(0) for m in BADGE.finditer(nav(html))] == [
        disc("pram", "orange"), disc("book", "sky"), disc("star", "green")]
    assert LINK in html
