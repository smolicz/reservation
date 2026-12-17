"""Round 51: a look for a season (Rulings 808-819; the builder check, 831-841, binds)."""
import hashlib
import importlib
import json
import re
from datetime import date, timedelta
from html import unescape
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.core import mail
from django.contrib.admin.widgets import AdminDateWidget
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation

from signups import services
from signups.year import chart_colours
from tests.factories import make_session
from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, staff_client
from tests.test_club_notice import at_zurich
from tests.test_own_styles import BASE, look_of, make_styles, pks
from theming.forms import AppearanceForm
from theming.history import LOOK
from theming.icons import icons_version
from theming.models import Appearance, EarlierLook, PlannedLook, SavedStyle, version_of
from theming.plans import PLANS_KEY, days_of, make_plan, next_free_day, plan_for, planned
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
    # Round 61 adds the edge to the look in its own migration (0025), round 84 the buttons (0032).
    round_51 = [name for name in LOOK if name not in ("edge", "buttons", "heading_style")]
    assert [name for name, _field in operation.fields] == ["id", *round_51, "name", "starts_on", "ends_on",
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


# --- the editor's planning fields (Rulings 813, 834, 836, 838; plan task 3) -------------------

TODAY = date(2026, 12, 13)
INCOMPLETE = "Choose a style, a first and a last day."
BEFORE = "The last day is before the first."
PAST = "The last day is in the past."
REMOVED = "This style is being removed."
FULL = "Up to six plans. Remove one first."
PLAN_HELP = "The site shows this style on these days and then goes back to the look above by itself."


@pytest.fixture
def on_the_13th(monkeypatch):
    """Midday on 13 December 2026 in Zurich."""
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)


def day(number, month=12) -> date:
    return date(2026 if month == 12 else 2027, month, number)


def plan_data(style=None, first=None, last=None, **changes):
    """The form's data with a plan of ``style`` (a SavedStyle) from ``first`` to ``last``."""
    data = {"plan_style": str(style.pk) if style else "", "plan_from": first.isoformat() if first else "",
            "plan_until": last.isoformat() if last else ""}
    return form_data(**{**data, **changes})


def plan_form(*args, **changes):
    with translation.override("en"):
        form = AppearanceForm(data=plan_data(*args, **changes), instance=Appearance.load())
        form.is_valid()
    return form


def plan_errors(field, *args, **changes):
    form = plan_form(*args, **changes)
    with translation.override("en"):
        return [str(error) for error in form.errors.get(field, [])]


def save_as_the_admin_does(*args, **changes):
    form = plan_form(*args, **changes)
    assert form.is_valid(), form.errors
    appearance = form.save()
    form.save_styles(appearance)
    return form, form.save_plans()


def plan_pks(*names):
    return [str(PlannedLook.objects.get(name=name).pk) for name in names]


def six_plans():
    """Six kept plans, a few days apart: 14, 16, 18, 20, 22 and 24 December."""
    for number in range(6):
        plan(f"Plan {number + 1}", day(14 + 2 * number), day(14 + 2 * number))


def test_the_four_fields_are_declared_with_their_labels_and_help():
    form = AppearanceForm()
    style, first, last, remove = (form.fields[name] for name in ("plan_style", "plan_from", "plan_until",
                                                                 "remove_plans"))
    with translation.override("en"):
        assert (str(style.label), str(style.help_text)) == ("Plan for a while", PLAN_HELP)
        # The words the errors use, rows of their own (Ruling 3025; «from»/«until» before).
        assert (str(first.label), str(last.label), str(remove.label)) == ("First day", "Last day", "Remove plans")
    assert not any(field.required for field in (style, first, last, remove))
    assert type(first.widget) is type(last.widget) is AdminDateWidget  # as notice_until's
    assert type(remove.widget).__name__ == "NamedBoxes"
    assert not {"plan_style", "plan_from", "plan_until", "remove_plans"} & set(AppearanceForm.Meta.fields)


def test_the_choice_is_of_the_club_s_styles_by_name():
    # Ruling 3026: the empty choice says what to do, not «---------».
    assert list(AppearanceForm().fields["plan_style"].choices) == [("", "Choose a style")]
    make_styles("Summer", "<b>Winter</b>")
    choices = list(AppearanceForm().fields["plan_style"].choices)
    assert choices == [("", "Choose a style"), *zip(pks("Summer", "<b>Winter</b>"), ["Summer", "<b>Winter</b>"])]


def test_the_form_reads_the_styles_once_and_only_when_needed(django_assert_num_queries):
    make_styles("Summer")
    with django_assert_num_queries(0):
        form = AppearanceForm()
    with django_assert_num_queries(1):
        for _twice in range(2):
            assert [label for _value, label in form.fields["plan_style"].choices] == ["Choose a style", "Summer"]
        assert [style.name for style in form.styles] == ["Summer"]


def test_a_plan_copies_the_style_for_its_days(on_the_13th):
    style = a_style("Advent")
    form, saved = save_as_the_admin_does(style, day(20), day(26))
    assert saved == ("Advent", [])
    row = PlannedLook.objects.get()
    assert (row.name, row.starts_on, row.ends_on) == ("Advent", day(20), day(26))
    assert look_of(row) == look_of(style)
    assert form.plan_refused == ""
    assert look_of(Appearance.objects.get()) == BASE  # the club's own look is not touched


def test_the_days_may_be_typed_as_a_german_organiser_types_them(on_the_13th):
    style = a_style()
    data = plan_data(style, plan_from="20.12.2026", plan_until="26.12.2026")
    with translation.override("de"):
        form = AppearanceForm(data=data, instance=Appearance.load())
        assert form.is_valid(), form.errors
    assert (form.cleaned_data["plan_from"], form.cleaned_data["plan_until"]) == (day(20), day(26))


@pytest.mark.parametrize("given, first_missing", [
    ({"style"}, "plan_from"), ({"first"}, "plan_style"), ({"last"}, "plan_style"),
    ({"style", "first"}, "plan_until"), ({"style", "last"}, "plan_from"), ({"first", "last"}, "plan_style"),
])
def test_all_three_or_none_on_the_first_missing_field(on_the_13th, given, first_missing):
    style = a_style()
    args = (style if "style" in given else None, day(20) if "first" in given else None,
            day(26) if "last" in given else None)
    form = plan_form(*args)
    assert not form.is_valid()
    with translation.override("en"):
        assert {name: [str(e) for e in errors] for name, errors in form.errors.items()} == {first_missing: [INCOMPLETE]}
    assert PlannedLook.objects.count() == 0


def test_none_of_the_three_is_no_plan(on_the_13th):
    a_style()
    assert save_as_the_admin_does()[1] == ("", [])
    assert PlannedLook.objects.count() == 0


def test_an_unreadable_day_says_so_on_its_own_field_only(on_the_13th):
    style = a_style()
    form = plan_form(style, None, day(26), plan_from="31.02.2026")
    assert list(form.errors) == ["plan_from"]
    assert INCOMPLETE not in str(form.errors)


def test_a_style_that_is_gone_is_not_a_choice(on_the_13th):
    style = a_style()
    data_style = SavedStyle(pk=style.pk + 100, name="Ghost")
    assert list(plan_form(data_style, day(20), day(26)).errors) == ["plan_style"]


def test_the_last_day_before_the_first_is_refused_on_the_last_day(on_the_13th):
    style = a_style()
    assert plan_errors("plan_until", style, day(26), day(20)) == [BEFORE]
    assert list(plan_form(style, day(26), day(20)).errors) == ["plan_until"]


def test_a_last_day_in_the_past_is_refused_on_the_last_day(on_the_13th):
    style = a_style()
    assert plan_errors("plan_until", style, day(1), day(12)) == [PAST]


def test_a_plan_may_start_in_the_past_if_it_has_not_ended(on_the_13th):
    style = a_style()
    assert save_as_the_admin_does(style, day(12), day(14))[1] == ("Advent", [])  # yesterday to tomorrow
    assert plan_for(TODAY).name == "Advent"


def test_one_day_today_is_a_plan(on_the_13th):
    style = a_style()
    assert save_as_the_admin_does(style, TODAY, TODAY)[1] == ("Advent", [])
    assert plan_for(TODAY).name == "Advent"


def test_an_overlap_is_refused_on_the_first_day_naming_the_other_plan(on_the_13th):
    style = a_style()
    plan('Christmas "market"', day(24), day(26))
    for first, last in ((day(20), day(24)), (day(26), day(31)), (day(25), day(25)), (day(20), day(31))):
        assert plan_errors("plan_from", style, first, last) == ['This overlaps “Christmas "market"”.']
    assert PlannedLook.objects.count() == 1


def test_days_next_to_another_plan_are_no_overlap(on_the_13th):
    style = a_style()
    plan("Christmas", day(24), day(26))
    assert save_as_the_admin_does(style, day(20), day(23))[1] == ("Advent", [])
    assert save_as_the_admin_does(style, day(27), day(31))[1] == ("Advent", [])


def test_a_plan_ticked_for_removal_does_not_overlap(on_the_13th):
    style = a_style()
    plan("Christmas", day(24), day(26))
    _form, saved = save_as_the_admin_does(style, day(20), day(31), remove_plans=plan_pks("Christmas"))
    assert saved == ("Advent", ["Christmas"])
    assert [row.name for row in PlannedLook.objects.all()] == ["Advent"]


def test_a_plan_that_has_ended_neither_overlaps_nor_counts(on_the_13th):
    style = a_style()
    plan("Over", day(1), day(12))
    _form, saved = save_as_the_admin_does(style, day(12), day(14))
    assert saved == ("Advent", [])
    assert [row.name for row in PlannedLook.objects.all()] == ["Advent"]  # the ended one is pruned


def test_a_seventh_plan_is_refused_on_the_style(on_the_13th):
    style = a_style()
    six_plans()
    assert plan_errors("plan_style", style, day(1, 1), day(2, 1)) == [FULL]
    assert PlannedLook.objects.count() == 6


def test_ticking_a_style_for_removal_frees_no_place_for_a_plan(on_the_13th):
    style, other = a_style(), a_style("Other")
    six_plans()
    assert plan_errors("plan_style", style, day(1, 1), day(2, 1), remove_styles=pks("Other")) == [FULL]
    assert SavedStyle.objects.filter(pk=other.pk).exists()


def test_ticking_a_plan_for_removal_makes_room(on_the_13th):
    style = a_style()
    six_plans()
    _form, saved = save_as_the_admin_does(style, day(1, 1), day(2, 1), remove_plans=plan_pks("Plan 3"))
    assert saved == ("Advent", ["Plan 3"])
    assert [row.name for row in PlannedLook.objects.all()] == ["Plan 1", "Plan 2", "Plan 4", "Plan 5",
                                                               "Plan 6", "Advent"]


def test_ended_plans_do_not_count_towards_six(on_the_13th):
    style = a_style()
    six_plans()
    PlannedLook.objects.filter(name="Plan 1").update(starts_on=day(1), ends_on=day(12))
    assert save_as_the_admin_does(style, day(1, 1), day(2, 1))[1] == ("Advent", [])
    assert PlannedLook.objects.count() == 6


def test_a_place_taken_meanwhile_is_not_kept(on_the_13th):
    style = a_style()
    for number in range(5):
        plan(f"Plan {number + 1}", day(14 + 2 * number), day(14 + 2 * number))
    first = plan_form(style, day(1, 1), day(2, 1))
    second = plan_form(style, day(5, 1), day(6, 1))
    assert first.is_valid() and second.is_valid()  # both counted five, before either saved
    for form in (first, second):
        form.save_styles(form.save())
    assert first.save_plans() == ("Advent", [])
    assert second.save_plans() == ("", [])
    assert (first.plan_refused, second.plan_refused) == ("", "Advent")
    assert PlannedLook.objects.count() == 6


def test_days_taken_meanwhile_are_not_kept(on_the_13th):
    style = a_style()
    first, second = plan_form(style, day(20), day(26)), plan_form(style, day(26), day(31))
    assert first.is_valid() and second.is_valid()
    assert first.save_plans() == ("Advent", [])
    assert second.save_plans() == ("", [])
    assert second.plan_refused == "Advent"
    assert PlannedLook.objects.count() == 1


def test_the_style_ticked_for_removal_in_the_same_post_is_refused(on_the_13th):
    style = a_style()
    assert plan_errors("plan_style", style, day(20), day(26), remove_styles=pks("Advent")) == [REMOVED]
    assert SavedStyle.objects.count() == 1 and PlannedLook.objects.count() == 0


def test_the_style_replaced_in_the_same_post_is_planned_with_its_new_look(on_the_13th):
    style = a_style()
    _form, saved = save_as_the_admin_does(style, day(20), day(26), accent="#a23b72", font="modern",
                                          save_style_as="advent")
    assert saved == ("advent", [])
    row = PlannedLook.objects.get()
    assert (row.accent, row.font, row.layout) == ("#a23b72", "modern", "list")
    assert look_of(row) == look_of(SavedStyle.objects.get()) == look_of(Appearance.objects.get())


def test_removing_plans(on_the_13th):
    plan("Advent", day(1), day(26))
    plan("New year", day(31), day(2, 1))
    plan("Carnival", day(10, 2), day(12, 2))
    form, saved = save_as_the_admin_does(remove_plans=plan_pks("Advent", "Carnival"))
    assert saved == ("", ["Advent", "Carnival"])
    assert [row.name for row in PlannedLook.objects.all()] == ["New year"]


def test_ended_plans_are_pruned_on_any_save_and_never_offered(on_the_13th):
    plan("Over", day(1), day(12))
    plan("Today", TODAY, TODAY)
    with translation.override("en"):
        labels = [label for _value, label in plan_form().fields["remove_plans"].choices]
    assert labels == ["Today, Dec. 13, 2026 (running now)"]
    assert save_as_the_admin_does()[1] == ("", [])  # the ended one goes without a word
    assert [row.name for row in PlannedLook.objects.all()] == ["Today"]


def test_a_refused_form_saves_and_removes_no_plan(on_the_13th):
    style = a_style()
    plan("Christmas", day(24), day(26))
    plan("Over", day(1), day(12))
    form = plan_form(style, day(20), day(22), remove_plans=plan_pks("Christmas"), accent="nonsense")
    assert not form.is_valid() and "accent" in form.errors
    assert PlannedLook.objects.count() == 2


# --- how a plan's days read (Ruling 836; plan task 3) ----------------------------------------

def test_one_day_reads_as_the_date_and_more_as_first_and_last(on_the_13th):
    with translation.override("de"):
        assert days_of(PlannedLook(starts_on=day(24), ends_on=day(24))) == "24. Dezember 2026"
        assert days_of(PlannedLook(starts_on=day(1), ends_on=day(26))) == "1. Dezember 2026 – 26. Dezember 2026"
        assert days_of(PlannedLook(starts_on=day(31), ends_on=day(2, 1))) == "31. Dezember 2026 – 2. Januar 2027"
    with translation.override("en"):
        assert days_of(PlannedLook(starts_on=day(1), ends_on=day(26))) == "Dec. 1, 2026 – Dec. 26, 2026"


def test_the_tick_boxes_name_each_plan_by_its_name_and_days_and_today_s_as_running(on_the_13th):
    plan("Advent", day(1), day(26))
    plan("<b>New year</b>", day(31), day(31))
    with translation.override("en"):
        labels = [label for _value, label in AppearanceForm().fields["remove_plans"].choices]
    assert labels == ["Advent, Dec. 1, 2026 – Dec. 26, 2026 (running now)", "<b>New year</b>, Dec. 31, 2026"]


# --- the editor (Rulings 813, 834; plan task 3) ------------------------------------------------

def editor_page(client):
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response


def your_styles(response):
    with translation.override("en"):
        return [list(options["fields"]) for name, options in response.context["adminform"].fieldsets
                if str(name) == "Your styles"]


def test_the_planning_fields_come_with_a_style_and_the_boxes_with_a_plan(admin_client, on_the_13th):
    set_appearance()
    # Round 52 puts the look's code and the paste field first (Ruling 875).
    assert your_styles(editor_page(admin_client)) == [["look_code", "apply_code", "save_style_as"]]
    make_styles("Summer")
    assert your_styles(editor_page(admin_client)) == [
        ["look_code", "apply_code", "save_style_as", "remove_styles", "plan_style", "plan_from", "plan_until"]]
    plan("Advent", day(20), day(26))
    assert your_styles(editor_page(admin_client)) == [
        ["look_code", "apply_code", "save_style_as", "remove_styles", "plan_style", "plan_from", "plan_until",
         "remove_plans"]]
    SavedStyle.objects.all().delete()  # a plan can always be removed, even with no style left
    assert your_styles(editor_page(admin_client)) == [["look_code", "apply_code", "save_style_as", "remove_plans"]]
    PlannedLook.objects.update(starts_on=day(1), ends_on=day(12))  # ended: nothing to remove
    assert your_styles(editor_page(admin_client)) == [["look_code", "apply_code", "save_style_as"]]


def test_the_editor_shows_the_fields_and_a_tick_box_per_plan(admin_client, on_the_13th):
    set_appearance()
    make_styles("Summer", "Advent")
    plan("Advent", day(1), day(26))
    html = editor_page(admin_client).content.decode()
    assert re.search(r'<label[^>]*for="id_plan_style"[^>]*>Plan for a while:</label>', html)
    assert re.search(r'<label[^>]*for="id_plan_from"[^>]*>First day:</label>', html)  # Ruling 3025
    assert re.search(r'<label[^>]*for="id_plan_until"[^>]*>Last day:</label>', html)
    found = re.search(r'<div class="help" id="id_plan_style_helptext">\s*<div>(.*?)</div>', html, re.S)
    assert found.group(1) == PLAN_HELP
    options = re.findall(r'<option value="(\d*)"[^>]*>([^<]*)</option>',
                         html[html.index('name="plan_style"'):html.index("</select>", html.index('name="plan_style"'))])
    assert options == [("", "Choose a style"), *zip(pks("Summer", "Advent"), ["Summer", "Advent"])]  # Ruling 3026
    assert 'class="vDateField"' in html[html.index('name="plan_from"') - 200:html.index('name="plan_until"')]
    assert '<label id="id_remove_plans_label">Remove plans:</label>' in html
    assert '<div id="id_remove_plans" role="group" aria-labelledby="id_remove_plans_label">' in html
    boxes = re.findall(r'<input type="checkbox" name="remove_plans" value="(\d+)"[^>]*>\s*([^<]*)</label>', html)
    assert boxes == [(plan_pks("Advent")[0], "Advent, Dec. 1, 2026 – Dec. 26, 2026 (running now)")]


def test_the_styles_are_still_read_twice_per_page_with_plans(admin_client, on_the_13th):
    set_appearance()
    make_styles("Summer", "Winter")
    plan("Advent", day(1), day(26))
    with CaptureQueriesContext(connection) as queries:
        editor_page(admin_client)
    reads = [query["sql"] for query in queries.captured_queries if '"theming_savedstyle"."name"' in query["sql"]]
    assert len(reads) == 2, reads


def test_a_viewer_sees_no_planning_field_and_cannot_plan(client, on_the_13th):
    set_appearance()
    make_styles("Summer")
    plan("Hidden plan", day(1), day(26))
    viewer = staff_client(client, "view_appearance")
    response = editor_page(viewer)
    assert your_styles(response) == [["look_code"]]  # round 52: the code alone (Ruling 875)
    html = response.content.decode()
    for name in ("plan_style", "plan_from", "plan_until", "remove_plans", "Hidden plan", "Plan for a while"):
        assert name not in html, name
    style = SavedStyle.objects.get()
    assert viewer.post(CHANGE_URL, plan_data(style, day(20), day(26))).status_code == 403
    assert [row.name for row in PlannedLook.objects.all()] == ["Hidden plan"]


def messages_of(response):
    return [unescape(text) for text in re.findall(r'<li class="(?:success|warning)">(.*?)</li>',
                                                    response.content.decode())]


def test_planning_through_the_editor_says_so(admin_client, on_the_13th):
    set_appearance()
    style = a_style("Advent")
    plan("Old", day(14), day(15))
    plan("Older", day(16), day(17))
    response = admin_client.post(
        CHANGE_URL, plan_data(style, day(20), day(26), remove_plans=plan_pks("Old", "Older"), _continue="1"),
        follow=True, **EN)
    assert response.status_code == 200
    found = messages_of(response)
    assert "Plans removed: Old, Older." in found and "Plan “Advent” saved." in found
    assert found.index("Plans removed: Old, Older.") < found.index("Plan “Advent” saved.")
    assert [row.name for row in PlannedLook.objects.all()] == ["Advent"]
    # The fields are empty again, as the style's name is.
    html = response.content.decode()
    assert 'selected>Advent</option>' not in html
    assert "value=" not in re.search(r'<input type="text" name="plan_from"[^>]*>', html).group(0)


def test_the_errors_sit_on_their_fields_in_the_editor(admin_client, on_the_13th):
    set_appearance()
    style = a_style()
    plan("Christmas", day(24), day(26))
    response = admin_client.post(CHANGE_URL, plan_data(style, day(20), day(24)), **EN)
    assert response.status_code == 200
    html = response.content.decode()
    assert re.search(r'<ul class="errorlist"[^>]*id="id_plan_from_error"[^>]*>\s*<li>This overlaps “Christmas”.',
                     html)
    response = admin_client.post(CHANGE_URL, plan_data(style, day(20)), **EN)
    assert re.search(r'<ul class="errorlist"[^>]*id="id_plan_until_error"[^>]*>\s*<li>' + re.escape(INCOMPLETE),
                     response.content.decode())
    assert PlannedLook.objects.count() == 1


def test_a_plan_only_post_is_no_change_of_look(admin_client, monkeypatch):
    at_zurich(monkeypatch, 2026, 12, 13, 12, 0)
    appearance = set_appearance(accent="#a23b72")
    before = Appearance.objects.get().updated_at
    style = a_style()
    at_zurich(monkeypatch, 2026, 12, 13, 12, 5)
    response = admin_client.post(CHANGE_URL, plan_data(style, day(20), day(26), accent="#a23b72"))
    assert response.status_code == 302
    assert PlannedLook.objects.count() == 1
    stored = Appearance.objects.get()
    assert stored.updated_at > before  # saved, as every save of the page
    assert look_of(stored) == look_of(appearance)
    assert EarlierLook.objects.count() == 0  # no earlier look, now or when the plan starts or ends
    at_zurich(monkeypatch, 2026, 12, 27, 12, 0)
    cache.clear()
    assert current_theme().light.accent == accent_of({**BASE, "accent": "#a23b72"})
    assert EarlierLook.objects.count() == 0


def test_a_running_plan_does_not_do_the_first_steps_look(admin_client, on_the_13th):
    set_appearance()
    today_plan(accent="#cc00ff", font="classic")
    assert current_theme().light.accent != own_theme().light.accent
    html = admin_client.get("/admin/", **EN).content.decode()
    assert re.search(r"(\d+) of (\d+) done", html).groups() == ("0", "3")


def test_a_plan_refused_at_the_last_moment_is_said(admin_client, on_the_13th, monkeypatch):
    set_appearance()
    style = a_style()

    def refuse(form):
        form.plan_refused = "Advent"
        return "", []

    monkeypatch.setattr(AppearanceForm, "save_plans", refuse)
    response = admin_client.post(CHANGE_URL, plan_data(style, day(20), day(26)), follow=True, **EN)
    assert ("The style “Advent” was not planned: the plans or styles changed meanwhile. "
            "Check them and plan it again.") in messages_of(response)
    assert not any(text.startswith("Plan") for text in messages_of(response))


# --- the editor's notice (Ruling 837; plan task 4) ---------------------------------------------

def notice_of(html):
    found = re.findall(r'<p class="help appearance-plan-notice">(.*?)</p>', html, re.S)
    assert len(found) <= 1
    return found[0] if found else None


def test_the_notice_says_until_when_and_from_when(admin_client, on_the_13th):
    set_appearance(accent="#a23b72")
    plan('Advent <b>"&', day(1), day(26))
    html = editor_page(admin_client).content.decode()
    assert notice_of(html) == (
        "Until Dec. 26, 2026 the site, with its icons and pictures, shows the style "
        "“Advent &lt;b&gt;&quot;&amp;”. Changes to the look apply from Dec. 27, 2026, everything else at once.")


def test_the_notice_sits_in_the_fields_before_the_presets_and_adds_no_fieldset(admin_client, on_the_13th):
    from tests.test_editor_sections import find, has_class, outline  # it imports this module

    set_appearance()
    make_styles("Summer")
    plan("Advent", day(1), day(26))
    elements = outline(editor_page(admin_client).content.decode())
    [(notice_index, _notice, notice_at)] = find(elements, has_class("appearance-plan-notice"))
    [(_f, fields, _fields_at)] = find(elements, has_class("appearance-fields"))
    [(presets_index, _presets, _presets_at)] = find(elements, lambda node: node[1] == "appearance-presets")
    assert notice_at[-1] == fields and notice_index < presets_index
    assert len(find(elements, lambda node: node[0] == "fieldset")) == 9


def test_the_previews_keep_the_club_s_own_look_during_a_plan(admin_client, on_the_13th):
    set_appearance(accent="#a23b72")
    plan("Advent", day(1), day(26))
    response = editor_page(admin_client)
    assert all("accent=%23a23b72" in preview["url"] for preview in response.context["previews"][:2])
    assert "accent=%231f4e8c" not in response.content.decode()


def test_the_next_day_skips_plans_that_follow_on(admin_client, on_the_13th):
    set_appearance()
    plan("Advent", day(1), day(26))
    plan("Between the years", day(27), day(31))
    plan("New year", day(1, 1), day(2, 1))
    plan("Later", day(10, 1), day(12, 1))
    notice = notice_of(editor_page(admin_client).content.decode())
    assert notice.startswith("Until Dec. 26, 2026 the site") and "“Advent”" in notice
    assert "apply from Jan. 3, 2027," in notice


@pytest.mark.parametrize("first, last", [(day(14), day(20)), (day(1), day(12))])
def test_no_notice_without_a_plan_running_today(admin_client, on_the_13th, first, last):
    set_appearance()
    plan("Advent", first, last)
    assert notice_of(editor_page(admin_client).content.decode()) is None


def test_no_notice_without_any_plan(admin_client, on_the_13th):
    set_appearance()
    assert notice_of(editor_page(admin_client).content.decode()) is None


def test_viewers_get_no_notice(client, on_the_13th):
    set_appearance()
    plan("Advent", day(1), day(26))
    assert notice_of(editor_page(staff_client(client, "view_appearance")).content.decode()) is None


def test_the_notice_comes_from_the_database_not_the_cache(admin_client, on_the_13th):
    set_appearance()
    assert plan_for(TODAY) is None  # an empty list is cached
    plan("Advent", day(1), day(26))  # its commit would clear the list; here it stays cached
    assert "“Advent”" in notice_of(editor_page(admin_client).content.decode())


def test_next_free_day():
    advent = PlannedLook(starts_on=day(1), ends_on=day(26))
    assert next_free_day([advent], advent) == day(27)
    after = PlannedLook(starts_on=day(27), ends_on=day(27))
    gap = PlannedLook(starts_on=day(29), ends_on=day(31))
    assert next_free_day([advent, after, gap], advent) == day(28)
    assert next_free_day([advent, after, PlannedLook(starts_on=day(28), ends_on=day(2, 1))], advent) == day(3, 1)
    # Plans written from code may overlap: the next free day is still the first no plan covers.
    overlapping = PlannedLook(starts_on=day(20), ends_on=day(31))
    assert next_free_day([advent, overlapping], advent) == day(1, 1)
