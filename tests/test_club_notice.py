"""Round 38: a notice from the club (Rulings 481-494 and 506-515; §6 binds)."""
import importlib
from datetime import date, datetime, timezone as dt_timezone
from io import StringIO
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from signups import demo
from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import LOOK
from theming.models import Appearance, EarlierLook, SavedStyle
from theming.theme import current_theme, theme_from

pytestmark = pytest.mark.django_db
ZURICH = ZoneInfo("Europe/Zurich")
TEXT_LABEL = "Notice"
TEXT_HELP = ("One short line shown at the top of every page, for example “Summer break until "
             "12 August”. Leave empty for none.")
UNTIL_LABEL = "Show until"
UNTIL_HELP = "Optional. The notice disappears by itself after this day."
BREAK = "Summer break until 12 August"
LAST_DAY = date(2026, 8, 12)


def at_zurich(monkeypatch, *moment):
    """Freeze "now" at a Zurich time (as UTC, like Django's own)."""
    now = datetime(*moment, tzinfo=ZURICH).astimezone(dt_timezone.utc)
    monkeypatch.setattr(timezone, "now", lambda: now)
    return now


# --- the fields and the migration (Ruling 481) ------------------------------------------------

def test_the_fields():
    text = Appearance._meta.get_field("notice_text")
    until = Appearance._meta.get_field("notice_until")
    assert text.get_internal_type() == "CharField"
    assert (text.max_length, text.blank, text.null, text.default) == (160, True, False, "")
    assert until.get_internal_type() == "DateField"
    assert (until.blank, until.null) == (True, True)
    with translation.override("en"):
        assert (str(text.verbose_name), str(text.help_text)) == (TEXT_LABEL, TEXT_HELP)
        assert (str(until.verbose_name), str(until.help_text)) == (UNTIL_LABEL, UNTIL_HELP)


def test_a_new_row_has_no_notice():
    appearance = Appearance.load()
    assert (appearance.notice_text, appearance.notice_until) == ("", None)


def test_the_migration_follows_the_saved_styles():
    migration = importlib.import_module("theming.migrations.0016_notice").Migration
    assert migration.dependencies == [("theming", "0015_savedstyle")]
    assert [(op.model_name, op.name) for op in migration.operations] == [
        ("appearance", "notice_text"), ("appearance", "notice_until")]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_have_no_notice():
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0015_savedstyle")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, club_name="Verein Nord")
        migrate([("theming", "0016_notice")])
        assert list(Appearance.objects.values_list("club_name", "notice_text", "notice_until")) == [
            ("Verein Nord", "", None)]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the notice is content, not part of the look (Ruling 489) ---------------------------------

def test_the_notice_is_not_part_of_the_look():
    assert "notice_text" not in LOOK and "notice_until" not in LOOK
    for model in (EarlierLook, SavedStyle):
        names = [field.name for field in model._meta.get_fields()]
        assert "notice_text" not in names and "notice_until" not in names


# --- when it shows (Rulings 483, 506) ---------------------------------------------------------

def test_the_theme_has_no_notice_by_default():
    assert current_theme().notice == ""


def test_the_theme_carries_the_stripped_text():
    set_appearance(notice_text=f"  {BREAK}  ")
    assert current_theme().notice == BREAK


def test_a_text_of_spaces_is_no_notice():
    set_appearance(notice_text="   ")
    assert current_theme().notice == ""


@pytest.mark.parametrize("moment, until, shown", [
    # Late on the last day in Zurich: still shown.
    ((2026, 8, 12, 23, 59), LAST_DAY, True),
    # Just after midnight in Zurich (still 12 August in UTC): gone.
    ((2026, 8, 13, 0, 1), LAST_DAY, False),
    # The day before the last day, and a day after it.
    ((2026, 8, 11, 0, 1), LAST_DAY, True),
    ((2026, 8, 14, 12, 0), LAST_DAY, False),
    # Without a last day it never goes by itself.
    ((2026, 8, 13, 0, 1), None, True),
    ((2030, 1, 1, 0, 1), None, True),
])
def test_the_last_day_is_the_clubs_day(monkeypatch, moment, until, shown):
    set_appearance(notice_text=BREAK, notice_until=until)
    at_zurich(monkeypatch, *moment)
    assert current_theme().notice == (BREAK if shown else "")


@pytest.mark.parametrize("days, shown", [(-1, False), (0, True), (1, True)])
def test_yesterday_hidden_today_and_tomorrow_shown(monkeypatch, days, shown):
    at_zurich(monkeypatch, 2026, 8, 12, 0, 30)  # 11 August in UTC
    set_appearance(notice_text=BREAK, notice_until=date(2026, 8, 12 + days))
    assert current_theme().notice == (BREAK if shown else "")


def test_it_goes_at_midnight_without_a_save_or_a_query(monkeypatch, django_assert_num_queries):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    at_zurich(monkeypatch, 2026, 8, 12, 23, 59)
    assert current_theme().notice == BREAK  # the row is cached now
    at_zurich(monkeypatch, 2026, 8, 13, 0, 0)
    with django_assert_num_queries(0):
        assert current_theme().notice == ""


def test_the_text_and_date_stay_on_the_row_when_hidden(monkeypatch):
    appearance = set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    at_zurich(monkeypatch, 2026, 9, 1, 12, 0)
    assert theme_from(appearance).notice == ""
    stored = Appearance.objects.get()
    assert (stored.notice_text, stored.notice_until) == (BREAK, LAST_DAY)


# --- the form (Rulings 482, 491) --------------------------------------------------------------

def notice_form(**changes):
    form = AppearanceForm(data=form_data(**changes), instance=Appearance.load())
    with translation.override("en"):
        form.is_valid()
        errors = [str(message) for message in form.errors.get("notice_text", [])]
    return form, errors


def test_the_form_has_both_fields_after_the_welcome_text():
    fields = AppearanceForm.Meta.fields
    start = fields.index("welcome_text")
    assert fields[start:start + 3] == ["welcome_text", "notice_text", "notice_until"]


def test_line_breaks_and_runs_of_spaces_are_folded():
    form, errors = notice_form(notice_text="  Summer break\r\nuntil   12\tAugust \n")
    assert errors == [] and form.cleaned_data["notice_text"] == BREAK


def test_160_characters_are_kept_and_161_refused():
    form, errors = notice_form(notice_text="x" * 160)
    assert errors == [] and form.cleaned_data["notice_text"] == "x" * 160
    form, errors = notice_form(notice_text="x" * 161)
    assert errors == ["Ensure this value has at most 160 characters (it has 161)."]


def test_the_length_is_counted_after_folding():
    folded = "a" * 80 + " " + "b" * 79
    form, errors = notice_form(notice_text="a" * 80 + "\r\n\r\n  " + "b" * 79)
    assert errors == [] and form.cleaned_data["notice_text"] == folded


def test_the_box_holds_160_characters():
    widget = AppearanceForm().fields["notice_text"].widget
    assert widget.attrs["maxlength"] == "160"


def test_an_empty_notice_and_no_date_are_fine():
    form, errors = notice_form(notice_text="  \r\n ", notice_until="")
    assert errors == [] and form.is_valid(), form.errors
    assert (form.cleaned_data["notice_text"], form.cleaned_data["notice_until"]) == ("", None)


def test_a_date_in_the_past_is_allowed():
    form, errors = notice_form(notice_text=BREAK, notice_until="2020-01-31")
    assert errors == [] and form.is_valid(), form.errors
    assert form.cleaned_data["notice_until"] == date(2020, 1, 31)


# --- styles, earlier looks and the examples leave it (Rulings 489, 494, 515) ------------------

NOTICE = {"notice_text": BREAK, "notice_until": "2026-08-12"}
BERRY = {"accent": "#a23b72", "font": "rounded", "header": "colour", "background": "tinted",
         "corners": "round"}


def notice_of_the_row():
    row = Appearance.objects.get()
    return row.notice_text, row.notice_until


def test_saving_a_style_leaves_the_notice_and_keeps_none_in_the_style(admin_client):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    response = admin_client.post(CHANGE_URL, form_data(save_style_as="Summer", **NOTICE), **EN)
    assert response.status_code == 302
    assert notice_of_the_row() == (BREAK, LAST_DAY)
    style = SavedStyle.objects.get()
    assert not hasattr(style, "notice_text") and not hasattr(style, "notice_until")


def test_going_back_to_an_earlier_look_leaves_the_notice(admin_client):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    # Berry, then back to the first look, as the earlier look's button and Save do it.
    assert admin_client.post(CHANGE_URL, form_data(**BERRY, **NOTICE)).status_code == 302
    assert EarlierLook.objects.count() == 1
    assert admin_client.post(CHANGE_URL, form_data(**NOTICE)).status_code == 302
    row = Appearance.objects.get()
    assert (row.accent, row.font) == ("#1f6f5c", "standard")
    assert notice_of_the_row() == (BREAK, LAST_DAY)


def test_add_and_remove_examples_leave_the_notice(settings):
    settings.LANGUAGE_CODE = "en"
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    demo.create_examples()
    assert notice_of_the_row() == (BREAK, LAST_DAY)
    assert Appearance.objects.get().cover_is_sample  # the examples did save the row
    assert demo.remove_examples() == 5
    assert notice_of_the_row() == (BREAK, LAST_DAY)
    assert demo.remove_all_examples(cover=False, categories=False) == (0, False)
    assert notice_of_the_row() == (BREAK, LAST_DAY)


def test_examples_never_set_a_notice(settings):
    settings.LANGUAGE_CODE = "en"
    Appearance.load()
    demo.create_examples()
    assert notice_of_the_row() == ("", None)
