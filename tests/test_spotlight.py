"""Round 37: a session in the spotlight (Rulings 454-480)."""
import importlib
import re
from datetime import UTC, datetime, timedelta
from io import StringIO
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import Permission, User
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.templatetags.static import static
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.formats import date_format

from signups import demo
from signups.models import Category, Session
from signups.spotlight import pick_spotlight
from signups.views import upcoming_sessions
from tests.factories import make_picture, make_session, make_signup
from tests.test_admin import change_url, session_post
from tests.test_appearance_admin import set_appearance
from tests.test_cover_home import set_cover
from theming.admin import home_preview_context
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = "The next session ticked like this appears large at the top of the home page, above the list."
BOX = 'name="spotlight"'


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


def staff(client, *codenames):
    user = User.objects.create_user("organiser", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


# --- the field (Ruling 454) ------------------------------------------------------------

def test_the_field_is_off_by_default_with_its_words():
    field = Session._meta.get_field("spotlight")
    assert field.default is False
    with translation.override("en"):
        assert str(field.verbose_name) == "show in the spotlight"
        assert str(field.help_text) == HELP
    assert make_session().spotlight is False


def test_the_migration_only_adds_the_field():
    migration = importlib.import_module("signups.migrations.0013_session_spotlight").Migration
    assert migration.dependencies == [("signups", "0012_category_colour")]
    assert [(op.__class__.__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "session", "spotlight"),
    ]
    assert migration.operations[0].field.default is False


def test_models_need_no_further_migration():
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


# --- the session form (Ruling 467) -----------------------------------------------------

def test_the_tick_follows_the_categories_and_the_new_category_box(admin_client):
    Category.objects.create(name="Toddlers")
    session = make_session()
    for url in (reverse("admin:signups_session_add"), change_url(session)):
        body = admin_client.get(url, **EN).content.decode()
        assert (body.index('name="categories"') < body.index('name="new_category"')
                < body.index(BOX) < body.index('name="starts_at_0"'))
        assert '<label class="vCheckboxLabel" for="id_spotlight">Show in the spotlight</label>' in body
        assert HELP in body


def test_without_the_new_category_box_the_tick_follows_the_categories(client):
    Category.objects.create(name="Toddlers")
    session = make_session()
    organiser = staff(client, "view_session", "change_session")
    body = organiser.get(change_url(session), **EN).content.decode()
    assert 'name="new_category"' not in body
    assert body.index('name="categories"') < body.index(BOX) < body.index('name="starts_at_0"')


def test_the_form_saves_the_tick_and_takes_it_off_again(admin_client):
    session = make_session()
    assert admin_client.post(change_url(session), session_post(session, spotlight="on"), **EN).status_code == 302
    session.refresh_from_db()
    assert session.spotlight is True
    assert admin_client.post(change_url(session), session_post(session), **EN).status_code == 302
    session.refresh_from_db()
    assert session.spotlight is False


def test_the_session_list_filters_by_the_tick_without_a_new_column(admin_client):
    make_session(title="Summer party", spotlight=True)
    make_session(title="Weekly gym")
    url = reverse("admin:signups_session_changelist")
    body = admin_client.get(url, **EN).content.decode()
    # Its own short title, not the tick's label (Ruling 546).
    assert "By spotlight" in body and "By show in the spotlight" not in body
    assert "?spotlight__exact=1" in body and "?spotlight__exact=0" in body
    assert "column-spotlight" not in body
    ticked = admin_client.get(url, {"spotlight__exact": "1"}, **EN).content.decode()
    assert "Summer party" in ticked and "Weekly gym" not in ticked
    unticked = admin_client.get(url, {"spotlight__exact": "0"}, **EN).content.decode()
    assert "Weekly gym" in unticked and "Summer party" not in unticked


# --- a copy starts without it (Rulings 465, 467) -----------------------------------------

def test_a_copy_starts_with_the_tick_off(admin_client):
    source = make_session(title="Summer party", spotlight=True)
    response = admin_client.get(f"{reverse('admin:signups_session_add')}?copy_from={source.pk}", **EN)
    assert response.status_code == 200
    form = response.context["adminform"].form
    assert form.initial["title"] == "Summer party"  # it is a copy
    assert "spotlight" not in form.initial
    body = response.content.decode()
    box = body[body.index(BOX) - 80: body.index(BOX) + 80]
    assert "checked" not in box


# --- choosing the session (Rulings 455, 457, 468, 469) -----------------------------------

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


def row(title, days, *, spotlight=False, cancelled=False, hours=2):
    """An unsaved session `days` from NOW as a home-page row; nothing is read from the database."""
    starts_at = NOW + timedelta(days=days)
    session = Session(
        title=title, place="Hall", starts_at=starts_at, ends_at=starts_at + timedelta(hours=hours),
        spotlight=spotlight, cancelled_at=NOW - timedelta(days=1) if cancelled else None,
    )
    return (session, None)


def titles(rows):
    return [session.title for session, _places_left in rows]


def test_none_ticked_gives_no_spotlight_and_the_list_unchanged():
    rows = [row("A", 1), row("B", 2)]
    spot, rest = pick_spotlight(rows, NOW)
    assert spot is None and rest == rows
    assert pick_spotlight([], NOW) == (None, [])


def test_the_earliest_ticked_session_wins_and_a_later_one_stays_in_the_list():
    rows = [row("A", 1), row("B", 2, spotlight=True), row("C", 3, spotlight=True)]
    spot, rest = pick_spotlight(rows, NOW)
    assert spot is rows[1]
    assert titles(rest) == ["A", "B", "C"]  # the list is the full programme (Ruling 457)


def test_the_first_session_of_the_list_is_left_out_of_it():
    rows = [row("A", 1, spotlight=True), row("B", 2), row("C", 3, spotlight=True)]
    spot, rest = pick_spotlight(rows, NOW)
    assert spot is rows[0]
    assert titles(rest) == ["B", "C"]


@pytest.mark.parametrize("first", [
    row("Under way", -1 / 24, spotlight=True),  # started an hour ago, two hours long
    row("Starts now", 0, spotlight=True),
    row("Over", -1, spotlight=True),
    row("Cancelled", 1, spotlight=True, cancelled=True),
], ids=["under-way", "starts-now", "over", "cancelled"])
def test_a_started_ended_or_cancelled_session_never_has_it(first):
    rows = [first, row("Next", 2, spotlight=True)]
    spot, rest = pick_spotlight(rows, NOW)
    assert spot is rows[1]
    assert titles(rest) == [first[0].title, "Next"]  # not the first row: the list stays whole
    spot, rest = pick_spotlight([first], NOW)
    assert spot is None and titles(rest) == [first[0].title]


def test_several_ticked_take_turns():
    rows = [row("Summer party", 1, spotlight=True), row("Lantern walk", 30, spotlight=True)]
    assert pick_spotlight(rows, NOW)[0] is rows[0]
    started = NOW + timedelta(days=1, minutes=1)  # the party has begun: the walk takes over
    spot, rest = pick_spotlight(rows, started)
    assert spot is rows[1] and titles(rest) == ["Summer party", "Lantern walk"]


def test_the_home_view_passes_the_spotlight_and_the_rest(client):
    party = make_session(title="Summer party", spotlight=True, starts_at=timezone.now() + timedelta(days=3))
    make_session(title="Gym", starts_at=timezone.now() + timedelta(days=5))
    context = client.get("/", **EN).context
    assert context["spotlight"][0] == party
    assert titles(context["sessions"]) == ["Gym"]
    Session.objects.filter(pk=party.pk).update(spotlight=False)
    context = client.get("/", **EN).context
    assert context["spotlight"] is None
    assert titles(context["sessions"]) == ["Summer party", "Gym"]


def two_categories():
    """Toddlers' gym first, then the crafts party (ticked); two categories, so the row shows."""
    toddlers, crafts = Category.objects.create(name="Toddlers"), Category.objects.create(name="Crafts")
    gym = make_session(title="Toddler gym", starts_at=timezone.now() + timedelta(days=2))
    gym.categories.add(toddlers)
    party = make_session(title="Craft party", spotlight=True, starts_at=timezone.now() + timedelta(days=4))
    party.categories.add(crafts)
    return toddlers, crafts, gym, party


def test_with_a_category_chosen_the_spotlight_must_be_in_it(client):
    toddlers, crafts, gym, party = two_categories()
    context = client.get("/", {"category": crafts.slug}, **EN).context
    assert context["spotlight"][0] == party and context["sessions"] == []
    context = client.get("/", {"category": toddlers.slug}, **EN).context
    assert context["spotlight"] is None and titles(context["sessions"]) == ["Toddler gym"]
    context = client.get("/", **EN).context
    assert context["spotlight"][0] == party and titles(context["sessions"]) == ["Toddler gym", "Craft party"]


def test_with_a_category_chosen_the_next_ticked_session_in_it_takes_over(client):
    toddlers, crafts, gym, party = two_categories()
    later = make_session(title="Toddler party", spotlight=True, starts_at=timezone.now() + timedelta(days=9))
    later.categories.add(toddlers)
    context = client.get("/", {"category": toddlers.slug}, **EN).context
    assert context["spotlight"][0] == later
    assert titles(context["sessions"]) == ["Toddler gym", "Toddler party"]


def test_the_spotlight_costs_no_query(client):
    make_session(title="Gym", starts_at=timezone.now() + timedelta(days=2))
    party = make_session(title="Party", starts_at=timezone.now() + timedelta(days=4))
    client.get("/", **EN)  # warm up
    with CaptureQueriesContext(connection) as without:
        client.get("/", **EN)
    Session.objects.filter(pk=party.pk).update(spotlight=True)
    with CaptureQueriesContext(connection) as with_it:
        client.get("/", **EN)
    assert len(with_it.captured_queries) == len(without.captured_queries)


def test_the_large_picture_has_its_height():
    session = make_session()
    picture = make_picture(session, size=(1600, 1200))
    (listed, _places_left), = upcoming_sessions(timezone.now())
    assert (listed.pic_large_w, listed.pic_large_h) == (picture.width, picture.height)


def test_the_preview_shows_the_spotlight_only_among_its_three_sessions(admin_client):
    sessions = [
        make_session(title=f"Evening {n}", starts_at=timezone.now() + timedelta(days=n + 1)) for n in range(4)
    ]
    Session.objects.filter(pk=sessions[3].pk).update(spotlight=True)
    context = home_preview_context(current_theme(), "light")
    assert context["spotlight"] is None and len(context["sessions"]) == 3
    Session.objects.filter(pk=sessions[1].pk).update(spotlight=True)
    context = home_preview_context(current_theme(), "light")
    assert context["spotlight"][0] == sessions[1]
    assert titles(context["sessions"]) == ["Evening 0", "Evening 1", "Evening 2"]
    Session.objects.filter(pk=sessions[0].pk).update(spotlight=True)
    context = home_preview_context(current_theme(), "light")
    assert context["spotlight"][0] == sessions[0]
    assert titles(context["sessions"]) == ["Evening 1", "Evening 2"]


# --- the card on the home page (Rulings 458-460, 469, 471-473, 475, 476, 479) ------------

ZURICH = ZoneInfo("Europe/Zurich")
SECTION = '<section class="spotlight" aria-labelledby="spotlight-heading">'
HEADING = '<h2 id="spotlight-heading">Not to be missed</h2>'
NO_SESSIONS = "There are no upcoming sessions at the moment."
NO_SESSIONS_HERE = "No sessions in this category right now."


def later(month, day=10, hour=18):
    """A local time in a year to come, so the months are known."""
    return datetime(timezone.now().year + 2, month, day, hour, 0, tzinfo=ZURICH)


def home(client, query="", **extra):
    cache.clear()  # the appearance a test just changed
    response = client.get("/" + query, **EN, **extra)
    assert response.status_code == 200
    return response.content.decode()


def spot(html):
    """The spotlight section's HTML, or None."""
    match = re.search(r'<section class="spotlight[^"]*"[^>]*>.*?</section>', html, re.S)
    return match.group(0) if match else None


def listed(html):
    """The list below the spotlight (empty without one)."""
    start = html.find('<ul class="session-list')
    return html[start:html.rindex("</ul>")] if start >= 0 else ""


def date_line(session):
    start, end = timezone.localtime(session.starts_at), timezone.localtime(session.ends_at)
    with translation.override("en"):
        return f'{date_format(start, "l")}, {date_format(start, "DATE_FORMAT")} ·\u00a0{start:%H:%M}\u2060–\u2060{end:%H:%M}'


def test_the_section_comes_after_the_heading_and_the_categories_and_before_the_months(client):
    toddlers, crafts = Category.objects.create(name="Toddlers"), Category.objects.create(name="Crafts")
    make_session(title="Toddler gym", starts_at=later(1)).categories.add(toddlers)
    party = make_session(title="Craft party", spotlight=True, starts_at=later(3))
    party.categories.add(crafts)
    html = home(client)
    assert html.count(SECTION) == 1 and html.count(HEADING) == 1
    assert (html.index("<h1>") < html.index('<nav class="category-row"') < html.index(SECTION)
            < html.index(HEADING) < html.index('<h2 class="month">'))
    assert re.findall(r"<h(\d)", html) == ["1", "2", "2", "2", "2"]  # spotlight, two months, subscribe


def test_the_card_is_one_link_named_by_the_title_and_described_by_the_date_and_chips(client):
    """The title's link, stretched over the card: named by its text, so the name and the
    visible label agree (Ruling 480c, WCAG 2.5.3)."""
    party = make_session(
        title="Summer party", place="Village green", spotlight=True, max_people=30, starts_at=later(6, 20, 14),
    )
    card = spot(home(client))
    assert '<div class="card spotlight-card">' in card
    link = re.search(r"<a [^>]*>[^<]*</a>", card).group(0)
    assert link == (f'<a class="spotlight-title" id="spotlight-title" href="/s/{party.public_id}/" '
                    'aria-describedby="spotlight-when spotlight-chips">Summer party</a>')
    assert card.count("<a ") == 1 and "<button" not in card and "<input" not in card
    assert "aria-label" not in card.split('<div class="card spotlight-card">', 1)[1]
    assert f'<span class="spotlight-when" id="spotlight-when">{date_line(party)}</span>' in card
    assert '<span class="chips" id="spotlight-chips">' in card
    assert "30 places left" in card
    assert '<span class="button" aria-hidden="true">Sign up</span>' in card
    # In order: the panel, the date, the title, the place, the chips, the button.
    inside = card.split('<div class="card spotlight-card">', 1)[1]
    order = ['class="spotlight-panel', 'id="spotlight-when"', 'id="spotlight-title"', "Village green",
             'id="spotlight-chips"', 'class="button"']
    assert [inside.index(part) for part in order] == sorted(inside.index(part) for part in order)
    assert "pin.svg" not in card and card.count('<svg class="icon"') >= 1


def test_without_chips_the_card_is_described_by_its_date_alone(client):
    make_session(title="Summer party", spotlight=True, starts_at=later(6))  # no limit, not soon
    html = home(client)
    assert 'aria-describedby="spotlight-when">' in spot(html)
    assert "spotlight-chips" not in html


def test_a_full_session_offers_the_waiting_list(client):
    party = make_session(title="Summer party", spotlight=True, max_people=2, starts_at=later(6))
    make_signup(party, adults=1, children=1)
    card = spot(home(client))
    assert '<span class="button" aria-hidden="true">Join the waiting list</span>' in card
    assert "Full, waiting list open" in card and "chip-wait" in card
    assert "Sign up" not in card


def test_the_day_word_and_the_example_chip_show_in_the_spotlight(client):
    tomorrow = timezone.localtime() + timedelta(days=1)
    make_session(title="Summer party", spotlight=True, starts_at=tomorrow.replace(hour=15, minute=0))
    Session.objects.update(is_example=True)
    card = spot(home(client))
    assert '<span class="chip chip-soon">' in card and "Tomorrow" in card
    assert "Example</span>" in card


def test_the_description_is_cut_at_160_characters_on_one_line(client):
    words = "Bring a lantern.\r\nWe walk through the village. " + "And then on and on. " * 20
    make_session(title="Lantern walk", spotlight=True, description=words, starts_at=later(11))
    card = spot(home(client))
    shown = re.search(r'<span class="spotlight-description">(.*?)</span>', card, re.S).group(1)
    assert len(shown) == 160 and shown.endswith("…") and "\n" not in shown and "\r" not in shown
    assert shown.startswith("Bring a lantern. We walk through the village. And then")


def test_no_description_no_line(client):
    make_session(title="Lantern walk", spotlight=True, starts_at=later(11))
    assert "spotlight-description" not in spot(home(client))


def test_the_place_has_the_pin_and_the_title_is_text(client):
    make_session(title="Bake <sale>", place="Hall & yard", spotlight=True, starts_at=later(11))
    card = spot(home(client))
    assert "Bake &lt;sale&gt;" in card
    assert re.search(r'<span class="meta spotlight-place"><svg class="icon"[^>]*>.*?</svg><span>Hall &amp; yard</span></span>', card)


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_one_picture_name_per_page_when_the_spotlight_repeats_a_session(client, layout):
    set_appearance(layout=layout)
    make_session(title="Gym", starts_at=later(2))
    party = make_session(title="Summer party", spotlight=True, starts_at=later(3))
    make_picture(party)
    html = home(client)
    card = spot(html)
    assert "view-transition-name" not in card and "date-tile" not in card
    assert html.count(f"view-transition-name:pic-{party.public_id}") == 1
    assert html.count(f"view-transition-name:date-{party.public_id}") == 1
    assert f"pic-{party.public_id}" in listed(html)


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_spotlight_picture_takes_the_name_when_the_list_leaves_the_session_out(client, layout):
    set_appearance(layout=layout)
    party = make_session(title="Summer party", spotlight=True, starts_at=later(2))
    make_picture(party)
    make_session(title="Gym", starts_at=later(3))
    html = home(client)
    card = spot(html)
    assert "Summer party" not in listed(html)
    assert (f"view-transition-name:pic-{party.public_id};view-transition-class:session-picture" in card)
    assert html.count(f"view-transition-name:pic-{party.public_id}") == 1
    assert f"date-{party.public_id}" not in html  # a line of text has no flight (Ruling 476)


def test_a_panel_has_no_name(client):
    make_session(title="Summer party", spotlight=True, starts_at=later(2))
    make_session(title="Gym", starts_at=later(3))
    card = spot(home(client))
    assert '<span class="spotlight-panel" aria-hidden="true"></span>' in card
    assert "view-transition" not in card and "<img" not in card


def test_the_panel_takes_the_header_pattern(client):
    set_appearance(pattern="waves")
    make_session(title="Summer party", spotlight=True, starts_at=later(2))
    assert '<span class="spotlight-panel spotlight-pattern-waves" aria-hidden="true"></span>' in spot(home(client))


def test_the_picture_is_the_large_one_with_its_size_and_not_lazy(client):
    party = make_session(title="Summer party", spotlight=True, starts_at=later(2))
    picture = make_picture(party, size=(2400, 1350))
    party = upcoming_sessions(timezone.now())[0][0]
    img = re.search(r"<img [^>]*>", spot(home(client))).group(0)
    assert f'src="{party.pic_large_url}"' in img
    assert f'srcset="{party.pic_url} {picture.small_width}w, {party.pic_large_url} {picture.width}w"' in img
    assert f'width="{picture.width}" height="{picture.height}"' in img
    assert 'alt=""' in img and 'loading="lazy"' not in img
    assert 'fetchpriority="high"' in img
    assert "object-position:center" in img


@pytest.mark.parametrize("layout,sizes", [
    ("list", "(min-width: 36rem) 34rem, calc(100vw - 2rem)"),
    ("cards", "(min-width: 55rem) min(32rem, calc(50vw - 1rem)), calc(100vw - 2rem)"),
])
def test_the_picture_sizes_follow_the_layout(client, layout, sizes):
    set_appearance(layout=layout)
    make_picture(make_session(title="Summer party", spotlight=True, starts_at=later(2)))
    assert f'sizes="{sizes}"' in spot(home(client))


def test_with_a_cover_only_the_cover_has_the_high_priority(client):
    set_cover()
    make_picture(make_session(title="Summer party", spotlight=True, starts_at=later(2)))
    html = home(client)
    assert 'fetchpriority' not in spot(html)
    assert html.count('fetchpriority="high"') == 1


def test_the_wide_class_only_with_picture_cards(client):
    make_session(title="Summer party", spotlight=True, starts_at=later(2))
    assert SECTION in home(client)
    set_appearance(layout="cards")
    assert '<section class="spotlight spotlight-wide" aria-labelledby="spotlight-heading">' in home(client)


def test_a_month_emptied_by_the_spotlight_has_no_heading(client, settings):
    make_session(title="January party", spotlight=True, starts_at=later(1))
    make_session(title="March gym", starts_at=later(3))
    make_session(title="April gym", starts_at=later(4))
    html = home(client)
    year = timezone.now().year + 2
    assert re.findall(r'<h2 class="month">([^<]*)</h2>', html) == [f"March {year}", f"April {year}"]
    assert "January party" in spot(html) and "January party" not in listed(html)


def test_the_only_session_in_the_spotlight_is_not_announced_as_missing(client):
    make_session(title="Summer party", spotlight=True, starts_at=later(2))
    html = home(client)
    assert spot(html) and NO_SESSIONS not in html and 'class="session-list' not in html
    Session.objects.update(spotlight=False)
    html = home(client)
    assert spot(html) is None and NO_SESSIONS not in html
    Session.objects.all().delete()
    assert NO_SESSIONS in home(client)


def test_a_category_with_only_the_spotlight_session_is_not_announced_as_empty(client):
    toddlers, crafts, gym, party = two_categories()
    html = home(client, f"?category={crafts.slug}")
    assert "Craft party" in spot(html) and NO_SESSIONS_HERE not in html and NO_SESSIONS not in html
    html = home(client, f"?category={toddlers.slug}")
    assert spot(html) is None


def test_no_spotlight_no_section_and_no_style_sheet(client):
    make_session(title="Gym", starts_at=later(2))
    html = home(client)
    assert spot(html) is None and "Not to be missed" not in html
    assert "spotlight.css" not in html


def test_the_editors_home_preview_shows_the_spotlight(admin_client):
    make_session(title="Gym", starts_at=timezone.now() + timedelta(days=1))
    make_session(title="Summer party", spotlight=True, starts_at=timezone.now() + timedelta(days=2))
    response = admin_client.get("/admin/theming/appearance/preview/", **EN)
    html = response.content.decode()
    assert SECTION in html and "Summer party" in spot(html) and "Summer party" in listed(html)


# --- the style sheet (Rulings 463, 474, 477, 478, 480) ----------------------------------

ROOT = Path(__file__).resolve().parent.parent
SPOTLIGHT_CSS = ROOT / "signups/static/signups/spotlight.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
PATTERNS = ROOT / "theming/static/theming/patterns"


def css():
    return SPOTLIGHT_CSS.read_text(encoding="utf-8")


def rule(selector, text=None):
    """The declarations of the rule with exactly this selector."""
    match = re.search(r"(?:^|\n|\{|\})\s*" + re.escape(selector) + r" \{([^{}]*)\}", text or css())
    assert match, selector
    return match.group(1)


def block(at_rule):
    """The rules inside the first `@media ...`/`@supports ...` block of this name."""
    text = css()
    start = text.index(at_rule + " {") + len(at_rule) + 2
    depth, end = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(text[end], 0)
        end += 1
    return text[start:end - 1]


def link_tag(name):
    return f'<link rel="stylesheet" href="{static(f"signups/{name}")}">'


def test_the_style_sheet_is_linked_only_with_a_spotlight(client):
    gym = make_session(title="Gym", starts_at=later(2))
    assert "spotlight.css" not in home(client)
    Session.objects.update(spotlight=True)
    html = home(client)
    head = html.split("</head>", 1)[0]
    assert head.count(link_tag("spotlight.css")) == 1 and "cards.css" not in head
    assert head.index(link_tag("site.css")) < head.index(link_tag("spotlight.css"))
    set_appearance(layout="cards")  # each on its own: the cards' sheet stays the layout's
    head = home(client).split("</head>", 1)[0]
    assert head.count(link_tag("spotlight.css")) == 1 and head.count(link_tag("cards.css")) == 1
    detail = client.get(reverse("session_detail", args=[gym.public_id]), **EN).content.decode()
    assert "spotlight" not in detail
    assert finders.find("signups/spotlight.css") == str(SPOTLIGHT_CSS)


def test_the_preview_links_it_with_its_spotlight(admin_client):
    make_session(title="Summer party", spotlight=True, starts_at=timezone.now() + timedelta(days=2))
    html = admin_client.get("/admin/theming/appearance/preview/", **EN).content.decode()
    assert link_tag("spotlight.css") in html
    Session.objects.update(spotlight=False)
    html = admin_client.get("/admin/theming/appearance/preview/", **EN).content.decode()
    assert "spotlight" not in html


def test_site_css_has_no_spotlight_rule_and_the_spotlight_sheet_is_small():
    # site.css's own size is pinned with the other caps (round 38 raised it); the spotlight
    # adds nothing to it. The sheet's cap grew for Ruling 548.
    assert "spotlight" not in SITE_CSS.read_text(encoding="utf-8")
    assert len(SPOTLIGHT_CSS.read_bytes()) <= 3200
    assert "http://" not in css() and "https://" not in css()


def test_colours_come_from_the_theme():
    """Custom properties and system colours only, so dark mode, the club and second
    colours and forced colours follow by themselves."""
    text = re.sub(r"/\*.*?\*/", "", css(), flags=re.S)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(", text)
    assert "var(--second-edge, var(--accent-edge))" in rule(".spotlight-when")


def test_the_date_line_is_large_bold_text():
    """The second colour's edge keeps 3:1 on cards: enough for large text (bold from 14pt)."""
    when = rule(".spotlight-when")
    size = float(re.search(r"font-size: ([\d.]+)rem;", when).group(1))
    assert "font-weight: 700;" in when and size * 16 >= 14 * 4 / 3


def test_the_card_copies_the_session_card_and_wraps_long_words():
    card = rule(".spotlight-card")
    assert "overflow: hidden;" in card and "padding: 0;" in card and "position: relative;" in card
    assert "border-color: var(--link);" in rule(".spotlight-card:hover, .spotlight-card:focus-within")
    title = rule(".spotlight-title")
    assert "color: var(--text);" in title and "text-decoration: none;" in title
    # The title's link covers the whole card, picture and button included.
    cover = rule(".spotlight-title::after")
    assert 'content: "";' in cover and "position: absolute;" in cover and "inset: 0;" in cover
    wrapping = rule(".spotlight-title, .spotlight-place")
    assert "min-width: 0;" in wrapping and "overflow-wrap: anywhere;" in wrapping
    title = rule(".spotlight-title")
    assert "font-size: 1.5rem;" in title and "font-family: var(--heading-font, var(--font));" in title


def test_the_button_is_a_button_not_a_bar():
    button = rule(".spotlight .button")
    assert "width: auto;" in button and "align-self: start;" in button
    assert "min-height" not in button  # site.css's 3.25rem: over 44px
    assert re.search(r"\.button \{[^}]*min-height: 3\.25rem;", SITE_CSS.read_text(encoding="utf-8"))


def test_the_picture_is_16_by_9_with_the_focus_and_stacks_in_the_list_layout():
    picture = rule(".spotlight-picture, .spotlight-panel")
    assert "aspect-ratio: 16 / 9;" in picture and "object-fit: cover;" in picture and "width: 100%;" in picture
    # Half and half only for picture cards, from 55rem, whether or not the list is there.
    assert "--col: 64rem;" in rule("body:has(.spotlight-wide)")
    wide = block("@media (min-width: 55rem)")
    assert "grid-template-columns: 1fr 1fr;" in rule(".spotlight-wide .spotlight-card", wide)
    assert "40rem" not in css()
    assert re.findall(r"\.spotlight-wide", css().replace("body:has(.spotlight-wide)", "")) == \
        re.findall(r"\.spotlight-wide", wide)


def test_the_picture_is_dimmed_in_dark_mode_like_the_thumbnails():
    assert "filter: brightness(.85);" in rule(':root:not([data-mode="light"]) .spotlight-picture',
                                               block("@media (prefers-color-scheme: dark)"))
    assert "filter: brightness(.85);" in rule(':root[data-mode="dark"] .spotlight-picture')


@pytest.mark.parametrize("kind", ["dots", "waves", "confetti"])
def test_the_panel_tiles_match_the_header_pattern_files(kind):
    root = ElementTree.parse(PATTERNS / f"{kind}.svg").getroot()
    declarations = rule(f".spotlight-pattern-{kind}")
    assert f"--size: {root.get('width')}px {root.get('height')}px;" in declarations
    url = re.search(r'--tile: url\("([^"]+)"\);', declarations).group(1)
    assert urljoin(static("signups/spotlight.css"), url) == static(f"theming/patterns/{kind}.svg")


def test_the_panel_is_the_club_tone_and_its_pattern_needs_masks():
    panel = rule(".spotlight-panel")
    assert "background: color-mix(in srgb, var(--accent-edge) 12%, var(--card));" in panel
    supports = "@supports ((mask-image: url(x)) or (-webkit-mask-image: url(x)))"
    masks = block(supports)
    drawn = rule('[class*="spotlight-pattern-"]::before', masks)
    assert "-webkit-mask: var(--tile) 0 0 / var(--size) repeat;" in drawn and "content: \"\";" in drawn
    assert "mask" not in css().replace(masks, "").replace(supports, "")


def test_forced_colours_keep_the_button_and_panel_and_drop_the_pattern():
    forced = block("@media (forced-colors: active)")
    assert "content: none;" in rule('[class*="spotlight-pattern-"]::before', forced)
    assert re.search(r"border: \d+px solid ButtonText;", rule(".spotlight .button", forced))
    assert "CanvasText" in rule(".spotlight-panel", forced)


def test_on_paper_the_text_stays_without_the_picture():
    printed = block("@media print")
    assert "display: none;" in rule(".spotlight-picture, .spotlight-panel", printed)
    assert "spotlight-text" not in printed and "spotlight-title" not in printed


# --- the examples (Ruling 466) -----------------------------------------------------------

def test_the_example_lantern_crafting_is_the_one_ticked():
    demo.create_examples()
    assert list(Session.objects.filter(spotlight=True).values_list("title", flat=True)) == ["Lantern crafting"]


def test_the_example_home_page_shows_the_lantern_in_the_spotlight_and_in_the_list(client):
    demo.create_examples()
    lantern = Session.objects.get(title="Lantern crafting")
    html = home(client)
    card = spot(html)
    assert "Lantern crafting" in card and "Lantern crafting" in listed(html)  # the third coming: both places
    assert card.count("Example</span>") == 1  # an example stays marked wherever it shows
    assert html.count(f"view-transition-name:pic-{lantern.public_id}") == 1  # the list's
    assert link_tag("spotlight.css") in html


def test_removing_the_examples_removes_the_spotlight(client):
    demo.create_examples()
    demo.remove_examples()
    make_session(title="Real", starts_at=later(2))
    html = home(client)
    assert spot(html) is None and "spotlight.css" not in html


def test_a_tall_picture_never_stretches_the_wide_card():
    """In the picture-cards layout the picture fills its half and is cropped; its own height
    never sets the card's (Ruling 548)."""
    wide = css().split("@media (min-width: 55rem) {", 1)[1].split("\n}", 1)[0]
    assert ".spotlight-wide .spotlight-picture { height: 0; min-height: 100%; }" in wide


def test_the_picture_is_dimmed_on_every_dark_page():
    """Like the thumbnails: on a dark device and on a page or preview forced dark."""
    assert ':root[data-mode="dark"] .spotlight-picture { filter: brightness(.85); }' in css()
