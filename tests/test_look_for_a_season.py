"""Round 51: a look for a season (Rulings 808-819; the builder check, 831-841, binds)."""
import hashlib
import importlib
import json
import re
from datetime import date, timedelta
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.core import mail
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.year import chart_colours
from tests.factories import make_session
from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_club_notice import at_zurich
from tests.test_own_styles import BASE, look_of, make_styles
from theming.history import LOOK
from theming.icons import icons_version
from theming.models import Appearance, PlannedLook, SavedStyle, version_of
from theming.plans import PLANS_KEY, make_plan, plan_for, planned
from theming.theme import FONT_STACKS, current_theme, own_theme, theme_from

pytestmark = pytest.mark.django_db
ADVENT = {**BASE, "accent": "#1f4e8c", "background": "tinted", "font": "classic", "corners": "round",
          "card_style": "bold", "motion": "fade", "header": "colour", "pattern": "confetti",
          "layout": "cards", "text_size": "larger", "dark_mode": "on"}
FIRST, LAST = date(2026, 12, 1), date(2026, 12, 26)


def plan(name="Advent", first=FIRST, last=LAST, **look):
    """A plan written straight to the database, with the look of ``ADVENT`` by default."""
    return PlannedLook.objects.create(name=name, starts_on=first, ends_on=last, **{**ADVENT, **look})


def a_style(name="Advent", **look):
    make_styles(name, **{**ADVENT, **look})
    return SavedStyle.objects.get(name=name)


# --- the model (Rulings 808, 835, 839; plan task 1) -------------------------------------------

def test_the_fields():
    name = PlannedLook._meta.get_field("name")
    assert (name.max_length, name.blank) == (40, False)
    starts, ends = PlannedLook._meta.get_field("starts_on"), PlannedLook._meta.get_field("ends_on")
    assert starts.get_internal_type() == ends.get_internal_type() == "DateField"
    assert (starts.null, ends.null, starts.db_index, ends.db_index) == (False, False, False, True)
    planned_at = PlannedLook._meta.get_field("planned_at")
    assert planned_at.auto_now_add and not planned_at.auto_now


def test_the_look_fields_are_those_of_a_saved_style():
    for field in LOOK:
        mine, theirs = PlannedLook._meta.get_field(field), SavedStyle._meta.get_field(field)
        assert type(mine) is type(theirs), field
        assert (mine.max_length, mine.default, mine.blank) == (theirs.max_length, theirs.default, theirs.blank)
        assert not mine.choices, field


def test_the_order_is_the_first_day_then_the_id():
    assert PlannedLook._meta.ordering == ["starts_on", "id"]
    plan("Later", date(2027, 1, 5), date(2027, 1, 6))
    for pk in (9, 3):
        PlannedLook.objects.create(pk=pk, name=f"Plan {pk}", starts_on=FIRST, ends_on=FIRST)
    assert [row.name for row in PlannedLook.objects.all()] == ["Plan 3", "Plan 9", "Later"]


def test_the_last_day_may_not_be_before_the_first_in_the_database():
    plan(first=FIRST, last=FIRST)  # one day is fine
    with pytest.raises(IntegrityError), transaction.atomic():
        plan(first=FIRST, last=FIRST - timedelta(days=1))
    (constraint,) = PlannedLook._meta.constraints
    assert constraint.name == "plannedlook_ends_after_start"


def test_saving_normalises_the_look_as_a_style_does():
    row = plan(accent="#ABC", second_colour=" #E07A2E ", font="modern", heading_font="modern")
    row.refresh_from_db()
    assert (row.accent, row.second_colour, row.heading_font) == ("#aabbcc", "#e07a2e", "same")


def test_a_plan_is_named_by_its_name():
    assert str(PlannedLook(name="Advent")) == "Advent"


def test_the_migration():
    migration = importlib.import_module("theming.migrations.0021_plannedlook").Migration
    assert migration.dependencies == [("theming", "0020_dark_mode_help")]
    (operation,) = migration.operations
    assert operation.name == "PlannedLook"
    assert [name for name, _field in operation.fields] == ["id", *LOOK, "name", "starts_on", "ends_on",
                                                         "planned_at"]
    assert operation.options["ordering"] == ["starts_on", "id"]
    assert [c.name for c in operation.options["constraints"]] == ["plannedlook_ends_after_start"]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_planning_copies_the_style_and_then_stands_alone():
    style = a_style(second_colour="#d52b1e", heading_font="modern")
    row = make_plan(style, FIRST, LAST)
    assert (row.name, row.starts_on, row.ends_on) == ("Advent", FIRST, LAST)
    assert look_of(row) == look_of(style)
    # Changing the style, renaming it, then removing it changes nothing in the plan.
    SavedStyle.objects.filter(pk=style.pk).update(accent="#000000", font="standard", name="Gone")
    row.refresh_from_db()
    assert (row.name, row.accent, row.font) == ("Advent", "#1f4e8c", "classic")
    SavedStyle.objects.all().delete()
    row.refresh_from_db()
    assert look_of(row) == {**ADVENT, "second_colour": "#d52b1e", "heading_font": "modern"}


def test_planning_copies_the_heading_font_as_stored():
    style = a_style(font="classic", heading_font="classic")  # stored as "same"
    assert make_plan(style, FIRST, LAST).heading_font == "same"


# --- planned(): which days (Rulings 809, 810, 831; plan task 1) ------------------------------

def own():
    return set_appearance(accent="#a23b72", club_name="Sonnenberg", notice_text="Bring a hat")


@pytest.mark.parametrize("moment, worn", [
    ((2026, 11, 30, 12, 0), False),  # the day before
    ((2026, 12, 1, 0, 0, 30), True),  # the first day, just after midnight
    ((2026, 12, 13, 12, 0), True),  # between
    ((2026, 12, 26, 23, 59, 30), True),  # late on the last day
    ((2026, 12, 27, 0, 0, 30), False),  # just after the next midnight
    ((2026, 12, 28, 12, 0), False),  # the day after that
])
def test_the_plan_is_worn_from_its_first_to_its_last_day_in_zurich(monkeypatch, moment, worn):
    own()
    plan()
    at_zurich(monkeypatch, *moment)
    look = planned(Appearance.load())
    assert look.accent == ("#1f4e8c" if worn else "#a23b72")


def test_without_a_plan_the_appearance_itself_comes_back(monkeypatch):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    appearance = own()
    assert planned(appearance) is appearance
    plan(first=date(2027, 1, 1), last=date(2027, 1, 2))  # a plan to come is not today's
    cache.delete(PLANS_KEY)
    assert planned(appearance) is appearance


def test_the_plan_changes_the_look_and_nothing_else(monkeypatch):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    own()
    row = plan(second_colour="#d52b1e")
    appearance = Appearance.load()
    worn = planned(appearance)
    assert worn is not appearance
    assert look_of(worn) == look_of(row)
    assert (worn.club_name, worn.notice_text, worn.pk) == ("Sonnenberg", "Bring a hat", 1)
    assert worn.updated_at == appearance.updated_at
    assert worn.plan_stamp == (row.pk, row.planned_at)


def test_the_cached_appearance_is_never_changed(monkeypatch):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    own()
    plan()
    appearance = Appearance.load()
    planned(appearance)
    assert appearance.accent == "#a23b72" and not hasattr(appearance, "plan_stamp")
    assert Appearance.load().accent == "#a23b72"
    assert look_of(Appearance.objects.get()) == {**BASE, "accent": "#a23b72"}


def test_the_crossing_of_midnight_needs_no_query(monkeypatch, django_assert_num_queries):
    own()
    plan()
    at_zurich(monkeypatch, 2026, 12, 26, 23, 59, 30)
    appearance = Appearance.load()
    assert planned(appearance).accent == "#1f4e8c"  # the list is cached now
    at_zurich(monkeypatch, 2026, 12, 27, 0, 0, 30)
    with django_assert_num_queries(0):
        assert planned(Appearance.load()).accent == "#a23b72"
        assert planned(appearance) is appearance


@pytest.mark.parametrize("with_a_plan", [True, False])
def test_a_cached_list_costs_no_query(monkeypatch, django_assert_num_queries, with_a_plan):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    own()
    if with_a_plan:
        plan()
    planned(Appearance.load())
    with django_assert_num_queries(0):
        worn = planned(Appearance.load())
    assert (worn.accent == "#1f4e8c") is with_a_plan


def test_the_list_holds_the_plans_of_today_and_later_and_is_empty_when_there_are_none(monkeypatch):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    assert plan_for(date(2026, 12, 13)) is None
    assert cache.get(PLANS_KEY) == []  # an empty list is cached too: no query on every call
    cache.delete(PLANS_KEY)
    plan("Over", date(2026, 12, 1), date(2026, 12, 12))
    today = plan("Today", date(2026, 12, 13), date(2026, 12, 13))
    later = plan("Later", date(2027, 1, 1), date(2027, 1, 2))
    assert plan_for(date(2026, 12, 13)) == today
    assert [row.name for row in cache.get(PLANS_KEY)] == ["Today", "Later"]
    assert plan_for(date(2027, 1, 2)) == later and plan_for(date(2027, 1, 3)) is None


def test_overlapping_plans_written_from_code_go_by_first_day_then_id(monkeypatch):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    plan("Long", date(2026, 12, 1), date(2026, 12, 31))
    plan("Short", date(2026, 12, 10), date(2026, 12, 20))
    assert plan_for(date(2026, 12, 13)).name == "Long"


# --- the cache is cleared after a save or a removal (Ruling 831; plan task 1) -----------------

def test_saving_a_plan_clears_the_list_once_committed(monkeypatch, django_capture_on_commit_callbacks):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    assert plan_for(date(2026, 12, 13)) is None
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        row = plan()
        assert cache.get(PLANS_KEY) == []  # not before the commit
    assert len(callbacks) == 1
    assert cache.get(PLANS_KEY) is None
    assert plan_for(date(2026, 12, 13)) == row


def test_removing_a_plan_clears_the_list_once_committed(monkeypatch, django_capture_on_commit_callbacks):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    row = plan()
    assert plan_for(date(2026, 12, 13)) == row
    with django_capture_on_commit_callbacks(execute=True):
        row.delete()
        assert cache.get(PLANS_KEY) is not None
    assert cache.get(PLANS_KEY) is None
    assert plan_for(date(2026, 12, 13)) is None


def test_a_queryset_removal_clears_it_too(monkeypatch, django_capture_on_commit_callbacks):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    plan()
    plan_for(date(2026, 12, 13))
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        PlannedLook.objects.all().delete()
    assert len(callbacks) == 1 and cache.get(PLANS_KEY) is None


# --- who wears it, and the versions (Rulings 810, 832, 833; plan task 2) -----------------------

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
BLUE = {**BASE, "accent": "#1f4e8c", "font": "modern"}  # follows the device, so the light colours show


def accent_of(look) -> str:
    """The light palette's accent the pages print for ``look``."""
    return theme_from(Appearance(**look)).light.accent


def today_plan(**look):
    """A plan from yesterday to tomorrow, so it is worn whatever the clock says."""
    today = timezone.localdate()
    return plan("Blue days", today - timedelta(days=1), today + timedelta(days=1), **{**BLUE, **look})


def ended_plan(**look):
    """A plan that ended yesterday."""
    today = timezone.localdate()
    return plan("Over", today - timedelta(days=3), today - timedelta(days=1), **{**BLUE, **look})


def test_the_home_page_wears_the_plan_and_keeps_the_club_s_name_and_notice(client):
    own()
    today_plan()
    html = client.get(reverse("home"), **EN).content.decode()
    style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    assert f"--accent:{accent_of(BLUE)};" in style
    assert f"--accent:{accent_of({**BASE, 'accent': '#a23b72'})};" not in style
    assert FONT_STACKS["modern"] in style
    assert "Sonnenberg" in html and "Bring a hat" in html
    assert "Blue days" not in html  # nothing on the families' pages names the plan (Ruling 816)


def test_the_day_after_the_home_page_is_the_club_s_own_again(client):
    own()
    ended_plan()
    style = re.search(r"<style>(.*?)</style>", client.get(reverse("home"), **EN).content.decode(), re.S).group(1)
    assert f"--accent:{accent_of({**BASE, 'accent': '#a23b72'})};" in style
    assert f"--accent:{accent_of(BLUE)};" not in style


def test_a_session_page_and_the_poster_wear_it(client, admin_client):
    own()
    today_plan()
    session = make_session()
    page = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    assert f"--accent:{accent_of(BLUE)};" in page
    poster = admin_client.get(reverse("admin:signups_session_poster", args=[session.pk]), **EN).content.decode()
    assert f"--accent:{accent_of(BLUE)};" in poster  # families read it on the door


def test_the_organiser_area_keeps_the_club_s_own_colours(admin_client):
    own()
    today_plan()
    assert current_theme().admin_css != own_theme().admin_css
    for url in (reverse("admin:index"), reverse("admin:signups_session_changelist"), CHANGE_URL):
        html = admin_client.get(url, **EN).content.decode()
        assert own_theme().admin_css in html, url
        assert current_theme().admin_css not in html, url


def test_the_year_page_draws_in_the_club_s_own_colour(admin_client):
    own()
    today_plan()
    html = admin_client.get(reverse("admin:signups_session_year"), **EN).content.decode()
    own_colours, plan_colours = chart_colours(own_theme()), chart_colours(current_theme())
    assert own_colours.light_children != plan_colours.light_children
    assert f"--yin-c:{own_colours.light_children}" in html
    assert plan_colours.light_children not in html


def test_the_manifest_and_the_icons_wear_it(client):
    own()
    today_plan()
    data = json.loads(client.get(reverse("manifest")).content)
    assert data["theme_color"] == accent_of(BLUE)
    token = icons_version(current_theme())
    assert token != icons_version(own_theme())
    assert all(icon["src"].endswith(f"?v={token}") for icon in data["icons"])
    html = client.get(reverse("home"), **EN).content.decode()
    assert f'?v={token}"' in html  # the apple-touch icon
    assert f"/favicon.svg?v={current_theme().version}" in html


def test_the_logo_and_cover_addresses_do_not_change_with_a_plan():
    appearance = set_appearance(logo_type="image/png", cover_width=1200, cover_height=600,
                                cover_small_width=640, cover_small_height=320)
    base = version_of(appearance.updated_at)
    without = theme_from(Appearance.load())
    today_plan()
    worn = current_theme()
    assert worn.version != base
    assert worn.logo_url == without.logo_url == f"/brand/logo?v={base}"
    assert worn.cover == without.cover
    assert worn.cover.large_url == f"/brand/cover/large.jpg?v={base}"
    assert worn.icon_url == f"/brand/logo?v={base}"  # the logo is the icon, as before


def test_the_version_is_the_saved_one_without_a_plan_and_another_with_each_plan(
        django_capture_on_commit_callbacks):
    appearance = own()
    base = version_of(appearance.updated_at)
    assert current_theme().version == own_theme().version == base
    with django_capture_on_commit_callbacks(execute=True):
        first = today_plan()
    expected = int(hashlib.sha256(f"{base}:{first.pk}:{version_of(first.planned_at)}".encode())
                   .hexdigest()[:13], 16)
    assert current_theme().version == expected
    assert own_theme().version == base
    with django_capture_on_commit_callbacks(execute=True):
        first.delete()
        second = today_plan()  # the same days and look: another plan all the same
    assert current_theme().version not in (base, expected)
    assert current_theme().version == int(hashlib.sha256(
        f"{base}:{second.pk}:{version_of(second.planned_at)}".encode()).hexdigest()[:13], 16)


def test_an_email_sent_during_a_plan_wears_its_colour():
    own()
    today_plan()
    session = make_session()
    services.request_signup(session, name="Anna", email="anna@example.ch", adults=1, children=1)
    (message,) = mail.outbox
    html = message.alternatives[0][0]
    assert accent_of(BLUE) in html
    assert accent_of({**BASE, "accent": "#a23b72"}) not in html


@pytest.mark.parametrize("with_a_plan", [True, False])
def test_the_switch_at_midnight_needs_no_query(monkeypatch, django_assert_num_queries, with_a_plan):
    own()
    if with_a_plan:
        plan("Last day", date(2026, 12, 1), date(2026, 12, 26), **BLUE)
    at_zurich(monkeypatch, 2026, 12, 26, 23, 59, 30)
    assert current_theme().light.accent == accent_of(BLUE if with_a_plan else {**BASE, "accent": "#a23b72"})
    at_zurich(monkeypatch, 2026, 12, 27, 0, 0, 30)
    with django_assert_num_queries(0):
        assert current_theme().light.accent == accent_of({**BASE, "accent": "#a23b72"})
