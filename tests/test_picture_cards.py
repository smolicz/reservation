"""Round 25: picture cards on the home page (Rulings 239-245, §8)."""
import importlib
import re
from datetime import timedelta
from io import StringIO
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree

import pytest
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.templatetags.static import static
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation

from signups import messages
from signups.models import Category, Session
from signups.pictures import picture_url
from tests.factories import make_picture, make_session
from tests.test_appearance_admin import CHANGE_URL, EN, PREVIEW_URL, form_data, set_appearance
from tests.test_categories_home import future
from tests.test_earlier_looks import MODERN, labels, page, row_buttons
from tests.test_email_html import fixed_signup
from tests.test_first_steps import card, progress, save_appearance
from tests.test_member_pictures import picture_queries
from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook
from theming.presets import PRESETS
from theming.theme import current_theme, theme_from

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
CARDS_CSS = ROOT / "signups/static/signups/cards.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
PATTERNS = ROOT / "theming/static/theming/patterns"
KINDS = ("dots", "waves", "confetti")
# §8.4, binding: one column on phones, two from 37rem, three from 55rem at 20.75rem at most.
SIZES = ("(min-width: 55rem) min(20.75rem, calc((100vw - 4rem) / 3)), "
         "(min-width: 37rem) calc((100vw - 3rem) / 2), calc(100vw - 2rem)")
PANEL = '<span class="session-panel" aria-hidden="true"></span>'
MASKS = "@supports ((mask-image: url(x)) or (-webkit-mask-image: url(x))) {"
HELP = ("Picture cards show each session's picture large, in up to three columns on wide screens. "
        "Best when most sessions have a picture.")
OLD = {"accent": "#1f6f5c", "background": "plain", "font": "standard", "corners": "soft",
       "header": "light", "pattern": "none", "layout": "cards", "dark_mode": "auto",
       "second_colour": "", "heading_font": "same", "text_size": "standard", "card_style": "soft", "motion": "none",
       "edge": "straight", "buttons": "filled", "heading_style": "standard"}


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


# --- the choice (§8.1, §8.2) -------------------------------------------------

def test_layout_field_defaults_to_list_and_offers_two_choices():
    field = Appearance._meta.get_field("layout")
    assert field.default == "list" and field.max_length == 10
    assert Appearance.load().layout == "list"
    assert Appearance.Layout.values == ["list", "cards"]
    with translation.override("en"):
        assert [str(label) for label in Appearance.Layout.labels] == ["List", "Picture cards"]
        assert str(field.verbose_name) == "Layout of the home page"
        assert str(field.help_text) == HELP
    names = [field.name for field in Appearance._meta.fields]
    # Round 61's edge, round 84's buttons and round 88's headings between them (Rulings 1724, 3923, 4336).
    assert names[names.index("pattern") + 4] == "layout"
    # History keeps any value: no choices, so a value a later version drops still loads.
    earlier = EarlierLook._meta.get_field("layout")
    assert earlier.default == "list" and not earlier.choices and earlier.max_length == 10


def test_migration_only_adds_the_two_fields():
    migration = importlib.import_module("theming.migrations.0009_layout").Migration
    assert migration.dependencies == [("theming", "0008_alter_appearance_pattern")]
    assert [(op.__class__.__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "appearance", "layout"), ("AddField", "earlierlook", "layout"),
    ]
    appearance, earlier = (op.field for op in migration.operations)
    assert appearance.default == "list" and appearance.choices == [
        ("list", "List"), ("cards", "Picture cards"),
    ]
    assert earlier.default == "list" and not earlier.choices


def test_models_need_no_further_migration():
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_layout_is_part_of_the_look_after_pattern():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 27 added the second colour, round 28 the heading font, round 30 the text size, round 61 the edge, round 84 the buttons, round 88 the headings' style
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


@pytest.mark.parametrize("stored,expected", [
    ("list", "list"), ("cards", "cards"), ("grid", "list"), ("", "list"), ('" onload="', "list"),
])
def test_the_theme_takes_only_a_known_layout(stored, expected):
    """It ends up in a class name, so only a value the model offers."""
    Appearance.load()
    Appearance.objects.update(layout=stored)  # written outside the form
    assert theme_from(Appearance.objects.get()).layout == expected


def test_earlier_look_keeps_and_labels_layout(admin_client):
    now = timezone.now()
    record_earlier_look(OLD, {**OLD, "layout": "list"}, now)
    assert EarlierLook.objects.get().layout == "cards"
    EarlierLook.objects.all().delete()
    # A change of layout alone, saved in the editor, keeps the old look.
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(layout="cards")).status_code == 302
    assert Appearance.objects.get().layout == "cards"
    assert list(EarlierLook.objects.values_list("layout", flat=True)) == ["list"]
    EarlierLook.objects.all().delete()
    # Labelled only where layouts differ, after the pattern and before dark mode.
    set_appearance(**MODERN)  # a list
    EarlierLook.objects.create(**{**MODERN, "layout": "cards", "pattern": "dots", "dark_mode": "off"},
                               used_until=now)
    EarlierLook.objects.create(**{**MODERN, "layout": "list", "corners": "round"},
                               used_until=now - timedelta(hours=1))
    assert labels(admin_client) == [  # only what differs from the saved look (Ruling 4810, round 93)
        "Dots · Picture cards · and 1 more setting",  # two settings, then the rest (Ruling 4863)
        "Round corners",
    ]
    first, second = row_buttons(page(admin_client))
    assert 'data-layout="cards"' in first and 'data-layout="list"' in second


def test_an_unknown_layout_in_history_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "layout": "masonry"}, used_until=timezone.now())
    assert labels(admin_client) == ["masonry"]  # Ruling 4810
    (button,) = row_buttons(page(admin_client))
    assert 'data-layout="masonry"' in button  # the script sets only a value the select offers


def test_first_steps_look_step_counts_layout(admin_client):
    save_appearance(layout="cards")
    assert progress(card(admin_client)) == ("1", "3")


def test_editor_shows_layout_select_after_pattern_with_help(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    # Each name once: a group of cards' radios share theirs (round 94, Ruling 4932).
    names = list(dict.fromkeys(re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)))
    start = names.index("pattern")
    # Round 36: the layout is "Home page", before "Cover picture" (Rulings 423, 429).
    # Round 53 (Ruling 915); round 61's edge closes "Shapes and header" (Ruling 1701).
    assert names[start:start + 4] == ["pattern", "edge", "layout", "month_overview"]
    select = re.search(r'<select name="layout"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("list", "List"), ("cards", "Picture cards"),
    ]
    assert '<option value="list" selected>' in select
    assert ">Layout of the home page:</label>" in html
    assert HELP in html


def test_the_editor_saves_a_layout_and_refuses_an_unknown_one(admin_client):
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(layout="cards")).status_code == 302
    assert Appearance.objects.get().layout == "cards"
    response = admin_client.post(CHANGE_URL, form_data(layout="masonry"), **EN)
    assert response.status_code == 200 and "Select a valid choice." in response.content.decode()
    assert Appearance.objects.get().layout == "cards"


def test_script_sends_layout_and_presets_leave_it(admin_client):
    script = SCRIPT.read_text()
    assert 'const names = ["accent", "background", "font", "corners", "header"];' in script
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in script
    # Ready-made styles carry no layout, so a click keeps the chosen one (as with the pattern).
    assert all("layout" not in preset for preset in PRESETS)
    set_appearance(layout="cards")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    assert ready_made.count("data-header=") == len(PRESETS) and "data-layout" not in ready_made
    # The previews open with the saved layout.
    sources = re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)
    assert sum("layout=cards" in src for src in sources) == 3


# --- the cards on the home page (§8.3-§8.6, §8.9) ------------------------------

def home(client, query=""):
    response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return response.content.decode()


def lists(html):
    return re.findall(r'<ul class="session-list[^"]*" role="list">', html)


def thumbs(html):
    return re.findall(r'<img class="session-thumb"[^>]*>', html)


def amp(url):
    return url.replace("&", "&amp;")


def test_list_markup_unchanged_by_default(client):
    plain = make_session(title="Plain")
    pictured = make_session(title="Pictured", starts_at=plain.starts_at + timedelta(days=1))
    picture = make_picture(pictured, size=(1600, 1000), focus="bottom")
    html = home(client)
    assert current_theme().layout == "list"
    assert lists(html) == ['<ul class="session-list" role="list">']
    small = amp(picture_url(pictured.public_id, "small", picture.updated_at))
    assert thumbs(html) == [
        f'<img class="session-thumb" src="{small}" alt="" width="{picture.small_width}" '
        f'height="{picture.small_height}" loading="lazy" decoding="async" '
        f'style="object-position:center bottom;view-transition-name:pic-{pictured.public_id};'
        'view-transition-class:session-picture">'
    ]
    plain_card, pictured_card = html.split('<a class="card session-card"')[1:]
    assert pictured_card.split("</a>")[0].endswith("</span>\n      " + thumbs(html)[0] + "\n    ")
    assert plain_card.split("</a>")[0].endswith("</span>\n      \n    ")
    assert "session-panel" not in html and "srcset" not in html and "cards.css" not in html


def test_cards_class_and_pattern_class(client):
    make_session()
    set_appearance(layout="cards")
    assert lists(home(client)) == ['<ul class="session-list session-cards" role="list">']
    for kind in KINDS:
        set_appearance(pattern=kind)
        assert lists(home(client)) == [
            f'<ul class="session-list session-cards session-cards-pattern-{kind}" role="list">'
        ]
    Appearance.objects.update(pattern='"><b>')  # written outside the form
    cache.clear()
    html = home(client)
    assert lists(html) == ['<ul class="session-list session-cards" role="list">'] and "<b>" not in html
    # A list club's pattern stays in the header band.
    set_appearance(layout="list", pattern="dots")
    assert lists(home(client)) == ['<ul class="session-list" role="list">']


def test_card_picture_has_srcset_sizes_focus_and_transition_names(client):
    session = make_session()
    picture = make_picture(session, size=(1600, 1000), focus="top")
    set_appearance(layout="cards")
    html = home(client)
    (img,) = thumbs(html)
    small = amp(picture_url(session.public_id, "small", picture.updated_at))
    large = amp(picture_url(session.public_id, "large", picture.updated_at))
    assert (picture.small_width, picture.width) == (640, 1600)
    assert img == (
        f'<img class="session-thumb" src="{small}" srcset="{small} 640w, {large} 1600w" '
        f'sizes="{SIZES}" alt="" width="640" height="{picture.small_height}" '
        f'style="object-position:center top;view-transition-name:pic-{session.public_id};'
        'view-transition-class:session-picture">'
    )
    assert "fetchpriority" not in html.split("</head>", 1)[1]  # the cover has it, not the cards
    assert f'class="date-tile" style="view-transition-name:date-{session.public_id}"' in html


def test_srcset_omitted_when_large_is_not_larger(client):
    session = make_session()
    picture = make_picture(session, size=(600, 400))
    assert (picture.width, picture.small_width) == (600, 600)
    set_appearance(layout="cards")
    html = home(client)
    (img,) = thumbs(html)
    assert "session-cards" in html  # a card, and still no second candidate of the same width
    assert "srcset" not in img and "sizes=" not in img
    assert 'width="600" height="400"' in img


def test_first_three_cards_are_eager_and_the_rest_lazy(client):
    for day in (3, 5, 7, 9, 11):
        make_picture(make_session(title=f"March {day}", starts_at=future(3, day)))
    for day in (2, 4):
        make_picture(make_session(title=f"April {day}", starts_at=future(4, day)))
    set_appearance(layout="cards")
    lazy = 'loading="lazy" decoding="async"'
    images = thumbs(home(client))
    assert [lazy in img for img in images] == [False, False, False, True, True, True, True]
    assert all("loading=" not in img and "decoding=" not in img for img in images[:3])
    # Cards, not pictures, are counted, and only the first month's.
    first = Session.objects.get(title="March 3")
    first.picture.delete()
    Session.objects.filter(title__in=["March 9", "March 11"]).delete()
    images = thumbs(home(client))
    assert [lazy in img for img in images] == [False, False, True, True]


def test_session_without_picture_gets_an_aria_hidden_panel(client):
    plain = make_session(title="Plain")
    make_picture(make_session(title="Pictured", starts_at=plain.starts_at + timedelta(days=1)))
    set_appearance(layout="cards")
    html = home(client)
    assert html.count(PANEL) == 1 and len(thumbs(html)) == 1
    # In the picture's place: after the text, the last thing in the card's link.
    plain_card = html.split('<a class="card session-card"')[1].split("</a>")[0]
    assert plain_card.endswith("</span>\n      " + PANEL + "\n    ")
    assert "Plain" in plain_card
    set_appearance(layout="list")
    assert "session-panel" not in home(client)


def test_sessions_keep_order_and_month_headings(client):
    for month, day in ((3, 20), (3, 4), (5, 1), (4, 12)):
        make_session(title=f"{month}/{day}", starts_at=future(month, day))
    listed = home(client)
    set_appearance(layout="cards")
    carded = home(client)

    def outline(html):
        return re.findall(r'<h2 class="month">([^<]*)</h2>|<strong>([^<]*)</strong>', html)

    assert outline(carded) == outline(listed)
    assert [title for _month, title in outline(carded) if title] == ["3/4", "3/20", "4/12", "5/1"]
    # Each month keeps its own list right under its heading.
    assert len(re.findall(r'</h2>\s*<ul class="session-list session-cards" role="list">', carded)) == 3


def test_category_labels_and_the_row_stay_in_the_cards_layout(client):
    toddlers = Category.objects.create(name="Toddlers", order=1)
    school = Category.objects.create(name="School children", order=2)
    make_session(title="Gym").categories.add(toddlers, school)
    make_session(title="Lanterns", starts_at=timezone.now() + timedelta(days=9)).categories.add(school)
    set_appearance(layout="cards")
    html = home(client)
    assert '<nav class="category-row" aria-label="Categories">' in html
    gym = html.split('<a class="card session-card"')[1].split("</a>")[0]
    text = gym.split('<span class="session-text">', 1)[1]
    assert ('<span class="categories" role="list"><span class="category-label" role="listitem">Toddlers'
            '</span> <span class="category-label" role="listitem">School children</span></span>') in text
    filtered = home(client, f"?category={toddlers.slug}")
    assert "Gym" in filtered and "Lanterns" not in filtered and "session-cards" in filtered


def test_no_extra_queries_in_cards_layout(client):
    for n in range(4):
        session = make_session(title=f"S{n}", starts_at=timezone.now() + timedelta(days=n + 1))
        if n % 2:
            make_picture(session)
    home(client)  # the appearance is cached from here on
    with CaptureQueriesContext(connection) as listed:
        home(client)
    set_appearance(layout="cards")
    home(client)
    with CaptureQueriesContext(connection) as carded:
        html = home(client)
    assert "session-cards" in html and html.count("srcset=") == 2
    assert len(carded.captured_queries) == len(listed.captured_queries)
    assert len(picture_queries(carded)) == 1  # joined into the session query, without the bytes


def test_cards_stylesheet_linked_only_for_cards(client):
    session = make_session()
    link = f'<link rel="stylesheet" href="{static("signups/cards.css")}">'
    assert "cards.css" not in home(client)
    set_appearance(layout="cards")
    html = home(client)
    assert html.count(link) == 1
    head = html.split("</head>", 1)[0]
    assert head.index(static("signups/site.css")) < head.index(link)
    detail = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    assert "cards.css" not in detail and "session-cards" not in detail
    assert finders.find("signups/cards.css") == str(CARDS_CSS)


def test_preview_follows_unsaved_layout_and_ignores_invalid_one(admin_client):
    make_session()
    set_appearance()
    html = admin_client.get(PREVIEW_URL, {"layout": "cards"}, **EN).content.decode()
    assert '<ul class="session-list session-cards" role="list">' in html and "cards.css" in html
    set_appearance(layout="cards")
    html = admin_client.get(PREVIEW_URL, {"layout": "grid"}, **EN).content.decode()
    assert "session-cards" in html  # an invalid value keeps the saved one
    html = admin_client.get(PREVIEW_URL, {"layout": "list"}, **EN).content.decode()
    assert "session-cards" not in html and "cards.css" not in html
    session = admin_client.get(PREVIEW_URL, {"layout": "cards", "page": "session"}, **EN)
    assert "cards.css" not in session.content.decode()
    assert Appearance.objects.get().layout == "cards"  # nothing saved


def test_session_page_emails_and_poster_unchanged_with_cards(admin_client, client):
    signup = fixed_signup()
    session = signup.session
    make_picture(session)
    detail_url = reverse("session_detail", args=[session.public_id])
    poster_url = reverse("admin:signups_session_poster", args=[session.pk])

    def outputs():
        message = messages.build_message(messages.CONFIRM, signup)
        detail = client.get(detail_url, **EN).content.decode()
        poster = admin_client.get(poster_url, **EN).content.decode()
        # Saving the look gives the icons and logo a new ?v=; forms get a new token.
        unversioned = [re.sub(r"v=[0-9a-f]+|value=\"[A-Za-z0-9]{64}\"", "", page)
                       for page in (detail, poster)]
        return [message.html, message.body, *unversioned]

    set_appearance(pattern="dots")
    listed = outputs()
    set_appearance(layout="cards")
    carded = outputs()
    assert carded == listed
    for part in carded:
        assert "session-cards" not in part and "session-panel" not in part and "cards.css" not in part


# --- the stylesheet --------------------------------------------------------

def css():
    return CARDS_CSS.read_text(encoding="utf-8")


def rule(selector):
    match = re.search(r"(?:^|\n|\})\s*" + re.escape(selector) + r" \{([^{}]*)\}", css())
    assert match, selector
    return match.group(1)


def test_cards_css_stays_within_budget():
    # The final review added 500 (Rulings 323, 325, 327), 3601 200, 3654b 100 (the chosen card's outline).
    assert len(CARDS_CSS.read_bytes()) <= 3800
    # site.css is not touched (§8.6): it knows nothing of cards.
    assert "session-cards" not in SITE_CSS.read_text() and "session-panel" not in SITE_CSS.read_text()


def test_cards_css_widens_only_with_a_grid():
    text = css()
    assert text.count("--col") == 1
    assert "--col: 64rem;" in rule("body:has(.session-cards)")
    assert "max-width: 34rem;" in rule(".welcome, .subscribe")
    # At most three columns: a fourth does not fit in 64rem, three do.
    column = float(re.search(r"minmax\(min\(100%, ([\d.]+)rem\), 1fr\)", text).group(1))
    gap = float(re.search(r"\.session-list \{[^}]*\bgap: ([\d.]+)rem", SITE_CSS.read_text()).group(1))
    gap = float(re.search(r"\bcolumn-gap: ([\d.]+)rem", rule(".session-cards")).group(1)) \
        if "column-gap" in rule(".session-cards") else gap
    assert 3 * column + 2 * gap <= 64 < 4 * column + 3 * gap
    # The breakpoints in sizes are where two and three columns start.
    assert 2 * column + gap + 2 <= 37 and 3 * column + 2 * gap + 2 <= 55
    assert (64 - 2 * gap) / 3 <= 20.75


def test_no_dense_packing():
    text = css()
    assert "dense" not in text and "grid-auto-flow" not in text
    assert not re.search(r"(?<![\w-])order\s*:", text)  # reading order is the source order
    assert ("grid-template-columns: repeat(auto-fill, minmax(min(100%, 17rem), 1fr));"
            in rule(".session-cards"))


def test_card_picture_panel_and_date_tile_share_the_top():
    assert "aspect-ratio: 3 / 2;" in rule(".session-cards .session-thumb, .session-panel")
    assert "object-fit: cover;" in rule(".session-cards .session-thumb, .session-panel")
    panel = rule(".session-panel")
    assert ("background: var(--bg); background: color-mix(in srgb, var(--accent-edge) 12%, var(--card));"
            in panel)
    tile = rule(".session-cards .date-tile")
    for part in ("grid-area: 1 / 1;", "align-self: end;", "justify-self: start;",
                 "transform: translateY(50%);", "position: relative;", "z-index: 1;",
                 # Round 27: the ring takes the second colour's edge when there is one.
                 "box-shadow: inset 0 0 0 1.5px var(--second-edge, var(--accent-edge)), 0 0 0 "):
        assert part in tile, part
    assert "var(--card);" in tile.split("box-shadow:", 1)[1]
    card = rule(".session-cards .session-card")
    assert "display: grid;" in card and "overflow: hidden;" in card and "padding: 0;" in card


@pytest.mark.parametrize("kind", KINDS)
def test_panel_tile_sizes_match_the_svg_files(kind):
    root = ElementTree.parse(PATTERNS / f"{kind}.svg").getroot()
    width, height = int(root.get("width")), int(root.get("height"))
    declarations = rule(f".session-cards-pattern-{kind}")
    assert f"--size: {width}px {height}px;" in declarations
    url = re.search(r'--tile: url\("([^"]+)"\);', declarations).group(1)
    assert urljoin(static("signups/cards.css"), url) == static(f"theming/patterns/{kind}.svg")


def test_panel_pattern_is_drawn_only_where_masks_work():
    text = css()
    # The masks' block, and Ruling 3601's subgrid block (no mask in it).
    assert text.count("@supports") == 2 and text.count(MASKS) == 1
    before, inside = text.split(MASKS, 1)
    inside, after = inside.split("\n}\n", 1)
    assert "mask" not in before + after.replace("forced-colors", "")
    assert "::before" not in before
    assert inside.count("{") == 1 and ".session-panel::before {" in inside
    assert "background: color-mix(in srgb, var(--accent-edge) 28%, transparent);" in inside
    assert "-webkit-mask: var(--tile) 0 0 / var(--size) repeat;" in inside
    assert inside.index("-webkit-mask:") < inside.index(" mask:")
    assert "animation" not in text and "transition" not in text
    # None in forced colours, by a rule as specific as the one that draws it and later;
    # in print no panel and one card under the other.
    drawing = inside.split("{", 1)[0].strip()
    assert drawing == '[class*="session-cards-pattern-"] .session-panel::before'
    assert re.search(r"@media \(forced-colors: active\) \{\s*\.session-cards \.session-panel::before "
                     r"\{ content: none; \}", after)
    printed = after.split("@media print {", 1)[1]
    assert re.search(r"\.session-panel \{ display: none; \}", printed)
    assert re.search(r"\.session-cards \{ display: block; \}", printed)


# ---- Final review (Rulings 323–327) ----

def media_block(text, query):
    start = text.index("@media " + query + " {")
    depth, i = 0, text.index("{", start)
    for i in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return text[start:i + 1]
    raise AssertionError(query)


def test_one_column_has_shorter_pictures_and_panels():
    """Ruling 323: 2:1 pictures and 4:1 panels in one column; 3:2 stays from two columns."""
    block = media_block(css(), "(max-width: 36.99rem)")
    assert re.search(r"\.session-cards \.session-thumb \{\s*aspect-ratio: 2 / 1;\s*\}", block)
    assert re.search(r"\.session-panel \{\s*aspect-ratio: 4 / 1;\s*\}", block)
    # Two columns start at 37rem (the sizes breakpoint), so the media query ends just before.
    assert "aspect-ratio: 3 / 2;" in rule(".session-cards .session-thumb, .session-panel")


def test_a_long_word_breaks_inside_the_session_text():
    """Ruling 324: the grid items of a session's text may shrink, in the list and the cards."""
    assert re.search(r"(?:^|\n)\.session-text > \* \{\s*min-width: 0;\s*\}", SITE_CSS.read_text())


def test_date_tile_has_an_outline_in_forced_colours():
    """Ruling 325: forced colours drop the tile's rings; an outline keeps its edge."""
    block = media_block(css(), "(forced-colors: active)")
    assert re.search(r"\.session-cards \.date-tile \{\s*outline: 2px solid CanvasText;\s*\}", block)


def test_chips_keep_a_pill_on_one_line_and_a_box_on_two():
    """Ruling 326."""
    chip = re.search(r"\n\.chip \{(.*?)\}", SITE_CSS.read_text(), re.S).group(1)
    assert "border-radius: 1.1em;" in chip and "999px" not in chip


def test_welcome_and_calendar_cards_span_two_columns_with_three():
    """Ruling 327: from 55rem (three columns) they end on a column edge. The rule stays as it
    was; round 77's later rule overrides it (Ruling 3226, below)."""
    block = media_block(css(), "(min-width: 55rem)")
    assert re.search(r"\.welcome, \.subscribe \{\s*max-width: calc\(\(200% - 1rem\) / 3\);\s*\}", block)


def top_level(text):
    """The stylesheet without its @media and @supports blocks."""
    out, depth, i = [], 0, 0
    while i < len(text):
        if depth == 0 and text.startswith("@", i):
            end = text.index("{", i)
            depth, i = 1, end + 1
            continue
        if depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
        else:
            out.append(text[i])
        i += 1
    return "".join(out)


def test_welcome_and_calendar_cards_end_at_the_grids_edge():
    """Ruling 3226 (replaces 327 for both): one right edge with the spotlight, the month box and
    the grid, on every width; a later rule, after the 55rem block, so the pinned ones stay."""
    text = css()
    edge = ".welcome, .subscribe { max-width: none; }"
    assert text.count(edge) == 1 and edge in top_level(text)
    block = media_block(text, "(min-width: 55rem)")
    assert text.index(edge) > text.index(block) + len(block)
    assert text.index(".welcome, .subscribe { max-width: 34rem; }") < text.index(block)


def test_the_welcome_text_keeps_a_reading_measure():
    """Rulings 3227, 3260e: the card is wide, its text about 65 characters a line, the plain text
    and the headline's words alike; the logo stays at the start (the card's flex row is
    site.css's). 52ch, because ch is the width of «0», wider than the average letter: 65ch gave
    81-94 characters a line, 52ch gives about 60-75 in every font of the editor."""
    text = css()
    measure = ".welcome > p, .welcome-words { max-width: 52ch; }"
    assert text.count(measure) == 1 and measure in top_level(text)
    assert text.index(measure) > text.index(".welcome, .subscribe { max-width: none; }")
