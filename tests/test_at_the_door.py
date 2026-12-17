"""At the door: ticking the families who arrive, on the attendance list (round 46).

Rulings 671-684 (§3) and 685-700 (§5) of docs/superpowers/specs/2026-12-16-at-the-door-design.md.
"""
import importlib
import json
import shutil
import subprocess
import re
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path
from zoneinfo import ZoneInfo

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
        # Ruling 890: the step's button keeps its count.
        "step": "Mark everyone without “Here” as did not turn up (2 families)", "absent": 2,
    }
    Signup.objects.filter(pk=b.pk).update(arrived_at=TICK)  # a second phone at the door
    assert tick(admin_client, a, "0", **FETCH).json() == {
        "arrived": False, "families": 1, "people": 1,
        "line": "Here: 1 of 3 families · 1 of 7 people",
        "step": "Mark everyone without “Here” as did not turn up (2 families)", "absent": 2,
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


# ---- task 3: the page (Rulings 672, 673, 677-681, 690, 693, 697-700) ----

SCRIPT = Path(__file__).resolve().parent.parent / "signups/static/signups/attendance.js"
ZH = ZoneInfo("Europe/Zurich")


def page(client, s) -> str:
    r = client.get(url(s), **EN)
    assert r.status_code == 200
    return r.content.decode()


def page_css(html) -> tuple[str, str]:
    """(screen, print): the attendance page's own style block, split at its print rules."""
    [css] = [c for c in re.findall(r"<style>(.*?)</style>", html, re.S) if ".attendance-table" in c]
    screen, printed = css.split("@media print{", 1)
    return screen, printed


def toggles(html) -> list[str]:
    return re.findall(r'<button type="submit" name="arrived"[^>]*>', html)


def test_a_ticking_organiser_gets_a_toggle_in_each_confirmed_row(admin_client):
    """The toggle's name begins with its visible word, «Da: Lina Roth» (Ruling 700c)."""
    s = make_session()
    lina = make_signup(s, name="Lina Roth", adults=1, children=2)
    came = make_signup(s, name="Bert Came", adults=2, children=0, arrived_at=TICK)
    make_signup(s, name="Pending Pete", status=PENDING)
    html = page(admin_client, s)
    assert '<table class="attendance-table can-tick">' in html
    assert f'<tr id="signup-{lina.pk}">' in html and f'<tr id="signup-{came.pk}">' in html
    assert toggles(html) == [
        f'<button type="submit" name="arrived" value="0" class="arrive" aria-pressed="true" '
        f'aria-label="Here: Bert Came">',
        f'<button type="submit" name="arrived" value="1" class="arrive" aria-pressed="false" '
        f'aria-label="Here: Lina Roth">',
    ]
    form = html[html.index(f'<tr id="signup-{lina.pk}">'):]
    form = form[form.index("<form"):form.index("</form>")]
    assert f'action="{url(s)}"' in form and 'method="post"' in form
    assert 'name="csrfmiddlewaretoken"' in form
    assert f'<input type="hidden" name="signup" value="{lina.pk}">' in form
    assert '<input type="hidden" name="arrived" value="1">' in form
    assert '<svg' in form and 'aria-hidden="true"' in form and ">Here</button>" in form
    assert (
        '<p class="attendance-live" role="status" aria-live="polite" '
        'data-error="Not saved – please tap again.">Here: 1 of 2 families · 2 of 5 people</p>'
    ) in html
    assert html.index('class="attendance-live"') < html.index('<table class="attendance-table')
    # The plan stays, for print (Ruling 677).
    assert "Adults: 3 · Children: 2 · Total: 5" in html


def test_a_name_with_quotes_stays_inside_the_label(admin_client):
    s = make_session()
    make_signup(s, name='Anna "Nini" <Roth>')
    [button] = toggles(page(admin_client, s))
    assert 'aria-label="Here: Anna &quot;Nini&quot; &lt;Roth&gt;"' in button


@pytest.mark.parametrize("codenames", [("view_session",), ("change_session",), ("view_session", "view_signup")])
def test_without_change_signup_the_list_is_as_before(client, codenames):
    s = started()
    make_signup(s, name="Lina Roth")
    make_signup(s, name="Bert Came", arrived_at=TICK)
    html = page(staff(client, *codenames), s)
    assert '<table class="attendance-table">' in html
    assert toggles(html) == [] and "<form" not in html.split('id="content-main"', 1)[1]
    assert "attendance-live" not in html.replace(".attendance-live", "")
    assert "attendance.js" not in html
    assert "did not turn up" not in html
    # The square, with a tick for a family already marked as arrived.
    assert html.count('<span class="tick" aria-hidden="true"></span>') == 1
    assert '<span class="tick" role="img" aria-label="Arrived">✓</span>' in html


def test_a_called_off_session_is_read_only_and_says_so(admin_client):
    s = started(cancelled_at=timezone.now())
    make_signup(s, name="Lina Roth")
    html = page(admin_client, s)
    assert "<p><strong>This session is called off.</strong></p>" in html
    assert html.index("This session is called off.") < html.index('<table class="attendance-table">')
    assert toggles(html) == [] and "attendance.js" not in html
    assert 'name="action"' not in html and "did not turn up" not in html


def test_a_session_that_is_not_called_off_has_no_such_line(admin_client):
    s = make_session()
    make_signup(s)
    assert "This session is called off." not in page(admin_client, s)


def test_nobody_signed_up_shows_no_line_and_no_step(admin_client):
    html = page(admin_client, started())
    assert "Nobody has signed up yet." in html
    assert "attendance-live" not in html.replace(".attendance-live", "")
    assert 'name="action"' not in html


def no_show_form(html) -> str:
    start = html.index('<form method="post" class="attendance-no-shows"')
    return html[start:html.index("</form>", start)]


def test_before_the_start_there_is_no_no_show_step(admin_client):
    s = make_session()
    make_signup(s)
    assert "attendance-no-shows" not in page(admin_client, s).replace(".attendance-no-shows", "")


def test_once_started_the_step_is_under_the_table_with_its_count(admin_client):
    s = started()
    make_signup(s)
    make_signup(s)
    make_signup(s, arrived_at=TICK)
    make_signup(s, status=PENDING)
    html = page(admin_client, s)
    form = no_show_form(html)
    assert html.index("</table>") < html.index('class="attendance-no-shows"')
    assert f'action="{url(s)}"' in form and 'name="csrfmiddlewaretoken"' in form
    assert '<input type="hidden" name="action" value="no_shows">' in form
    assert (
        '<button type="submit" class="button">'
        "Mark everyone without “Here” as did not turn up (2 families)</button>"
    ) in form


def test_the_step_counts_one_family_in_the_singular(admin_client):
    s = started()
    make_signup(s)
    make_signup(s, arrived_at=TICK)
    assert "Mark everyone without “Here” as did not turn up (1 family)</button>" in no_show_form(
        page(admin_client, s)
    )


def test_when_everyone_is_here_the_step_is_disabled(admin_client):
    s = started()
    make_signup(s, arrived_at=TICK)
    form = no_show_form(page(admin_client, s))
    assert '<button type="submit" class="button" disabled>Everyone is here – nothing to mark</button>' in form


def test_the_breadcrumb_leads_back_to_the_session_and_the_title_says_attendance_list(admin_client):
    """Through the programme, as every page of the section (Ruling 3126); one heading for
    one thing: h1 «Attendance list», h2 the session (Ruling 3127, which reverses 700's h2)."""
    s = make_session(title="Forest afternoon")
    html = page(admin_client, s)
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', html, re.S).group(1)
    crumbs = " ".join(crumbs.split())
    assert crumbs == (
        f'<a href="{reverse("admin:index")}">Home</a> '
        f'&rsaquo; <a href="{reverse("admin:app_list", kwargs={"app_label": "signups"})}">Programme</a> '
        f'&rsaquo; <a href="{reverse("admin:signups_session_changelist")}">Sessions</a> '
        f'&rsaquo; <a href="{change_url(s)}">Forest afternoon</a> &rsaquo; Attendance list'
    )
    assert "<h1>Attendance list</h1>" in html and "<h2>Forest afternoon</h2>" in html
    assert "<h2>Attendance list</h2>" not in html
    assert re.search(r"<title>Forest afternoon \| Attendance list \| ", html)


# ---- the styles ----

def test_the_toggle_is_44px_and_centred_in_a_middle_aligned_cell(admin_client):
    screen, _ = page_css(page(admin_client, make_session()))
    assert ".arrive{display:inline-flex;align-items:center;justify-content:center;" in screen
    assert "min-inline-size:44px;min-block-size:44px;" in screen
    assert ".can-tick td{vertical-align:middle}" in screen
    assert ".can-tick td.door{padding:4px 8px}" in screen
    # Pressed and not pressed differ by more than colour: the icon is filled or an outline.
    assert '.arrive[aria-pressed="true"] circle{fill:currentColor}' in screen
    assert ".arrive svg{flex:none;fill:none;stroke:currentColor;" in screen
    # On screen the toggle takes the square's place.
    assert ".can-tick .tick{display:none}" in screen


def test_printing_hides_the_forms_and_the_line_and_shows_the_square(admin_client):
    s = started()
    make_signup(s, arrived_at=TICK)
    html = page(admin_client, s)
    _, printed = page_css(html)
    hidden = printed.split("{display:none !important}", 1)[0]
    for selector in (".attendance-live", ".attendance-table form", ".attendance-no-shows"):
        assert selector in hidden.split(",")
    assert ".attendance-table.can-tick .tick{display:inline-block}" in printed
    # The square of a family already ticked holds a ✓, centred.
    assert '<span class="tick" role="img" aria-label="Arrived">✓</span>' in html
    assert "text-align:center;line-height:18px" in page_css(html)[0]
    # The pins of the earlier rounds hold.
    assert "#toggle-nav-sidebar" in printed and "#nav-sidebar" in printed
    assert ".main.shifted > #nav-sidebar + .content" in printed and "max-width:none" in printed
    assert ".attendance-table tfoot th,.attendance-table tfoot td{color:#000}" in printed


# ---- the script ----

def test_the_script_is_small_plain_and_loaded_only_on_this_page(admin_client):
    assert 0 < SCRIPT.stat().st_size <= 2000  # Ruling 975
    text = SCRIPT.read_text()
    assert '"X-Requested-With": "fetch"' in text and 'credentials: "same-origin"' in text
    assert 'fd.set("arrived", button.value)' in text
    assert "textContent" in text and "innerHTML" not in text
    assert "dataset.error" in text and "aria-pressed" in text
    s = make_session()
    make_signup(s)
    tag = '<script src="/static/signups/attendance.js" defer></script>'
    assert page(admin_client, s).count(tag) == 1
    for other in ("/admin/", change_url(s), reverse("admin:signups_signup_changelist")):
        assert "attendance.js" not in admin_client.get(other, **EN).content.decode()


# ---- «Demnächst» (Rulings 681, 693) ----

def local(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=ZH)


@pytest.mark.parametrize("now, starts, label", [
    (local(2026, 12, 16, 23, 59), local(2026, 12, 17, 0, 30), "Attendance list"),  # tomorrow
    (local(2026, 12, 17, 0, 1), local(2026, 12, 17, 0, 30), "Record attendance"),  # today
    (local(2026, 12, 17, 0, 1), local(2026, 12, 17, 23, 30), "Record attendance"),  # tonight
    (local(2026, 12, 17, 0, 40), local(2026, 12, 16, 23, 30), "Record attendance"),  # under way
    (local(2026, 12, 17, 0, 1), local(2026, 12, 18, 0, 0), "Attendance list"),  # tomorrow
    (local(2026, 12, 17, 0, 1), local(2026, 12, 20, 18, 0), "Attendance list"),  # another day
])
def test_coming_up_says_record_attendance_today_and_while_under_way(admin_client, monkeypatch, now, starts, label):
    monkeypatch.setattr(timezone, "now", lambda: now)
    s = make_session(starts_at=starts, ends_at=starts + timedelta(hours=2))
    html = admin_client.get("/admin/", **EN).content.decode()
    [found] = re.findall(rf'<a href="{re.escape(url(s))}"[^>]*>([^<]*)</a>', html)
    assert found == label


# ---- Ruling 975: the printed square follows the script's ticks ----

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")

# The page, as far as the script sees it: one row's form, the square before it, the live line.
TICK_PAGE = r"""
const [script, answer, before] = process.argv.slice(1);
const square = { textContent: before };
const attrs = {};
const button = { value: before ? "0" : "1", disabled: false, setAttribute: (k, v) => (attrs[k] = v) };
const hidden = { value: button.value };
const form = {
  action: "/tick", parentNode: { querySelector: (s) => (s === ".tick" ? square : null) },
  querySelector: (s) => (s === "button.arrive" ? button : s === "input[name=arrived]" ? hidden : null),
};
let submit;
const live = { textContent: "", dataset: { error: "E" } };
globalThis.document = {
  activeElement: null, body: {},
  querySelector: (s) => (s === ".attendance-live" ? live : null),
  addEventListener: (type, fn) => (submit = fn),
};
globalThis.FormData = class { set() {} };
globalThis.fetch = () => Promise.resolve({ ok: true, json: () => JSON.parse(answer) });
require(script);
submit({ target: form, preventDefault() {} });
setTimeout(() => console.log(JSON.stringify({ square: square.textContent, pressed: attrs["aria-pressed"], line: live.textContent })), 50);
"""


def tick_in_node(answer, before=""):
    out = subprocess.run(["node", "-e", TICK_PAGE, str(SCRIPT), json.dumps(answer), before],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


@needs_node
def test_a_tick_without_a_reload_prints_its_square():
    seen = tick_in_node({"line": "1 of 2 here", "arrived": True, "step": "S", "absent": 1})
    assert seen == {"square": "✓", "pressed": "true", "line": "1 of 2 here"}


@needs_node
def test_an_untick_without_a_reload_prints_an_empty_square():
    seen = tick_in_node({"line": "0 of 2 here", "arrived": False, "step": "S", "absent": 2}, before="✓")
    assert seen == {"square": "", "pressed": "false", "line": "0 of 2 here"}


# ---- round 70: the no-show button has room at its sides (Rulings 2607, 2627) ----

def test_the_no_show_button_has_room_at_its_sides(admin_client):
    """base.css squeezes every form .button to 2px 3px; the page's one rule for the button
    (0,2,0) gives Django's own button padding back, beside the 44 px height it had."""
    screen, _ = page_css(page(admin_client, started()))
    [body] = re.findall(r"(?:^|[}\n])\.attendance-no-shows \.button\{([^}]*)\}", screen)
    declarations = body.split(";")
    assert "padding:10px 15px" in declarations and "min-block-size:44px" in declarations
