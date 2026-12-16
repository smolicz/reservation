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


# ---- task 2: the end's group, the live region and the time-zone line (Rulings 786, 950, 955, 958) ----

MOVED = "The end is now on {date}."
SET = "End: {date}, {time}"
FIRST = "Enter the start first."


def when_box(html) -> str:
    start = html.index('<div class="when-box">')
    return html[start:html.index("<!-- end of the when box -->", start)]


@pytest.mark.parametrize("url", ["add", "copy", "change"])
def test_the_ends_box_has_the_durations_then_the_live_region(admin_client, url):
    s = make_session()
    html = html_of(admin_client, {"add": ADD, "copy": copy_url(s), "change": change_url(s)}[url])
    assert html.count('<div class="when-box">') == 1
    end = when_box(html)
    assert end.index('<p class="datetime">') < end.index('name="ends_at_0"') < end.index('name="ends_at_1"') \
        < end.index('<div class="durations"') < end.index('<p class="dates-said"')
    assert "starts_at" not in end and html.index('name="starts_at_1"') < html.index('<div class="when-box">')
    group = re.search(r'<div class="durations"[^>]*>', end).group(0)
    assert 'role="group" aria-labelledby="id_ends_at_duration_label"' in group
    assert group.endswith(" hidden>")  # until the script shows it
    assert '<span id="id_ends_at_duration_label">Duration:</span>' in end
    buttons = re.findall(r'<button type="button" class="button" data-minutes="(\d+)">([^<]*)</button>', end)
    assert buttons == [("60", "1 h"), ("90", "1½ h"), ("120", "2 h"), ("180", "3 h")]
    assert "aria-describedby" not in end
    assert '<p class="dates-said" role="status" aria-live="polite"></p>' in end  # always there, empty


def test_the_group_carries_the_three_sentences_in_english(admin_client):
    html = html_of(admin_client, change_url(make_session()))
    group = re.search(r'<div class="durations"[^>]*>', when_box(html)).group(0)
    data = {key: unescape(value) for key, value in re.findall(r'data-(moved|set|first)="([^"]*)"', group)}
    assert data == {"moved": MOVED, "set": SET, "first": FIRST}


def test_the_sentences_are_escaped_in_their_attributes():
    from signups.admin import NativeSplitDateTimeEnd

    with translation.override("en"):
        html = NativeSplitDateTimeEnd().render("ends_at", None, {"id": "id_ends_at"})
    assert 'data-set="End: {date}, {time}"' in html
    with translation.override("en"), pytest.MonkeyPatch.context() as patch:
        patch.setattr("signups.admin.DURATION_WORDS", {"set": 'Ende: "{date}" <b>'})
        html = NativeSplitDateTimeEnd().render("ends_at", None, {"id": "id_ends_at"})
    assert 'data-set="Ende: &quot;{date}&quot; &lt;b&gt;"' in html


def description_of(html) -> str:
    when = html.index('class="fieldset-heading">When</h2>')
    found = re.search(r'\s*<div class="description">(.*?)</div>', html[html.index("</h2>", when) + 5:])
    assert found and found.start() == 0, "the description is right under the heading"
    return found.group(1)


@pytest.mark.parametrize("url", ["add", "copy", "change"])
def test_the_when_heading_says_whose_time_it_is(admin_client, url):
    s = make_session()
    html = html_of(admin_client, {"add": ADD, "copy": copy_url(s), "change": change_url(s)}[url])
    assert description_of(html) == "All times are local time in Zurich."
    assert html.count('<div class="description">') == 1  # under «When» only


def test_a_viewer_gets_the_line_but_no_durations(client):
    s = make_session()
    html = html_of(staff(client, "view_session"), change_url(s))
    assert description_of(html) == "All times are local time in Zurich."
    assert "durations" not in html and "dates-said" not in html and "when-box" not in html


def test_the_place_is_a_name_for_the_clubs_own_zone_and_the_zones_last_part_otherwise(admin_client, settings):
    from signups.admin import zone_place

    with translation.override("en"):
        assert str(zone_place("Europe/Zurich")) == "Zurich"
        assert zone_place("America/New_York") == "New York"
        assert zone_place("America/Argentina/Buenos_Aires") == "Buenos Aires"
        assert zone_place("UTC") == "UTC"
    settings.TIME_ZONE = "America/New_York"
    html = html_of(admin_client, change_url(make_session()))
    assert description_of(html) == "All times are local time in New York."


def test_the_clubs_own_place_is_translated_with_the_time_zone_context():
    from pathlib import Path

    source = (Path(__file__).resolve().parent.parent / "signups/admin.py").read_text(encoding="utf-8")
    assert '"Europe/Zurich": pgettext_lazy("time zone", "Zurich")' in source


def test_the_description_escapes(admin_client, monkeypatch):
    from signups import admin as session_admin

    monkeypatch.setitem(session_admin.ZONE_PLACES, "Europe/Zurich", "<b>Zurich</b> & co")
    html = html_of(admin_client, change_url(make_session()))
    assert description_of(html) == "All times are local time in &lt;b&gt;Zurich&lt;/b&gt; &amp; co."


# ---- task 3: the script (Rulings 787-792, 951, 952, 957) ----

import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

from tests.factories import make_picture  # noqa: E402

SCRIPT = Path(__file__).resolve().parent.parent / "signups/static/signups/admin-dates.js"
TAG = '<script src="/static/signups/admin-dates.js" defer></script>'
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")


def test_the_script_is_small_and_stands_alone():
    assert 0 < len(SCRIPT.read_bytes()) <= 2800  # Ruling 791
    text = SCRIPT.read_text(encoding="utf-8")
    assert "django.jQuery" not in text and "import " not in text and "require(" not in text


def test_every_event_it_sends_bubbles_and_only_from_the_end_boxes():
    """Round 45's note listens on the document (Rulings 788, 952)."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.count("dispatchEvent(") == 1 and "{bubbles: true}" in text
    assert "id_starts_at_0" in text and "id_ends_at_0" in text and "id_ends_at_1" in text
    assert "innerHTML" not in text and "textContent" in text


def test_the_script_holds_no_words_of_its_own():
    """Its sentences come from the page (Ruling 786). Every string is a name (an id, a class, an
    event, an option) or a placeholder, or holds no letter; no single-quoted or template strings."""
    text = SCRIPT.read_text(encoding="utf-8")
    code = "\n".join(line.split("//")[0] for line in text.splitlines())
    assert "'" not in code and "`" not in code
    found = re.findall(r'"((?:[^"\\]|\\.)*)"', code)
    assert found
    for literal in found:
        assert re.fullmatch(r"[.#]?[A-Za-z][\w-]*|\{(date|time)\}", literal) \
            or not re.search(r"[A-Za-z]", literal), literal
    for key in ("moved", "set", "first"):
        assert f"words.{key}" in text, key


def head_of(html) -> str:
    return html[:html.index("</head>")]


@pytest.mark.parametrize("url", ["add", "copy", "change"])
def test_the_tag_is_on_every_page_with_an_editable_end_after_the_other_scripts(admin_client, url):
    s = make_signup(make_session(), email="anna@example.ch").session  # the change page has its note
    make_picture(s)  # and its picture script
    html = html_of(admin_client, {"add": ADD, "copy": copy_url(s), "change": change_url(s)}[url])
    assert html.count(TAG) == 1 and TAG in head_of(html)
    scripts = re.findall(r'<script src="([^"]*)"', head_of(html))
    assert scripts[-1] == "/static/signups/admin-dates.js", scripts
    if url == "change":
        assert "/static/signups/admin-change-note.js" in scripts and "/static/signups/admin-picture.js" in scripts


def test_the_tag_is_not_there_for_a_viewer_or_on_the_list(admin_client, client):
    s = make_session()
    assert "admin-dates.js" not in html_of(admin_client, CHANGELIST)
    viewer = staff(client, "view_session")
    assert "admin-dates.js" not in html_of(viewer, change_url(s))


def test_a_cancelled_sessions_page_still_edits_its_dates_and_has_the_script(admin_client):
    s = make_session(cancelled_at=timezone.now())
    assert html_of(admin_client, change_url(s)).count(TAG) == 1


# The script in node, on a stand-in for the few parts of the page it touches. Each event sets a
# box's value, then calls what the script listens for; a click on the group names the minutes.
# The events come one straight after the other; a "pause" (and the end) lets waiting timers run.
DATES_PAGE = r"""
const [lang, values, events] = process.argv.slice(2).map(JSON.parse);
const listeners = {}, sent = [], said = [], timers = [];
global.setTimeout = (fn, ms) => timers.push(ms === 500 ? fn : () => { throw new Error("delay " + ms); });
global.clearTimeout = id => { if (id) timers[id - 1] = null; };
const pause = () => timers.splice(0).forEach(fn => fn && fn());
const on = name => (type, fn) => (listeners[name + type] = listeners[name + type] || []).push(fn);
const boxes = {};
for (const id of ["id_starts_at_0", "id_starts_at_1", "id_ends_at_0", "id_ends_at_1"]) {
  boxes[id] = { id, value: values[id] || "", addEventListener: on(id),
                dispatchEvent: e => sent.push([id, e.type, e.bubbles]) };
}
const words = { moved: "Moved to {date}.", set: "End: {date}, {time}", first: "Start first." };
const group = { hidden: true, dataset: words, addEventListener: on("group") };
const region = { set textContent(text) { said.push(text); }, get textContent() { return said.at(-1) || ""; } };
global.document = {
  documentElement: { lang },
  querySelector: selector => ({ ".durations": group, ".dates-said": region })[selector] || null,
  getElementById: id => boxes[id] || null,
};
require(process.argv[1]);
for (const [type, target, value] of events) {
  if (type === "pause") {
    pause();
  } else if (target === "group") {
    (listeners.groupclick || []).forEach(fn => fn({ type, target: { dataset: value ? { minutes: value } : {} } }));
  } else {
    boxes[target].value = value;
    (listeners[target + type] || []).forEach(fn => fn({ type, target: boxes[target] }));
  }
}
pause();
const shown = Object.fromEntries(Object.values(boxes).map(box => [box.id.slice(3), box.value]));
console.log(JSON.stringify({ hidden: group.hidden, boxes: shown, said, sent }));
"""


def dates_in_node(start, end, events=(), lang="de", zone="Europe/Zurich"):
    """The page after the script ran and the events were played: start and end are (date, time)."""
    values = dict(zip(("id_starts_at_0", "id_starts_at_1", "id_ends_at_0", "id_ends_at_1"), (*start, *end)))
    out = subprocess.run(
        ["node", "-e", DATES_PAGE, str(SCRIPT), json.dumps(lang), json.dumps(values),
         json.dumps([list(event) for event in events])],
        capture_output=True, text=True, check=True, timeout=30, env={**os.environ, "TZ": zone},
    )
    return json.loads(out.stdout)


def typed(*dates):
    """A start date as a date box sends it: `input` for each value, then `change` for the last."""
    return [("input", "id_starts_at_0", date) for date in dates] + [("change", "id_starts_at_0", dates[-1])]


def ends(page):
    return page["boxes"]["ends_at_0"], page["boxes"]["ends_at_1"]


SENT_DATE = [["id_ends_at_0", "input", True], ["id_ends_at_0", "change", True]]
SENT_BOTH = SENT_DATE + [["id_ends_at_1", "input", True], ["id_ends_at_1", "change", True]]


@needs_node
def test_the_script_shows_the_durations_and_says_nothing_until_asked():
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"))
    assert not page["hidden"] and page["said"] == [] and page["sent"] == []


@needs_node
def test_a_same_day_end_follows_the_start_and_says_so():
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"), typed("2026-12-22"))
    assert ends(page) == ("2026-12-22", "11:00")  # never the time
    assert page["said"] == ["Moved to 22. Dezember 2026."] and page["sent"] == SENT_DATE


@needs_node
def test_the_live_region_speaks_the_pages_language():
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"), typed("2027-01-06"), lang="en")
    assert page["said"] == ["Moved to January 6, 2027."]


@needs_node
def test_an_end_on_another_day_stays_and_nothing_is_said():
    page = dates_in_node(("2026-12-21", "17:00"), ("2026-12-23", "15:00"), typed("2026-12-22"))
    assert ends(page) == ("2026-12-23", "15:00") and page["said"] == [] and page["sent"] == []


@needs_node
def test_an_empty_end_follows_the_first_start():
    page = dates_in_node(("", ""), ("", ""), typed("2026-12-21"))
    assert ends(page) == ("2026-12-21", "") and page["said"] == ["Moved to 21. Dezember 2026."]


@needs_node
def test_the_end_follows_by_the_last_value_while_a_day_is_typed_and_only_the_last_is_said():
    """Ruling 787: «2», then «25»: each a valid date, and the end follows both. The live region
    waits until the typing pauses, so a screen reader says the end once."""
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"), typed("2026-12-02", "2026-12-25"))
    assert ends(page)[0] == "2026-12-25"
    assert page["said"] == ["Moved to 25. Dezember 2026."]
    assert page["sent"] == SENT_DATE * 2


@needs_node
def test_after_a_pause_each_change_is_said():
    events = [*typed("2026-12-22"), ("pause", None, None), ("click", "group", "60"), ("click", "group", "90")]
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"), events)
    assert page["said"] == ["Moved to 22. Dezember 2026.", "End: 22. Dezember 2026, 11:00"]


@needs_node
def test_a_year_being_typed_is_not_yet_a_date():
    """A date box holds 0002, 0020 and 0202 on the way to 2027: never said, never followed."""
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"),
                         typed("0002-12-21", "0020-12-21", "0202-12-21", "2027-12-21"))
    assert ends(page)[0] == "2027-12-21"
    assert page["said"] == ["Moved to 21. Dezember 2027."] and page["sent"] == SENT_DATE


@needs_node
def test_an_emptied_start_changes_nothing_and_the_end_still_follows_after():
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"), typed("") + typed("2026-12-28"))
    assert ends(page)[0] == "2026-12-28" and page["sent"] == SENT_DATE


@needs_node
@pytest.mark.parametrize("start, minutes, end, said", [
    (("2026-12-21", "09:30"), "60", ("2026-12-21", "10:30"), "End: 21. Dezember 2026, 10:30"),
    (("2026-12-21", "09:30"), "90", ("2026-12-21", "11:00"), "End: 21. Dezember 2026, 11:00"),
    (("2026-12-21", "23:00"), "120", ("2026-12-22", "01:00"), "End: 22. Dezember 2026, 01:00"),
    (("2026-12-31", "22:15"), "180", ("2027-01-01", "01:15"), "End: 1. Januar 2027, 01:15"),
    (("2026-12-21", "09:30:15"), "60", ("2026-12-21", "10:30"), "End: 21. Dezember 2026, 10:30"),
])
def test_a_duration_sets_the_end_from_the_start(start, minutes, end, said):
    page = dates_in_node(start, ("2026-12-29", "12:00:30"), [("click", "group", minutes)])
    assert ends(page) == end and page["said"] == [said] and page["sent"] == SENT_BOTH


@needs_node
@pytest.mark.parametrize("zone, day", [("Europe/Zurich", "2026-10-25"), ("America/New_York", "2026-11-01"),
                                       ("Europe/Zurich", "2026-03-29"), ("Pacific/Auckland", "2026-04-05")])
def test_a_duration_counts_on_the_clock_whatever_the_devices_zone_and_its_clock_change(zone, day):
    """Ruling 790: «3 h» from 01:30 is 04:30 on the clock, on any device, on a clock-change night."""
    page = dates_in_node((day, "01:30"), (day, "02:00"), [("click", "group", "180")], zone=zone)
    assert ends(page) == (day, "04:30")


@needs_node
@pytest.mark.parametrize("start", [("", "09:30"), ("2026-12-21", ""), ("0002-12-21", "09:30")])
def test_a_duration_without_a_whole_start_asks_for_it_and_changes_nothing(start):
    page = dates_in_node(start, ("2026-12-21", "11:00"), [("click", "group", "60")])
    assert ends(page) == ("2026-12-21", "11:00") and page["said"] == ["Start first."] and page["sent"] == []


@needs_node
def test_a_click_beside_the_buttons_does_nothing():
    page = dates_in_node(("2026-12-21", "09:30"), ("2026-12-21", "11:00"), [("click", "group", None)])
    assert ends(page) == ("2026-12-21", "11:00") and page["said"] == [] and page["sent"] == []


@needs_node
def test_without_its_parts_the_script_leaves_the_page_alone():
    out = subprocess.run(
        ["node", "-e", "global.document = {querySelector: () => null, getElementById: () => null};"
                       "require(process.argv[1]); console.log('ok')", str(SCRIPT)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    assert out.stdout.strip() == "ok"


# ---- task 4: the style (Rulings 793, 959) ----

def page_styles(html) -> str:
    return "\n".join(re.findall(r"<style>(.*?)</style>", head_of(html), re.S))


def rule(css, selector) -> str:
    found = re.search(rf"(?:^|\n){re.escape(selector)}\{{([^}}]*)\}}", css)
    assert found, selector
    return found.group(1)


@pytest.mark.parametrize("url", ["add", "copy", "change"])
def test_the_boxes_have_djangos_text_box_look_at_44_px(admin_client, url):
    s = make_session()
    css = page_styles(html_of(admin_client, {"add": ADD, "copy": copy_url(s), "change": change_url(s)}[url]))
    both = rule(css, ".datetime input[type=date],.datetime input[type=time]").split(";")
    for declaration in ("border:1px solid var(--border-color)", "background:var(--body-bg)", "color:var(--body-fg)",
                        "border-radius:4px", "padding:5px 6px", "min-height:44px", "box-sizing:border-box",
                        "max-width:100%"):
        assert declaration in both, declaration
    assert rule(css, ".datetime input[type=date]") == "width:11rem"
    # At least 8.5rem; wider where the browser needs it for seconds and «PM» beside its clock.
    assert rule(css, ".datetime input[type=time]") == "width:auto;min-width:8.5rem"
    assert "font-size:1rem" in css[css.index("@media (max-width:1024px)"):]  # as Django's boxes on a phone


def test_the_durations_have_the_admins_button_look_at_44_px_and_stay_hidden_until_shown(admin_client):
    css = page_styles(html_of(admin_client, change_url(make_session())))
    assert rule(css, ".durations[hidden]") == "display:none!important"
    assert "display:flex" in rule(css, ".durations") and "flex-wrap:wrap" in rule(css, ".durations")
    assert "min-height:44px" in rule(css, ".durations .button")
    assert "color:var(--body-quiet-color)" in rule(css, ".dates-said")
    assert "outline" not in css[css.index(".datetime input"):]  # focus keeps the admin's own outline


def test_a_viewers_page_has_no_date_rules(client):
    css = page_styles(html_of(staff(client, "view_session"), change_url(make_session())))
    assert ".durations" not in css and "input[type=date]" not in css
