"""At the door: ticking the families who arrive, on the attendance list (round 46).

Rulings 671-684 (§3) and 685-700 (§5) of docs/superpowers/specs/2026-12-16-at-the-door-design.md.
"""
import importlib
from datetime import timedelta
from io import StringIO

import pytest
from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone, translation

from signups.admin import SignupAdmin, SignupInline
from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post
from tests.test_stale_admin_pages import fresh
from tests.test_waiting_admin import notes, row, signup_post, signup_url, table

pytestmark = pytest.mark.django_db
TICK = timezone.now().replace(microsecond=0) - timedelta(minutes=5)
FETCH = {"HTTP_X_REQUESTED_WITH": "fetch", **EN}
CONFIRMED, PENDING, WAITING, CANCELLED = (
    Signup.Status.CONFIRMED, Signup.Status.PENDING, Signup.Status.WAITING, Signup.Status.CANCELLED,
)


def url(s):
    return reverse("admin:signups_session_attendance", args=[s.pk])


def staff(client, *codenames):
    user = User.objects.create_user("door", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


def started(**kw):
    """A session that started an hour ago and runs for another hour."""
    start = timezone.now().replace(microsecond=0) - timedelta(hours=1)
    return make_session(starts_at=start, ends_at=start + timedelta(hours=2), **kw)


def tick(client, signup, arrived="1", **headers):
    return client.post(url(signup.session), {"signup": signup.pk, "arrived": arrived}, **{**EN, **headers})


# ---- task 1: the field and its guards (Rulings 671, 685-688) ----

def test_the_field_is_a_time_nobody_types():
    field = Signup._meta.get_field("arrived_at")
    assert field.null and field.blank and not field.editable
    with translation.override("en"):
        assert str(field.verbose_name) == "arrived at"
    assert make_signup(make_session()).arrived_at is None


def test_the_migration_is_0015_and_follows_0014():
    migration = importlib.import_module("signups.migrations.0015_signup_arrived_at").Migration
    assert migration.dependencies == [("signups", "0014_session_cancel_reason")]
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


@pytest.fixture
def ticked_behind_the_page(monkeypatch):
    """A tick at the door lands after the page loaded the sign-up and before it saves."""
    from signups import admin as signup_admin

    original = signup_admin._prepare_for_save

    def tick_then_prepare(signup, is_new):
        if not is_new:
            Signup.objects.filter(pk=signup.pk).update(arrived_at=TICK)
        return original(signup, is_new)

    monkeypatch.setattr(signup_admin, "_prepare_for_save", tick_then_prepare)


def test_a_session_page_save_keeps_a_tick_made_meanwhile(admin_client, ticked_behind_the_page):
    s = make_session()
    a = make_signup(s)
    data = session_post(s)
    data.update(table(row(0, a, name="Renamed")))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).arrived_at == TICK


def test_a_signup_page_save_keeps_a_tick_made_meanwhile(admin_client, ticked_behind_the_page):
    a = make_signup(make_session())
    r = admin_client.post(signup_url(a), signup_post(a, name="Renamed"), **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).arrived_at == TICK


def test_the_signup_page_shows_the_tick_read_only_next_to_no_show(admin_client):
    a = make_signup(make_session(), arrived_at=TICK)
    page = admin_client.get(signup_url(a), **EN).content.decode()
    assert "Arrived at" in page and 'name="arrived_at"' not in page
    assert page.index('name="no_show"') < page.index("Arrived at")
    assert SignupAdmin.fields.index("arrived_at") == SignupAdmin.fields.index("no_show") + 1
    assert "arrived_at" in SignupAdmin.readonly_fields
    # The form page only (Ruling 687): not in the list, not in the session page's table.
    assert "arrived_at" not in SignupAdmin.list_display
    assert "arrived_at" not in SignupInline.fields
    r = admin_client.post(signup_url(a), signup_post(a, name="Renamed"), **EN)
    assert r.status_code == 302
    assert fresh(a).arrived_at == TICK


def test_moving_a_signup_to_another_session_clears_its_tick(admin_client):
    """Ruling 700a: the tick was for the old session's door."""
    a = make_signup(make_session(), arrived_at=TICK)
    elsewhere = make_session(title="Elsewhere")
    r = admin_client.post(signup_url(a), signup_post(a, session=elsewhere.pk), **EN)
    assert r.status_code == 302
    assert fresh(a).session_id == elsewhere.pk and fresh(a).arrived_at is None


# ---- task 2: the view (Rulings 674-678, 683, 689-692, 694-696) ----

def test_a_tick_sets_the_time_clears_no_show_and_goes_back_to_the_row(admin_client):
    a = make_signup(make_session(), no_show=True)
    before = timezone.now()
    r = tick(admin_client, a)
    assert r.status_code == 302 and r["Location"] == f"{url(a.session)}#signup-{a.pk}"
    got = fresh(a)
    assert got.arrived_at is not None and got.arrived_at >= before.replace(microsecond=0)
    assert got.no_show is False


def test_an_untick_clears_the_time_and_leaves_no_show(admin_client):
    a = make_signup(make_session(), arrived_at=TICK, no_show=True)  # a hand correction
    r = tick(admin_client, a, "0")
    assert r.status_code == 302 and r["Location"].endswith(f"#signup-{a.pk}")
    assert fresh(a).arrived_at is None and fresh(a).no_show is True
    assert tick(admin_client, a, "0").status_code == 302  # unticking twice is the same
    assert fresh(a).arrived_at is None


def test_ticking_again_keeps_the_first_time(admin_client):
    """The values are explicit, not a flip; two ticks keep the first time (Rulings 673, 692)."""
    a = make_signup(make_session(), arrived_at=TICK)
    for _ in range(2):
        assert tick(admin_client, a).status_code == 302
    assert fresh(a).arrived_at == TICK


@pytest.mark.parametrize("status", [PENDING, WAITING, CANCELLED])
def test_only_a_confirmed_signup_of_this_session_can_be_ticked(admin_client, status):
    s = make_session()
    not_confirmed = make_signup(s, status=status)
    elsewhere = make_signup(make_session(title="Elsewhere"))
    assert tick(admin_client, not_confirmed).status_code == 404
    r = admin_client.post(url(s), {"signup": elsewhere.pk, "arrived": "1"}, **EN)
    assert r.status_code == 404
    for pk in (99999, -1, 10**30):
        assert admin_client.post(url(s), {"signup": pk, "arrived": "1"}, **EN).status_code == 404
    assert not Signup.objects.filter(arrived_at__isnull=False).exists()


@pytest.mark.parametrize("data", [
    {"signup": "abc", "arrived": "1"},
    {"signup": "", "arrived": "1"},
    {"arrived": "1"},
    {"signup": "1.0", "arrived": "1"},
    {"signup": "{pk}", "arrived": "2"},
    {"signup": "{pk}", "arrived": "true"},
    {"signup": "{pk}", "arrived": ""},
    {"signup": "{pk}"},
    {"signup": "{pk}", "arrived": "1", "action": "something_else"},
])
def test_anything_but_a_whole_number_and_0_or_1_is_400(admin_client, data):
    a = make_signup(make_session())
    data = {k: v.format(pk=a.pk) for k, v in data.items()}
    assert admin_client.post(url(a.session), data, **EN).status_code == 400
    assert fresh(a).arrived_at is None


def test_only_signup_arrived_and_action_are_read(admin_client):
    a = make_signup(make_session(), no_show=True, adults=2)
    r = admin_client.post(
        url(a.session),
        {"signup": a.pk, "arrived": "0", "no_show": "", "adults": "9", "arrived_at": "2020-01-01"},
        **EN,
    )
    assert r.status_code == 302
    got = fresh(a)
    assert (got.arrived_at, got.no_show, got.adults) == (None, True, 2)


@pytest.mark.parametrize("codenames", [
    ("view_session",),
    ("change_session",),
    ("view_session", "view_signup"),
    ("change_signup",),
])
def test_ticking_needs_change_signup_besides_seeing_the_session(client, codenames):
    a = make_signup(make_session())
    staff(client, *codenames)
    assert tick(client, a).status_code == 403
    r = client.post(url(started()), {"action": "no_shows"}, **EN)
    assert r.status_code == 403
    assert fresh(a).arrived_at is None


@pytest.mark.parametrize("codenames", [("view_session", "change_signup"), ("change_session", "change_signup")])
def test_a_helper_who_may_change_signups_can_tick(client, codenames):
    a = make_signup(make_session())
    staff(client, *codenames)
    assert tick(client, a).status_code == 302
    assert fresh(a).arrived_at is not None


def test_get_head_and_post_only(admin_client):
    s = make_session()
    assert admin_client.get(url(s)).status_code == 200
    assert admin_client.head(url(s)).status_code == 200
    for method in (admin_client.put, admin_client.patch, admin_client.delete, admin_client.options):
        assert method(url(s)).status_code == 405


def test_a_tick_on_a_called_off_session_is_403(admin_client):
    a = make_signup(make_session(cancelled_at=timezone.now()))
    assert tick(admin_client, a).status_code == 403
    assert tick(admin_client, a, "0").status_code == 403
    assert fresh(a).arrived_at is None


def test_with_the_script_the_answer_is_json_with_fresh_counts(admin_client):
    s = make_session()
    a = make_signup(s, name="Anna", adults=2, children=1)
    b = make_signup(s, name="Bert", adults=1, children=0)
    make_signup(s, name="Cleo", adults=1, children=2)
    make_signup(s, name="Pending Pete", adults=5, status=PENDING)
    make_signup(s, name="Waiting Wanda", adults=5, status=WAITING, arrived_at=TICK)
    r = tick(admin_client, a, **FETCH)
    assert r.status_code == 200 and r["Content-Type"] == "application/json"
    assert r.json() == {
        "arrived": True, "families": 1, "people": 3,
        "line": "Here: 1 of 3 families · 3 of 7 people",
    }
    Signup.objects.filter(pk=b.pk).update(arrived_at=TICK)  # a second phone at the door
    assert tick(admin_client, a, "0", **FETCH).json() == {
        "arrived": False, "families": 1, "people": 1,
        "line": "Here: 1 of 3 families · 1 of 7 people",
    }


def test_the_line_follows_each_total_for_its_plural(admin_client):
    a = make_signup(make_session(), adults=1, children=0)
    assert tick(admin_client, a, **FETCH).json()["line"] == "Here: 1 of 1 family · 1 of 1 person"
    assert tick(admin_client, a, "0", **FETCH).json()["line"] == "Here: 0 of 1 family · 0 of 1 person"


def test_with_the_script_errors_stay_plain_errors(admin_client):
    s = make_session()
    other = make_signup(make_session(title="Elsewhere"))
    r = admin_client.post(url(s), {"signup": other.pk, "arrived": "1"}, **FETCH)
    assert r.status_code == 404
    r = admin_client.post(url(s), {"signup": "x", "arrived": "1"}, **FETCH)
    assert r.status_code == 400


# ---- the no-show step (Rulings 678, 694, 695) ----

def no_shows(client, s, follow=False, **headers):
    return client.post(url(s), {"action": "no_shows"}, follow=follow, **{**EN, **headers})


def test_the_no_show_step_before_the_start_is_400(admin_client):
    s = make_session()
    a = make_signup(s)
    assert no_shows(admin_client, s).status_code == 400
    assert fresh(a).no_show is False


def test_the_no_show_step_on_a_called_off_session_is_403(admin_client):
    s = started(cancelled_at=timezone.now())
    a = make_signup(s)
    assert no_shows(admin_client, s).status_code == 403
    assert fresh(a).no_show is False


def test_the_no_show_step_marks_exactly_the_confirmed_families_without_a_tick(admin_client):
    s = started()
    came = make_signup(s, arrived_at=TICK, no_show=True)  # wrongly marked by hand
    absent = make_signup(s)
    already = make_signup(s, no_show=True)
    pending = make_signup(s, status=PENDING)
    waiting = make_signup(s, status=WAITING)
    elsewhere = make_signup(started(title="Elsewhere"))
    r = no_shows(admin_client, s)
    assert r.status_code == 302 and r["Location"] == url(s)  # the top, not a row
    assert notes(r) == [("success", "1 family marked as did not turn up.")]
    assert [fresh(x).no_show for x in (came, absent, already, pending, waiting, elsewhere)] == [
        False, True, True, False, False, False,
    ]
    assert fresh(came).arrived_at == TICK  # the step never touches the ticks


def test_the_message_counts_the_families_it_changed(admin_client):
    s = started()
    for _ in range(3):
        make_signup(s)
    make_signup(s, arrived_at=TICK)
    r = no_shows(admin_client, s)
    assert notes(r) == [("success", "3 families marked as did not turn up.")]


def test_repeating_the_step_after_a_late_tick_is_the_same_as_running_it_once(admin_client):
    s = started()
    late = make_signup(s)
    absent = make_signup(s)
    no_shows(admin_client, s, follow=True)  # the page shows the message
    assert fresh(late).no_show is True
    tick(admin_client, late)  # a late family is not a no-show
    assert fresh(late).no_show is False
    r = no_shows(admin_client, s)
    assert (fresh(late).no_show, fresh(absent).no_show) == (False, True)
    assert notes(r) == [(
        "info",
        "Nothing changed: everyone without “Here” is already marked as did not turn up.",
    )]


def test_a_repeat_that_only_clears_a_mark_does_not_say_nothing_changed(admin_client):
    """Ruling 700b: a hand-set mark on a family with a tick is cleared and reported."""
    s = started()
    came = make_signup(s, arrived_at=TICK, no_show=True)
    r = no_shows(admin_client, s)
    assert fresh(came).no_show is False
    assert notes(r) == [("success", "0 families marked as did not turn up.")]


def test_the_step_on_a_session_that_is_over_still_works(admin_client):
    start = timezone.now() - timedelta(days=3)
    s = make_session(starts_at=start, ends_at=start + timedelta(hours=2))
    a = make_signup(s)
    assert no_shows(admin_client, s).status_code == 302
    assert fresh(a).no_show is True
