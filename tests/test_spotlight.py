"""Round 37: a session in the spotlight (Rulings 454-480)."""
import importlib
from datetime import UTC, datetime, timedelta
from io import StringIO

import pytest
from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation

from signups.models import Category, Session
from signups.spotlight import pick_spotlight
from signups.views import upcoming_sessions
from tests.factories import make_picture, make_session
from tests.test_admin import change_url, session_post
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
    assert "By show in the spotlight" in body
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
