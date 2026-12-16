"""Quick dates on the session page (round 49).

Rulings 755-765 (§2), 782-796 (§4) and 950-959 (§5) of
docs/superpowers/specs/2026-12-16-quick-dates-design.md; §5 wins over §4, §4 over §2.
"""
import re
from datetime import UTC, datetime, timedelta
from html import unescape
from zoneinfo import ZoneInfo

import pytest
from django.contrib.admin.models import LogEntry
from django.contrib.admin.widgets import AdminSplitDateTime
from django.contrib.auth.models import Permission, User
from django.core import mail
from django.urls import reverse
from django.utils import timezone, translation

from signups.models import Session
from tests.factories import make_session, make_signup
from tests.test_admin import session_post

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZURICH = ZoneInfo("Europe/Zurich")
ADD = reverse("admin:signups_session_add")
CHANGELIST = reverse("admin:signups_session_changelist")


def zurich(*args) -> datetime:
    """A Zurich wall time, given in UTC as the database returns it."""
    return datetime(*args, tzinfo=ZURICH).astimezone(UTC)


def change_url(session):
    return reverse("admin:signups_session_change", args=[session.pk])


def copy_url(session):
    return f"{ADD}?copy_from={session.pk}"


def staff(client, *codenames):
    user = User.objects.create_user("organiser", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


def html_of(client, url, headers=EN) -> str:
    response = client.get(url, **headers)
    assert response.status_code == 200
    return response.content.decode()


def box(html, name) -> str:
    return re.search(rf'<input [^>]*name="{name}"[^>]*>', html).group(0)


def value_of(html, name) -> str:
    found = re.search(r'value="([^"]*)"', box(html, name))
    return unescape(found.group(1)) if found else ""


def shown(html) -> dict:
    """The four date and time boxes' values as the page shows them, which the browser posts back."""
    return {name: value_of(html, name) for name in ("starts_at_0", "starts_at_1", "ends_at_0", "ends_at_1")}


def a_session_with_a_family(**overrides):
    s = make_session(**overrides)
    make_signup(s, name="Anna", email="anna@example.ch")
    return s


# ---- task 1: the widgets (Rulings 755, 782-785, 953, 954, 956) ----

def test_the_form_uses_the_native_widgets_which_stay_admin_split_widgets():
    from signups.admin import NativeSplitDateTime, NativeSplitDateTimeEnd, SessionAdminForm

    form = SessionAdminForm()
    start, end = form.fields["starts_at"].widget, form.fields["ends_at"].widget
    assert type(start) is NativeSplitDateTime and type(end) is NativeSplitDateTimeEnd
    assert isinstance(start, AdminSplitDateTime) and isinstance(end, NativeSplitDateTime)
    for widget in (start, end):
        date, time = widget.widgets
        assert date.input_type == "date" and date.format == "%Y-%m-%d"
        assert time.input_type == "time"
        assert "class" not in date.attrs and "class" not in time.attrs


@pytest.mark.parametrize("headers", [EN, DE])
def test_the_boxes_are_native_iso_and_whole_minutes(admin_client, headers):
    s = make_session(starts_at=zurich(2026, 12, 21, 9, 30), ends_at=zurich(2026, 12, 21, 11, 0))
    html = html_of(admin_client, change_url(s), headers)
    assert shown(html) == {"starts_at_0": "2026-12-21", "starts_at_1": "09:30",
                           "ends_at_0": "2026-12-21", "ends_at_1": "11:00"}
    for field in ("starts_at", "ends_at"):
        date, time = box(html, f"{field}_0"), box(html, f"{field}_1")
        assert date.startswith('<input type="date"') and time.startswith('<input type="time"')
        assert 'step="60"' in time and "step" not in date
        assert f'id="id_{field}_0"' in date and f'id="id_{field}_1"' in time
    assert "vDateField" not in html and "vTimeField" not in html
    assert "datetimeshortcuts" not in html


def test_a_time_stored_with_seconds_shows_them_and_steps_by_the_second(admin_client):
    s = make_session(starts_at=zurich(2026, 12, 21, 9, 0, 30), ends_at=zurich(2026, 12, 21, 11, 0))
    html = html_of(admin_client, change_url(s))
    assert value_of(html, "starts_at_1") == "09:00:30" and 'step="1"' in box(html, "starts_at_1")
    assert value_of(html, "ends_at_1") == "11:00" and 'step="60"' in box(html, "ends_at_1")


def test_the_time_box_writes_seconds_only_when_there_are_some():
    from datetime import time

    from signups.admin import NativeSplitDateTime

    time_box = NativeSplitDateTime().widgets[1]
    assert time_box.format_value(time(9, 30)) == "09:30"
    assert time_box.format_value(time(9, 30, 15)) == "09:30:15"
    assert time_box.format_value(time(9, 30, 0, 500)) == "09:30"
    assert time_box.format_value("9:30:15") == "9:30:15"  # typed: as it was typed
    assert time_box.format_value(None) is None
    attrs = lambda value: time_box.get_context("t", value, {})["widget"]["attrs"]  # noqa: E731
    assert attrs(time(9, 30))["step"] == "60" and attrs(time(9, 30, 15))["step"] == "1"
    assert attrs("09:30:15")["step"] == "1" and attrs("09:30")["step"] == "60" and attrs(None)["step"] == "60"


@pytest.mark.parametrize("headers, names", [
    (EN, ["Starts at, date", "Starts at, time", "Ends at, date", "Ends at, time"]),
    (DE, ["Beginn, Datum", "Beginn, Zeit", "Ende, Datum", "Ende, Zeit"]),
])
def test_the_boxes_keep_their_names_and_djangos_words(admin_client, headers, names):
    html = html_of(admin_client, change_url(make_session()), headers)
    found = [re.search(r'aria-label="([^"]*)"', box(html, name)).group(1)
             for name in ("starts_at_0", "starts_at_1", "ends_at_0", "ends_at_1")]
    assert found == names
    words = ("Date:", "Time:") if headers is EN else ("Datum:", "Zeit:")
    assert html.count(f"{words[0]} <input") == 2 and html.count(f"{words[1]} <input") == 2


@pytest.mark.parametrize("url", ["add", "copy", "change"])
def test_the_session_pages_lose_the_calendar_scripts_but_keep_the_admins_own(admin_client, url):
    s = make_session()
    html = html_of(admin_client, {"add": ADD, "copy": copy_url(s), "change": change_url(s)}[url])
    assert "admin/js/calendar.js" not in html and "admin/js/admin/DateTimeShortcuts.js" not in html
    assert "admin/js/core.js" in html and "/admin/jsi18n/" in html


def test_the_appearance_editor_keeps_djangos_date_widget(admin_client):
    from tests.test_club_notice import editor_page

    html = editor_page(admin_client).content.decode()
    assert 'class="vDateField"' in html
    assert "admin/js/calendar.js" in html and "admin/js/admin/DateTimeShortcuts.js" in html


def post_back(client, s, **changes):
    """The change page's form as the browser sends it back: the boxes as shown, nothing changed."""
    html = html_of(client, change_url(s))
    data = session_post(s, picture_focus="middle", **{**shown(html), **changes})
    return client.post(change_url(s), data, **EN)


@pytest.mark.parametrize("starts_at", [
    zurich(2026, 12, 21, 9, 30),  # whole minutes
    zurich(2026, 12, 21, 9, 30, 15),  # seconds
    zurich(2026, 12, 21, 9, 30, 0, 250000),  # microseconds
    zurich(2026, 12, 21, 9, 30, 15, 250000),  # both
])
def test_an_unchanged_save_changes_nothing_and_emails_no_one(admin_client, starts_at):
    s = a_session_with_a_family(starts_at=starts_at, ends_at=starts_at + timedelta(hours=2))
    # A missing title keeps the form on the page, so its changed_data can be read.
    form = post_back(admin_client, s, title="").context["adminform"].form
    assert form.changed_data == ["title"]
    response = post_back(admin_client, s)
    assert response.status_code == 302 and mail.outbox == []
    with translation.override("en"):
        assert LogEntry.objects.get().get_change_message() == "No fields changed."
    s.refresh_from_db()
    assert s.starts_at == starts_at.replace(microsecond=0)  # Django's admin drops them, as before


def test_a_new_time_still_emails_the_family(admin_client):
    s = a_session_with_a_family(starts_at=zurich(2026, 12, 21, 9, 30, 15), ends_at=zurich(2026, 12, 21, 11, 0))
    response = post_back(admin_client, s, starts_at_1="09:30")  # the seconds removed: another time
    assert response.status_code == 302 and [m.to for m in mail.outbox] == [["anna@example.ch"]]


@pytest.mark.parametrize("start_date, start_time, end_date, end_time", [
    ("2026-12-21", "09:30", "2026-12-21", "11:00"),  # what the native boxes send
    ("21.12.2026", "9:30", "21.12.2026", "11:00:00"),  # German text, from a browser without them
])
def test_iso_and_german_text_both_save(admin_client, start_date, start_time, end_date, end_time):
    s = make_session(starts_at=zurich(2026, 12, 14, 18, 0), ends_at=zurich(2026, 12, 14, 19, 0))
    data = session_post(s, starts_at_0=start_date, starts_at_1=start_time, ends_at_0=end_date, ends_at_1=end_time)
    assert admin_client.post(change_url(s), data, **DE).status_code == 302
    s.refresh_from_db()
    assert (s.starts_at, s.ends_at) == (zurich(2026, 12, 21, 9, 30), zurich(2026, 12, 21, 11, 0))


def test_an_end_before_the_start_still_errors_with_its_message(admin_client):
    s = make_session(starts_at=zurich(2026, 12, 21, 9, 30), ends_at=zurich(2026, 12, 21, 11, 0))
    data = session_post(s, starts_at_0="2026-12-21", starts_at_1="09:30", ends_at_0="2026-12-21", ends_at_1="09:00")
    response = admin_client.post(change_url(s), data, **EN)
    assert response.status_code == 200
    assert "ends_at" in response.context["adminform"].form.errors


def a_source():
    """Last Wednesday's playgroup; its copy is proposed a week on (round 19)."""
    return make_session(title="Playgroup", starts_at=zurich(2026, 12, 9, 9, 30), ends_at=zurich(2026, 12, 9, 11, 0))


@pytest.fixture
def frozen(monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: zurich(2026, 12, 16, 12, 0))


def test_a_copys_dates_come_back_iso_and_in_whole_minutes(frozen, admin_client):
    html = html_of(admin_client, copy_url(a_source()))
    assert shown(html) == {"starts_at_0": "2026-12-23", "starts_at_1": "09:30",
                           "ends_at_0": "2026-12-23", "ends_at_1": "11:00"}
    assert 'step="60"' in box(html, "starts_at_1")


def test_a_copy_of_a_time_with_seconds_keeps_them(frozen, admin_client):
    source = make_session(title="Playgroup", starts_at=zurich(2026, 12, 9, 9, 30, 15),
                          ends_at=zurich(2026, 12, 9, 11, 0))
    html = html_of(admin_client, copy_url(source))
    assert value_of(html, "starts_at_1") == "09:30:15" and 'step="1"' in box(html, "starts_at_1")


def test_a_copy_sent_back_as_shown_has_no_changed_fields(frozen, admin_client):
    source = a_source()
    html = html_of(admin_client, copy_url(source))
    data = session_post(source, title="", picture_focus="middle", **shown(html))
    form = admin_client.post(copy_url(source), data, **EN).context["adminform"].form
    assert form.changed_data == ["title"]
    assert Session.objects.count() == 1
