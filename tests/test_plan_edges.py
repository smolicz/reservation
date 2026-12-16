"""The edges of planned looks and pasted codes found by the theming review (Rulings 970-972)."""
import re
from datetime import date

import pytest
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, form_data, staff_client
from tests.test_look_code import SCRIPT
from tests.test_look_for_a_season import a_style, day, on_the_13th, plan, plan_errors  # noqa: F401
from theming.models import Appearance, PlannedLook, SavedStyle
from theming.plans import next_free_day

pytestmark = pytest.mark.django_db
TOO_FAR = "The last day can be at most two years ahead."


# --- Ruling 970: a plan has an end, and the editor survives one at the end of time ------------

def test_a_last_day_more_than_two_years_ahead_is_refused(on_the_13th):
    style = a_style()
    assert plan_errors("plan_until", style, day(20), date(2028, 12, 14)) == [TOO_FAR]
    assert plan_errors("plan_until", style, day(20), date(9999, 12, 31)) == [TOO_FAR]


def test_a_last_day_exactly_two_years_ahead_is_allowed(on_the_13th):
    style = a_style()
    assert plan_errors("plan_until", style, day(20), date(2028, 12, 13)) == []


def test_two_years_after_the_29th_of_february_is_the_28th():
    from theming.forms import two_years_after
    assert two_years_after(date(2028, 2, 29)) == date(2030, 2, 28)
    assert two_years_after(date(2026, 12, 13)) == date(2028, 12, 13)


def test_the_next_free_day_stops_at_the_last_date():
    endless = plan("Endless", date(2026, 12, 1), date.max)
    assert next_free_day([endless], endless) == date.max
    first = plan("First", date(9999, 12, 1), date(9999, 12, 30), accent="#123456")
    last = plan("Last", date(9999, 12, 31), date.max)
    assert next_free_day([first, last], first) == date.max
    assert next_free_day([first], first) == date(9999, 12, 31)


def test_the_editor_opens_while_a_plan_runs_to_the_end_of_time(client, on_the_13th):
    plan("Endless", day(1), date.max)
    response = editor(client).get(CHANGE_URL)
    assert response.status_code == 200


# --- Ruling 971: a pasted code is taken over once ---------------------------------------------

def test_the_script_empties_the_paste_box_once_it_has_filled_the_fields():
    text = SCRIPT.read_text(encoding="utf-8")
    taken = text[text.index("apply.oninput"):]
    taken = taken[:taken.index("apply.onblur")]
    assert re.search(r'apply\.value = ""', taken)
    # After the fields are filled and before the words are said.
    assert taken.index("dispatchEvent") < taken.index('apply.value = ""') < taken.index("mark(false)")


# --- Ruling 972: no refusal the page cannot show ----------------------------------------------

def editor(client):
    Appearance.load()  # the row the editor changes
    return staff_client(client, "view_appearance", "change_appearance")


def test_a_plan_that_ended_while_the_page_was_open_is_no_error(client, on_the_13th):
    ended = plan("Advent", day(1), day(12))
    plan("Later", day(20), day(26))
    response = editor(client).post(CHANGE_URL, form_data(club_name="Neu", remove_plans=[str(ended.pk)]))
    assert response.status_code == 302
    assert Appearance.load().club_name == "Neu"
    assert not PlannedLook.objects.filter(name="Advent").exists()  # pruned as ended plans are


def test_a_ticked_plan_that_is_gone_is_no_error_when_the_box_is_not_shown(client, on_the_13th):
    response = editor(client).post(CHANGE_URL, form_data(club_name="Neu", remove_plans=["999"]))
    assert response.status_code == 302
    assert Appearance.load().club_name == "Neu"


def test_a_ticked_plan_that_is_gone_is_no_error_when_the_box_is_shown(client, on_the_13th):
    plan("Later", day(20), day(26))
    response = editor(client).post(CHANGE_URL, form_data(club_name="Neu", remove_plans=["999"]))
    assert response.status_code == 302
    assert PlannedLook.objects.filter(name="Later").exists()


def test_a_ticked_style_that_is_gone_is_no_error(client, on_the_13th):
    kept = a_style("Kept")
    response = editor(client).post(CHANGE_URL, form_data(club_name="Neu", remove_styles=["999"]))
    assert response.status_code == 302
    assert SavedStyle.objects.filter(pk=kept.pk).exists()


def test_a_plan_of_a_style_that_is_gone_with_no_style_left_is_no_hidden_error(client, on_the_13th):
    gone = a_style("Gone")
    pk = gone.pk
    gone.delete()
    data = form_data(club_name="Neu", plan_style=str(pk), plan_from=day(20).isoformat(),
                     plan_until=day(26).isoformat())
    response = editor(client).post(CHANGE_URL, data)
    assert response.status_code == 302
    assert Appearance.load().club_name == "Neu"
    assert not PlannedLook.objects.exists()


def test_a_shown_planning_field_still_says_what_is_wrong(client, on_the_13th):
    style = a_style()
    data = form_data(plan_style=str(style.pk), plan_from=day(20).isoformat(), plan_until="9999-12-31")
    with translation.override("en"):
        response = editor(client).post(CHANGE_URL, data, HTTP_ACCEPT_LANGUAGE="en")
    assert response.status_code == 200
    assert TOO_FAR in response.content.decode()


def test_the_form_itself_keeps_every_field():
    """The admin leaves out what its page does not show; the form class keeps all of them, so
    the form's own tests and any other page see every field."""
    from theming.forms import AppearanceForm
    assert {"remove_styles", "plan_style", "plan_from", "plan_until", "remove_plans"} <= set(
        AppearanceForm.base_fields)
