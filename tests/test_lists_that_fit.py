"""Lists that fit: the organiser's sessions and sign-ups lists (round 48).

Rulings 743-754 (§2) and 766-781 (§4) of docs/superpowers/specs/2026-12-16-lists-that-fit-design.md.
"""
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.db.models import QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone, translation

from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZH = ZoneInfo("Europe/Zurich")
CONFIRMED, PENDING, WAITING, CANCELLED = (
    Signup.Status.CONFIRMED, Signup.Status.PENDING, Signup.Status.WAITING, Signup.Status.CANCELLED,
)


def at(days):
    return (timezone.now() + timedelta(days=days)).replace(microsecond=0)


def local(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=ZH)


def every_status(**overrides):
    """One session with a sign-up in each status: 3 adults and 3 children confirmed."""
    s = make_session(**{"title": "Mixed", "max_people": 20, **overrides})
    make_signup(s, adults=2, children=3)
    make_signup(s, adults=1, children=0)
    make_signup(s, adults=1, children=1, status=PENDING)
    make_signup(s, adults=2, children=2, status=WAITING)
    make_signup(s, adults=1, children=4, status=WAITING)
    make_signup(s, adults=5, children=5, status=CANCELLED, cancelled_at=timezone.now())
    return s


# ---- task 1: the shared numbers and the day label (Rulings 744, 773, 775) ----

def test_with_numbers_counts_each_status():
    from signups.organiser import with_numbers

    mixed = every_status()
    empty = make_session(title="Empty")
    rows = {s.pk: s for s in with_numbers(Session.objects.all())}
    got = rows[mixed.pk]
    assert (got.taken, got.adults, got.children, got.pending, got.waiting) == (6, 3, 3, 1, 2)
    got = rows[empty.pk]
    assert (got.taken, got.adults, got.children, got.pending, got.waiting) == (0, 0, 0, 0, 0)
    assert mixed.headcount() == (3, 3)  # the change form's own count agrees


def test_with_numbers_returns_the_queryset_and_costs_one_query():
    from signups.organiser import with_numbers

    every_status()
    every_status(title="Second")
    make_session(title="Third")
    numbers = with_numbers(Session.objects.filter(cancelled_at__isnull=True))
    assert isinstance(numbers, QuerySet)
    with CaptureQueriesContext(connection) as queries:
        assert len(list(numbers)) == 3
    assert len(queries) == 1


@pytest.mark.parametrize("taken, max_people, percent", [
    (0, None, 0),  # no limit
    (7, None, 0),
    (0, 20, 0),
    (13, 20, 65),
    (1, 3, 33),  # rounded down
    (20, 20, 100),
    (6, 4, 100),  # overbooked: never more than full
])
def test_fill_percent(taken, max_people, percent):
    from signups.organiser import fill_percent

    assert fill_percent(SimpleNamespace(taken=taken, max_people=max_people)) == percent


def test_coming_up_keeps_its_numbers_and_its_one_query():
    """The same taken, pending, waiting and percent as before, on the same fixture (Ruling 775)."""
    from signups.templatetags.organiser import coming_up

    boss = User.objects.create_superuser("boss", password="unused")
    every_status()
    full = make_session(title="Full", max_people=4, starts_at=at(8))
    make_signup(full, adults=3, children=3)
    make_signup(full, adults=1, children=0, status=WAITING)
    unlimited = make_session(title="Unlimited", max_people=None, starts_at=at(9))
    make_signup(unlimited, adults=2, children=1)
    make_session(title="Called off", cancelled_at=timezone.now(), starts_at=at(2))
    with CaptureQueriesContext(connection) as queries:
        rows = coming_up(boss)
    assert len(queries) == 1
    assert [(s.title, s.taken, s.pending, s.waiting, s.percent) for s in rows] == [
        ("Mixed", 6, 1, 2, 30), ("Full", 6, 0, 1, 100), ("Unlimited", 3, 0, 0, 0),
    ]
    assert [(s.adults, s.children) for s in rows] == [(3, 3), (3, 3), (2, 1)]  # the shared annotation


def test_coming_up_slices_after_the_annotation():
    from signups.templatetags.organiser import coming_up

    boss = User.objects.create_superuser("boss", password="unused")
    for day in range(1, 5):
        make_signup(make_session(title=f"Day {day}", starts_at=at(day)))
    with CaptureQueriesContext(connection) as queries:
        rows = coming_up(boss, limit=2)
    assert [s.title for s in rows] == ["Day 1", "Day 2"]
    assert len(queries) == 1 and "LIMIT 2" in queries[0]["sql"]


def sess(starts, hours=2, **kw):
    return make_session(starts_at=starts, ends_at=starts + timedelta(hours=hours), **kw)


@pytest.mark.parametrize("starts, english, german", [
    (local(2026, 12, 16, 8, 30), "Happening now", "Läuft gerade"),
    (local(2026, 12, 16, 18, 0), "Today", "Heute"),
    (local(2026, 12, 17, 18, 0), "Tomorrow", "Morgen"),
    (local(2026, 12, 18, 18, 0), "", ""),
])
def test_day_label(starts, english, german):
    from signups.daywords import day_label

    now = local(2026, 12, 16, 9, 0)
    session = sess(starts)
    with translation.override("en"):
        assert day_label(session, now) == english
    with translation.override("de"):
        assert day_label(session, now) == german


def test_day_label_is_empty_for_a_cancelled_or_ended_session():
    from signups.daywords import day_label

    now = local(2026, 12, 16, 9, 0)
    with translation.override("en"):
        assert day_label(sess(local(2026, 12, 16, 18, 0), cancelled_at=now), now) == ""
        assert day_label(sess(local(2026, 12, 16, 8, 30), cancelled_at=now), now) == ""
        assert day_label(sess(local(2026, 12, 16, 6, 0)), now) == ""  # over at 8:00


def test_the_day_word_tag_says_what_day_label_says(monkeypatch):
    from signups.templatetags import daywords as tag

    session = make_session()
    seen = []
    monkeypatch.setattr(tag, "day_label", lambda s, now: seen.append((s, now)) or "[label]")
    assert tag.day_word(session) == "[label]"
    assert seen and seen[0][0] is session


# ---- task 2: the sessions list (Rulings 745, 750, 751, 766, 772-774) ----

import re  # noqa: E402

from django.contrib import admin  # noqa: E402
from django.test import RequestFactory  # noqa: E402
from django.urls import resolve, reverse  # noqa: E402

from signups.admin import SessionAdmin  # noqa: E402
from signups.models import Category  # noqa: E402

SESSIONS = reverse("admin:signups_session_changelist")
JOINED = "⁠–⁠"  # round 44's time range dash


def freeze(monkeypatch, now):
    monkeypatch.setattr(timezone, "now", lambda: now)


def table(html):
    start = html.index('<table id="result_list">')
    return html[start:html.index("</table>", start)]


def headings(html):
    """The list's column headings, after the select-all box: [(column, text)]."""
    return re.findall(
        r'<th scope="col"\s+class="[^"]*column-(\w+)[^"]*">.*?<div class="text">(?:<a [^>]*>|<span>)([^<]*)<',
        table(html), re.S,
    )


def rows(html):
    """Each result row as {field: cell's inner HTML}, in the page's order."""
    body = table(html).split("<tbody>", 1)[1]
    return [
        dict(re.findall(r'<t[hd] class="field-(\w+)[^"]*">(.*?)</t[hd]>', row, re.S))
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S)
    ]


def row_of(html, obj):
    """The row whose link goes to `obj`'s change page."""
    url = reverse(f"admin:signups_{obj._meta.model_name}_change", args=[obj.pk])
    [found] = [row for row in rows(html) if f'href="{url}' in "".join(row.values())]
    return found


def listing(client, url=SESSIONS, data=None, headers=EN):
    response = client.get(url, data or {}, **headers)
    assert response.status_code == 200
    return response.content.decode()


def link(obj, inner):
    url = reverse(f"admin:signups_{obj._meta.model_name}_change", args=[obj.pk])
    return f'<a href="{url}">{inner}</a>'


def programme():
    """Sessions on fixed days in 2030 (Thursday 14 March at 15:00 first), one of each kind."""
    starts = local(2030, 3, 14, 15, 0)
    open_one = sess(starts, title="Basteln", place="Raum 1", max_people=20)
    make_signup(open_one, adults=2, children=3)
    make_signup(open_one, adults=1, children=0)
    unlimited = sess(starts + timedelta(days=1), title="Waldtag", place="Wald", max_people=None)
    make_signup(unlimited, adults=1, children=1)
    full = sess(starts + timedelta(days=2), title="Turnen", place="Halle", max_people=4)
    make_signup(full, adults=2, children=2)
    make_signup(full, adults=1, children=1, status=PENDING)
    make_signup(full, adults=1, children=2, status=WAITING)
    make_signup(full, adults=1, children=0, status=WAITING)
    make_signup(full, adults=3, children=3, status=CANCELLED, cancelled_at=timezone.now())
    called_off = sess(starts + timedelta(days=3), title="Singen", place="Saal", max_people=10,
                      cancelled_at=timezone.now(), spotlight=True, is_example=True)
    make_signup(called_off, adults=1, children=1)
    example = sess(starts + timedelta(days=4), title="Probe", place="Hof", max_people=8, is_example=True)
    spotlit = sess(starts + timedelta(days=5), title="Sommerfest", place="Wiese", max_people=None,
                   spotlight=True, is_example=True)
    return SimpleNamespace(open=open_one, unlimited=unlimited, full=full, called_off=called_off,
                           example=example, spotlit=spotlit)


def test_the_sessions_list_has_three_columns():
    assert SessionAdmin.list_display == ["session_column", "when_column", "places_column"]
    assert SessionAdmin.list_display_links == ["session_column"]
    assert hasattr(SessionAdmin, "headcount_display")  # the change form keeps it
    assert "headcount_display" in SessionAdmin.readonly_fields


def test_the_sessions_list_headings(admin_client):
    make_session()
    assert headings(listing(admin_client)) == [
        ("session_column", "Session"), ("when_column", "When"), ("places_column", "Places"),
    ]
    german = dict(headings(listing(admin_client, headers=DE)))
    assert german["session_column"] == "Anlass" and german["when_column"] == "Wann"


def test_an_open_session_with_a_maximum(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().open
    row = row_of(listing(admin_client), s)
    assert row["session_column"] == link(s, 'Basteln <span class="gl-sub">Raum 1</span>')
    assert row["when_column"] == f'Thu, March 14, 2030 <span class="gl-sub">15:00{JOINED}17:00</span>'
    assert row["places_column"] == (
        '6 of 20 places taken <span class="cu-bar" aria-hidden="true"><span style="width:30%"></span></span>'
        ' <span class="gl-sub">3 adults, 3 children</span>'
    )


def test_an_unlimited_session(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().unlimited
    row = row_of(listing(admin_client), s)
    assert row["session_column"] == link(s, 'Waldtag <span class="gl-sub">Wald</span>')
    assert row["places_column"] == '2 signed up <span class="gl-sub">1 adult, 1 child</span>'
    assert "cu-bar" not in row["places_column"]


def test_a_full_session_with_waiting_and_pending_sign_ups(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().full
    row = row_of(listing(admin_client), s)
    assert row["places_column"] == (
        '4 of 4 places taken <span class="cu-bar" aria-hidden="true"><span style="width:100%"></span></span>'
        ' <span class="gl-sub">2 adults, 2 children</span>'
        ' <span class="gl-sub">1 sign-up not yet confirmed · 2 on the waiting list</span>'
    )


def test_a_called_off_session_says_so_once_and_shows_no_numbers(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().called_off
    row = row_of(listing(admin_client), s)
    # Only «Abgesagt»: it is no longer in the spotlight, and its numbers mean nothing.
    assert row["session_column"] == link(
        s, 'Singen <span class="gl-sub">Saal</span> <span class="gl-badge">Cancelled</span>'
    )
    assert row["places_column"] == "–"
    assert row["when_column"] == f'Sun, March 17, 2030 <span class="gl-sub">15:00{JOINED}17:00</span>'


def test_an_example_and_a_spotlight_have_badges(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = programme()
    html = listing(admin_client)
    assert row_of(html, made.example)["session_column"] == link(
        made.example, 'Probe <span class="gl-sub">Hof</span> <span class="gl-badge">Example</span>'
    )
    assert row_of(html, made.spotlit)["session_column"] == link(
        made.spotlit, 'Sommerfest <span class="gl-sub">Wiese</span> <span class="gl-badge">Example</span>'
        ' <span class="gl-badge">In the spotlight</span>'
    )


def test_the_session_cells_in_german(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = programme()
    html = listing(admin_client, headers=DE)
    row = row_of(html, made.full)
    assert row["when_column"] == f'Sa, 16. März 2030 <span class="gl-sub">15:00{JOINED}17:00</span>'
    assert row["places_column"].startswith("4 von 4 Plätzen belegt ")
    assert "1 Anmeldung noch nicht bestätigt · 2 auf der Warteliste" in row["places_column"]
    assert row_of(html, made.called_off)["session_column"].endswith('<span class="gl-badge">Abgesagt</span></a>')
    assert '<span class="gl-badge">Beispiel</span>' in row_of(html, made.example)["session_column"]


@pytest.mark.parametrize("hours, word", [(-6, "Today"), (-30, "Tomorrow"), (0.5, "Happening now")])
def test_when_says_today_tomorrow_or_now_in_place_of_the_weekday(admin_client, monkeypatch, hours, word):
    from django.utils.formats import date_format

    day = (timezone.localtime() + timedelta(days=5)).date()  # near: the login stays valid
    starts = local(day.year, day.month, day.day, 15, 0)
    s = sess(starts, title="Basteln")
    freeze(monkeypatch, starts + timedelta(hours=hours))
    with translation.override("en"):
        weekday, date = date_format(starts, "D"), date_format(starts, "DATE_FORMAT")
    cell = row_of(listing(admin_client), s)["when_column"]
    assert cell.startswith(f"{word}, {date} ") and weekday not in cell


def test_the_session_cells_escape_what_was_typed(admin_client):
    s = make_session(title="<b>Bold</b> & co", place="<b>Hall</b>")
    html = listing(admin_client)
    cell = row_of(html, s)["session_column"]
    assert cell == link(s, '&lt;b&gt;Bold&lt;/b&gt; &amp; co <span class="gl-sub">&lt;b&gt;Hall&lt;/b&gt;</span>')
    assert "<b>" not in table(html)


def sort_links(html):
    """Each sortable heading's own link: {column: href}."""
    return dict(re.findall(
        r'<th scope="col"\s+class="[^"]*column-(\w+)[^"]*">.*?<div class="text"><a href="([^"]+)">', table(html), re.S,
    ))


def titles(html):
    return [re.search(r'<a href="[^"]+">([^<]*)', row["session_column"]).group(1).strip() for row in rows(html)]


def test_each_session_column_sorts(admin_client):
    for name in ("session_column", "when_column", "places_column"):
        method = getattr(SessionAdmin, name)
        assert method.admin_order_field == {
            "session_column": "title", "when_column": "starts_at", "places_column": "taken",
        }[name]
    starts = local(2030, 3, 14, 15, 0)
    a = sess(starts + timedelta(days=2), title="Alpha", max_people=10)
    make_signup(a, adults=1, children=1)
    b = sess(starts, title="Bravo", max_people=10)
    make_signup(b, adults=3, children=3)
    sess(starts + timedelta(days=1), title="Charlie", max_people=10)
    links = sort_links(listing(admin_client))
    assert set(links) == {"session_column", "when_column", "places_column"}
    assert titles(listing(admin_client, SESSIONS + links["session_column"])) == ["Alpha", "Bravo", "Charlie"]
    assert titles(listing(admin_client, SESSIONS + links["when_column"])) == ["Bravo", "Charlie", "Alpha"]
    assert titles(listing(admin_client, SESSIONS + links["places_column"])) == ["Charlie", "Alpha", "Bravo"]


def test_the_default_order_is_still_the_latest_start_first(admin_client):
    starts = local(2030, 3, 14, 15, 0)
    for days, title in ((1, "Middle"), (0, "First"), (2, "Last")):
        sess(starts + timedelta(days=days), title=title)
    assert Session._meta.ordering == ["-starts_at"]
    assert titles(listing(admin_client)) == ["Last", "Middle", "First"]


def count_queries(client, url=SESSIONS):
    with CaptureQueriesContext(connection) as queries:
        listing(client, url)
    return len(queries)


def test_the_sessions_list_costs_the_same_queries_for_2_and_8_sessions(admin_client, django_assert_num_queries):
    toddlers = Category.objects.create(name="Toddlers")

    def add(n):
        for _ in range(n):
            s = make_session(max_people=10)
            s.categories.add(toddlers)
            make_signup(s)
            make_signup(s, status=WAITING)

    add(2)
    count_queries(admin_client)  # warm the permission and content type caches
    two = count_queries(admin_client)
    add(6)
    with django_assert_num_queries(two):
        listing(admin_client)


def test_only_the_list_is_annotated():
    """Ruling 774: the change, delete and history views keep the plain queryset."""
    s = make_session()
    model_admin = SessionAdmin(Session, admin.site)
    boss = User.objects.create_superuser("boss", password="unused")
    for url, annotated in (
        (SESSIONS, True),
        (reverse("admin:signups_session_change", args=[s.pk]), False),
        (reverse("admin:signups_session_delete", args=[s.pk]), False),
        (reverse("admin:signups_session_history", args=[s.pk]), False),
        (reverse("admin:signups_session_add"), False),
    ):
        request = RequestFactory().get(url)
        request.user, request.resolver_match = boss, resolve(url)
        assert ("taken" in model_admin.get_queryset(request).query.annotations) is annotated, url


def test_a_session_in_two_categories_counts_once_under_a_category_filter(admin_client):
    toddlers, family = Category.objects.create(name="Toddlers"), Category.objects.create(name="Family")
    s = make_session(title="Gym", max_people=10)
    s.categories.add(toddlers, family)
    make_signup(s, adults=1, children=2)
    make_signup(s, status=PENDING)
    for data in ({}, {"categories__id__exact": toddlers.pk}, {"categories__id__exact": family.pk}):
        cell = row_of(listing(admin_client, data=data), s)["places_column"]
        assert cell.startswith("3 of 10 places taken ") and "1 sign-up not yet confirmed" in cell, data
        assert "1 adult, 2 children" in cell


def test_the_date_hierarchy_still_drills_down(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    march = sess(local(2030, 3, 14, 15, 0), title="March one")
    make_signup(march)
    sess(local(2030, 5, 2, 15, 0), title="May one")
    sess(local(2031, 1, 9, 15, 0), title="Next year")
    top = listing(admin_client)
    assert "?starts_at__year=2030" in top and "?starts_at__year=2031" in top
    year = listing(admin_client, data={"starts_at__year": 2030})
    assert titles(year) == ["May one", "March one"]
    assert "starts_at__month=3" in year and "starts_at__month=5" in year
    month = listing(admin_client, data={"starts_at__year": 2030, "starts_at__month": 3})
    assert titles(month) == ["March one"] and "starts_at__day=14" in month
    day = listing(admin_client, data={"starts_at__year": 2030, "starts_at__month": 3, "starts_at__day": 14})
    assert titles(day) == ["March one"]
    assert row_of(day, march)["places_column"].startswith("2 signed up ")


def test_calling_off_still_works_from_the_list(admin_client):
    """The round 45 action, from the annotated list: asks first, then calls off."""
    from django.core import mail

    s = make_session(title="Forest", max_people=10)
    make_signup(s, email="in@example.ch")
    action = {"action": "cancel_sessions", "_selected_action": [s.pk]}
    asked = admin_client.post(SESSIONS, action, **EN)
    assert asked.status_code == 200 and "Forest" in asked.content.decode()
    assert not Session.objects.get(pk=s.pk).is_cancelled
    done = admin_client.post(SESSIONS, {**action, "post": "yes", "reason": "Snow"}, **EN)
    assert done.status_code == 302
    assert Session.objects.get(pk=s.pk).is_cancelled and len(mail.outbox) == 1


def test_the_rest_of_the_sessions_list_stays(admin_client):
    toddlers = Category.objects.create(name="Toddlers")
    make_session(title="Gym", place="Hall").categories.add(toddlers)
    make_session(title="Forest", place="Wood")
    html = listing(admin_client)
    assert f"?categories__id__exact={toddlers.pk}" in html and "?spotlight__exact=1" in html  # filters
    assert 'id="searchbar"' in html and SessionAdmin.search_fields == ["title", "place"]  # search
    assert SessionAdmin.date_hierarchy == "starts_at" and '<nav class="toplinks">' in html  # date hierarchy
    assert '<option value="cancel_sessions">' in html and "delete_selected" not in html  # actions
    for tool in ("admin:signups_session_programme", "admin:signups_penalties", "admin:signups_session_year",
                 "admin:signups_session_add"):
        assert f'href="{reverse(tool)}' in html, tool  # object tools
    assert titles(listing(admin_client, data={"q": "Wood"})) == ["Forest"]
