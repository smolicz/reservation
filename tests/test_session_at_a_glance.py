"""The session page at a glance (round 47).

Rulings 733-742 (§2) and 930-938 (§4) of
docs/superpowers/specs/2026-12-16-session-at-a-glance-design.md; §4 wins.
"""
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import timezone, translation

from signups.models import Category
from tests.factories import make_picture, make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZH = ZoneInfo("Europe/Zurich")
ADD = reverse("admin:signups_session_add")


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


def page(client, url, headers=EN):
    response = client.get(url, **headers)
    assert response.status_code == 200
    return response


def fieldsets(response):
    """[(heading, [field, ...])] as the page's form groups them, the headings in English."""
    with translation.override("en"):
        return [(str(name), list(options["fields"])) for name, options in response.context["adminform"].fieldsets]


# ---- task 1: the fields under headings and the title box (Rulings 934, 937) ----

WHAT = ["title", "description", "place", "map_link", "categories", "new_category", "spotlight"]
WHEN = ["starts_at", "ends_at", "cutoff_hours"]
PLACES = ["max_people", "fee_text", "question"]  # Ruling 1621
UPLOAD = ["picture_upload", "picture_description", "picture_focus"]


def test_an_editor_gets_four_headings_in_order(admin_client):
    s = make_session()
    assert fieldsets(page(admin_client, change_url(s))) == [
        ("What and where", WHAT), ("When", WHEN), ("Places and fee", PLACES), ("Picture", UPLOAD),
    ]


def test_with_a_picture_the_last_group_is_as_before(admin_client):
    s = make_session()
    make_picture(s)
    assert fieldsets(page(admin_client, change_url(s)))[3] == (
        "Picture", ["picture_previews", *UPLOAD, "remove_picture"],
    )


def test_without_the_add_category_permission_there_is_no_new_category_box(client):
    Category.objects.create(name="Toddlers")
    s = make_session()
    editor = staff(client, "view_session", "change_session")
    what = [name for name in WHAT if name != "new_category"]
    assert fieldsets(page(editor, change_url(s))) == [
        ("What and where", what), ("When", WHEN), ("Places and fee", PLACES), ("Picture", UPLOAD),
    ]


def test_a_viewer_gets_the_same_headings_read_only(client):
    s = make_session()
    viewer = staff(client, "view_session", "add_category")  # may add categories, not change the session
    what = [name for name in WHAT if name != "new_category"]
    assert fieldsets(page(viewer, change_url(s))) == [
        ("What and where", what), ("When", WHEN), ("Places and fee", PLACES),
    ]
    make_picture(s)
    assert fieldsets(page(viewer, change_url(s)))[3] == ("Picture", ["picture_previews"])


def test_the_add_page_and_a_copys_add_page_get_the_same_headings(admin_client):
    source = make_session()
    expected = [("What and where", WHAT), ("When", WHEN), ("Places and fee", PLACES), ("Picture", UPLOAD)]
    assert fieldsets(page(admin_client, ADD)) == expected
    assert fieldsets(page(admin_client, copy_url(source))) == expected


def test_the_headings_are_on_the_page_in_order(admin_client):
    html = page(admin_client, change_url(make_session())).content.decode()
    headings = re.findall(r'<h2 id="fieldset-[^"]*-heading" class="fieldset-heading">([^<]*)</h2>', html)
    assert headings == ["What and where", "When", "Places and fee", "Picture"]


@pytest.mark.parametrize("kind", ["saved", "cancelled", "reasoned"])
def test_the_headcount_and_the_calling_off_are_no_longer_form_rows(admin_client, kind):
    extra = {
        "saved": {},
        "cancelled": {"cancelled_at": timezone.now()},
        "reasoned": {"cancelled_at": timezone.now(), "cancel_reason": "Snow"},
    }[kind]
    s = make_session(**extra)
    make_signup(s, adults=2, children=3)
    response = page(admin_client, change_url(s))
    shown = [name for _heading, fields in fieldsets(response) for name in fields]
    html = response.content.decode()
    for row in ("headcount_display", "cancelled_at", "cancel_reason"):
        assert row not in shown, row
        assert f"field-{row}" not in html, row
    assert "2 adults + 3 children = 5" not in html


def test_the_title_box_is_as_wide_as_a_title(admin_client):
    rule = "#id_title{box-sizing:border-box;width:100%;max-width:40rem}"
    for url in (change_url(make_session()), ADD):
        html = page(admin_client, url).content.decode()
        styles = re.findall(r"<style>(.*?)</style>", html[:html.index("</head>")], re.S)
        assert any(rule in style for style in styles), url


# ---- task 2: the card (Rulings 931, 932, 938) ----

from django.db import connection  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from signups import admin as session_admin  # noqa: E402
from signups.admin import SessionAdmin  # noqa: E402
from signups.models import Signup  # noqa: E402
from tests.test_lists_that_fit import listing, people, row_of  # noqa: E402

CONFIRMED, PENDING, WAITING = Signup.Status.CONFIRMED, Signup.Status.PENDING, Signup.Status.WAITING
JOINED = "⁠–⁠"  # the sessions list's time range dash (round 44)
CARD_OPEN = '<section class="module session-glance" aria-labelledby="glance-heading">'


def local(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=ZH)


def sess(starts, hours=2, **kw):
    return make_session(starts_at=starts, ends_at=starts + timedelta(hours=hours), **kw)


def frozen_admin(client, monkeypatch, now):
    """An organiser with every permission, signed in at `now`, which stays the time."""
    monkeypatch.setattr(timezone, "now", lambda: now)
    user = User.objects.create_superuser("boss", password="unused")
    client.force_login(user)
    return client


def card(html) -> str:
    start = html.index(CARD_OPEN)
    return html[start:html.index("</section>", start) + len("</section>")]


def heading(html) -> str:
    found = re.search(r'<h2 id="glance-heading">(.*?)</h2>', card(html), re.S)
    return found.group(1)


def test_the_card_is_only_on_a_saved_sessions_change_page(admin_client):
    s = make_session()
    html = page(admin_client, change_url(s)).content.decode()
    assert html.count(CARD_OPEN) == 1
    assert '<h2 id="glance-heading">' in card(html)
    for url in (ADD, copy_url(s)):
        assert "session-glance" not in page(admin_client, url).content.decode(), url


def test_the_card_is_first_in_the_form_above_the_example_line_and_the_fields(admin_client):
    s = make_session(is_example=True)
    html = page(admin_client, change_url(s)).content.decode()
    form = html.index('<form enctype="multipart/form-data"')
    assert form < html.index(CARD_OPEN) < html.index("This is an example session.")
    assert html.index("This is an example session.") < html.index('class="fieldset-heading"')


def test_a_viewer_sees_the_card_too(client):
    s = make_session()
    viewer = staff(client, "view_session")
    assert CARD_OPEN in page(viewer, change_url(s)).content.decode()


@pytest.mark.parametrize("day, english, german", [
    (14, "Today", "Heute"),
    (15, "Tomorrow", "Morgen"),
])
def test_the_heading_has_the_day_word_the_date_and_the_times(client, monkeypatch, settings, day, english, german):
    settings.TIME_ZONE = "Europe/Zurich"
    organiser = frozen_admin(client, monkeypatch, local(2030, 3, 14, 9, 0))
    s = sess(local(2030, 3, day, 15, 0))
    assert heading(page(organiser, change_url(s), DE).content.decode()) == (
        f"{german}, {day}. März 2030, 15:00{JOINED}17:00"
    )
    assert heading(page(organiser, change_url(s), EN).content.decode()) == (
        f"{english}, March {day}, 2030, 15:00{JOINED}17:00"
    )


def test_a_session_under_way_says_so(client, monkeypatch, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    organiser = frozen_admin(client, monkeypatch, local(2030, 3, 14, 15, 30))
    s = sess(local(2030, 3, 14, 15, 0))
    assert heading(page(organiser, change_url(s), DE).content.decode()) == f"Läuft gerade, 14. März 2030, 15:00{JOINED}17:00"


def test_without_a_day_word_the_heading_begins_with_the_weekday(client, monkeypatch, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    organiser = frozen_admin(client, monkeypatch, local(2030, 3, 14, 9, 0))
    s = sess(local(2030, 3, 16, 10, 0), hours=3)
    assert heading(page(organiser, change_url(s), DE).content.decode()) == f"Sa, 16. März 2030, 10:00{JOINED}13:00"
    assert heading(page(organiser, change_url(s), EN).content.decode()) == f"Sat, March 16, 2030, 10:00{JOINED}13:00"


def test_the_card_names_the_place(admin_client):
    s = make_session(place="Raum 1")
    assert '<p class="gl-place">Raum 1</p>' in card(page(admin_client, change_url(s)).content.decode())


@pytest.mark.parametrize("max_people", [20, None])
def test_the_places_are_the_sessions_lists_cell(admin_client, max_people):
    s = make_session(title="Basteln", max_people=max_people)
    make_signup(s, adults=2, children=3)
    make_signup(s, adults=1, children=0, status=PENDING)
    make_signup(s, adults=1, children=1, status=WAITING)
    cell = row_of(listing(admin_client), s)["places_column"]
    assert f'<p class="gl-places">{cell}</p>' in card(page(admin_client, change_url(s)).content.decode())


def test_the_card_costs_one_query(admin_client, monkeypatch):
    s = make_session(max_people=10)
    make_signup(s)
    url = change_url(s)
    page(admin_client, url)  # what the first request caches

    def queries():
        with CaptureQueriesContext(connection) as captured:
            html = page(admin_client, url).content.decode()
        return len(captured), html

    calls = []
    real = session_admin.with_numbers
    monkeypatch.setattr(session_admin, "with_numbers", lambda queryset: calls.append(queryset) or real(queryset))
    with_card, html = queries()
    assert CARD_OPEN in html and len(calls) == 1
    monkeypatch.setattr(SessionAdmin, "_glance", lambda self, session: None)
    without_card, html = queries()
    assert CARD_OPEN not in html and len(calls) == 1
    assert with_card == without_card + 1


def test_an_open_session(admin_client):
    s = make_session(max_people=20)
    make_signup(s, adults=2, children=3)
    html = card(page(admin_client, change_url(s)).content.decode())
    assert "gl-badge" not in heading(page(admin_client, change_url(s)).content.decode())
    assert '5 of 20 places taken <span class="cu-bar" aria-hidden="true"><span style="width:25%"></span></span>' in html
    assert f'<span class="gl-sub">{people("2 adults", "3 children")}</span>' in html
    assert "errornote" not in html


def test_a_full_session_with_a_waiting_list(admin_client):
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=2)
    make_signup(s, adults=1, children=1, status=WAITING)
    make_signup(s, adults=1, children=0, status=WAITING)
    html = card(page(admin_client, change_url(s)).content.decode())
    # The waiting list's violet bar (Ruling 4505).
    assert ('4 of 4 places taken <span class="cu-bar gl-full" aria-hidden="true"><span style="width:100%"></span></span>'
            in html)
    assert '<span class="gl-sub">2 on the waiting list</span>' in html


@pytest.mark.parametrize("reason", ["Snow on the paths.", ""])
def test_a_called_off_session_says_when_and_why_with_no_numbers(admin_client, settings, reason):
    settings.TIME_ZONE = "Europe/Zurich"
    s = make_session(max_people=20, cancelled_at=local(2030, 3, 10, 23, 30), cancel_reason=reason)
    make_signup(s)
    html = card(page(admin_client, change_url(s)).content.decode())
    if reason:
        assert '<p class="errornote">Called off on March 10, 2030<br>Reason: Snow on the paths.</p>' in html
    else:
        assert '<p class="errornote">Called off on March 10, 2030</p>' in html
        assert "Reason:" not in html
    assert "cu-bar" not in html and "gl-places" not in html and "places taken" not in html
    german = card(page(admin_client, change_url(s), DE).content.decode())
    assert "10. März 2030" in german


def test_the_date_called_off_is_the_clubs_local_date(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = make_session(cancelled_at=datetime(2030, 3, 10, 23, 30, tzinfo=ZoneInfo("UTC")))  # 00:30 in Zurich
    assert "Called off on March 11, 2030" in card(page(admin_client, change_url(s)).content.decode())


def test_an_example_has_its_badge(admin_client):
    s = make_session(is_example=True)
    assert heading(page(admin_client, change_url(s)).content.decode()).endswith(
        f'{JOINED}{timezone.localtime(s.ends_at):%H:%M} <span class="gl-badge">Example</span>'
    )


def test_a_session_that_has_taken_place_has_its_badge_and_keeps_its_numbers(admin_client):
    s = sess(timezone.now() - timedelta(hours=3), is_example=True, max_people=10)
    make_signup(s)
    html = page(admin_client, change_url(s)).content.decode()
    assert heading(html).endswith(
        ' <span class="gl-badge">Example</span> <span class="gl-badge">Has taken place</span>'
    )
    assert "2 of 10 places taken" in card(html)


def test_a_called_off_session_never_has_taken_place(admin_client):
    s = sess(timezone.now() - timedelta(hours=3), cancelled_at=timezone.now() - timedelta(days=1))
    assert "Has taken place" not in card(page(admin_client, change_url(s)).content.decode())


def test_the_card_escapes_what_was_typed(admin_client):
    s = make_session(title="<b>Bold</b> & co", place="<b>Hall</b>", cancelled_at=timezone.now(),
                     cancel_reason="<i>Snow</i> & ice")
    html = card(page(admin_client, change_url(s)).content.decode())
    assert '<p class="gl-place">&lt;b&gt;Hall&lt;/b&gt;</p>' in html
    assert "Reason: &lt;i&gt;Snow&lt;/i&gt; &amp; ice</p>" in html
    assert "<b>" not in html and "<i>" not in html


def test_after_a_failed_save_the_card_shows_the_saved_session(admin_client):
    from tests.test_admin import session_post

    s = make_session(place="Hall A")
    response = admin_client.post(change_url(s), session_post(s, place="Hall B", title=""), **EN)
    assert response.status_code == 200  # the empty title is refused
    assert '<p class="gl-place">Hall A</p>' in card(response.content.decode())


# ---- task 3: the jobs bar and the sheet (Rulings 930, 933, 936) ----

from pathlib import Path  # noqa: E402

from django.templatetags.static import static  # noqa: E402

from tests.test_lists_that_fit import block, declarations  # noqa: E402

GLANCE = Path(__file__).resolve().parent.parent / "signups/static/signups/admin-glance.css"


def urls(s):
    return {
        "note": reverse("admin:signups_session_note", args=[s.pk]),
        "share": "#share-heading",
        "poster": reverse("admin:signups_session_poster", args=[s.pk]),
        "attendance": reverse("admin:signups_session_attendance", args=[s.pk]),
    }


def jobs(html):
    """The bar's links, in order: [(href, text)]."""
    found = re.search(r'<div class="gl-jobs">(.*?)</div>', card(html), re.S)
    assert found, "no jobs bar"
    links = re.findall(r'<a href="([^"]*)">([^<]*)</a>', found.group(1))
    assert len(links) == found.group(1).count("<a "), "every job is a plain link"
    return links


@pytest.mark.parametrize("starts, today", [
    (local(2030, 3, 14, 18, 0), True),  # tonight
    (local(2030, 3, 14, 8, 30), True),  # under way
    (local(2030, 3, 15, 8, 0), False),  # tomorrow
    (local(2030, 3, 20, 8, 0), False),  # another day
    (local(2030, 3, 14, 6, 0), False),  # over
])
def test_at_the_door_is_today_or_under_way(settings, starts, today):
    from signups.daywords import at_the_door

    settings.TIME_ZONE = "Europe/Zurich"
    assert at_the_door(sess(starts), local(2030, 3, 14, 9, 0)) is today
    called_off = sess(starts, cancelled_at=local(2030, 3, 1, 9, 0))
    assert at_the_door(called_off, local(2030, 3, 14, 9, 0)) is False


def test_coming_up_and_the_card_ask_the_same_function():
    from signups import daywords
    from signups.templatetags import organiser

    assert organiser.at_the_door is daywords.at_the_door


def test_an_open_session_has_four_jobs(admin_client):
    s = make_session()
    to = urls(s)
    assert jobs(page(admin_client, change_url(s)).content.decode()) == [
        (to["note"], "Write to the families"), (to["share"], "Share"), (to["poster"], "Poster"),
        (to["attendance"], "Attendance list"),
    ]


def test_the_jobs_in_german(admin_client):
    s = make_session()
    assert [text for _href, text in jobs(page(admin_client, change_url(s), DE).content.decode())] == [
        "Den Familien schreiben", "Teilen", "Plakat", "Anwesenheitsliste",
    ]


@pytest.mark.parametrize("now, english, german", [
    (local(2030, 3, 14, 9, 0), "Record attendance", "Anwesenheit erfassen"),  # today, later
    (local(2030, 3, 14, 15, 30), "Record attendance", "Anwesenheit erfassen"),  # under way
    (local(2030, 3, 13, 9, 0), "Attendance list", "Anwesenheitsliste"),  # tomorrow
])
def test_the_attendance_job_on_the_day(client, monkeypatch, settings, now, english, german):
    settings.TIME_ZONE = "Europe/Zurich"
    organiser = frozen_admin(client, monkeypatch, now)
    s = sess(local(2030, 3, 14, 15, 0))
    to = urls(s)
    assert jobs(page(organiser, change_url(s)).content.decode()) == [
        (to["note"], "Write to the families"), (to["share"], "Share"), (to["poster"], "Poster"),
        (to["attendance"], english),
    ]
    assert jobs(page(organiser, change_url(s), DE).content.decode())[-1] == (to["attendance"], german)


def test_a_called_off_session_keeps_its_door_notice_and_the_list(admin_client):
    s = make_session(cancelled_at=timezone.now())
    to = urls(s)
    assert jobs(page(admin_client, change_url(s)).content.decode()) == [
        (to["poster"], "Poster"), (to["attendance"], "Attendance list"),
    ]


def test_a_session_that_has_taken_place_keeps_only_the_list(admin_client):
    s = sess(timezone.now() - timedelta(hours=3))
    to = urls(s)
    assert jobs(page(admin_client, change_url(s)).content.decode()) == [(to["attendance"], "Attendance list")]


def test_a_viewer_may_not_write_to_the_families(client):
    s = make_session()
    to = urls(s)
    viewer = staff(client, "view_session")
    assert jobs(page(viewer, change_url(s)).content.decode()) == [
        (to["share"], "Share"), (to["poster"], "Poster"), (to["attendance"], "Attendance list"),
    ]


def test_the_bar_is_no_list_of_object_tools(admin_client):
    html = card(page(admin_client, change_url(make_session())).content.decode())
    assert "object-tools" not in html and "<ul" not in html


def sheet() -> str:
    return GLANCE.read_text(encoding="utf-8")


def test_the_jobs_wrap_and_are_big_enough_to_tap():
    css = sheet()
    bar = declarations(css, ".gl-jobs")
    assert "display:flex" in bar and "flex-wrap:wrap" in bar and "gap:" in bar
    job = declarations(css, ".gl-jobs a")
    assert "min-height:44px" in job and "var(--button-bg)" in job and "color:var(--link-fg)" in job


def test_the_first_job_is_the_filled_main_action():
    css = sheet()
    first = declarations(css, ".gl-jobs a:first-child")
    assert "background:var(--button-bg)" in first and "color:var(--button-fg)" in first
    assert re.search(r"\.gl-jobs a:first-child:(?:is\()?[^{]*hover[^{]*\{[^}]*var\(--button-hover-bg\)", css)


def test_the_card_uses_the_admins_own_colours():
    css = sheet()
    card_rule = declarations(css, ".session-glance")
    assert "var(--hairline-color)" in card_rule or "var(--darkened-bg)" in card_rule
    assert "#" not in "".join(declarations(css, rule) for rule in (".session-glance", ".gl-jobs a",
                                                                   ".gl-jobs a:first-child"))
    assert ".session-glance" not in block(css, "@media (prefers-color-scheme:dark)")  # one set for both themes


def test_the_change_page_links_the_sheet_once_before_its_own_style(admin_client):
    link = f'<link rel="stylesheet" href="{static("signups/admin-glance.css")}">'
    html = page(admin_client, change_url(make_session())).content.decode()
    head = html[:html.index("</head>")]
    assert head.count(link) == 1
    assert head.index(static("admin/css/forms.css")) < head.index(link) < head.index("#id_title{")


# ---- task 4: the notes heading (Ruling 935) ----

def notes_panel(html) -> str:
    start = html.index('<section class="module aligned notes-panel"')
    return html[start:html.index("</section>", start)]


def test_the_notes_panel_is_named_for_the_families(admin_client):
    s = make_session()
    panel = notes_panel(page(admin_client, change_url(s)).content.decode())
    assert '<h2 id="notes-heading">Notes to the families</h2>' in panel
    assert "Notes sent" not in panel


def test_the_write_link_is_still_the_panels_first_line(admin_client):
    s = make_session()
    panel = notes_panel(page(admin_client, change_url(s)).content.decode())
    after_heading = panel.split("</h2>", 1)[1].lstrip()
    note = reverse("admin:signups_session_note", args=[s.pk])
    assert after_heading.startswith(
        f'<div class="form-row notes-actions"><a class="button" href="{note}">Write to the families</a></div>'
    )
