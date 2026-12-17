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


def people(*parts):
    """The people cell's words: each part kept on one line, broken only after the comma."""
    return ", ".join(f'<span class="nowrap">{part}</span>' for part in parts)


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
        f' <span class="gl-sub">{people("3 adults", "3 children")}</span>'
    )


def test_an_unlimited_session(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().unlimited
    row = row_of(listing(admin_client), s)
    assert row["session_column"] == link(s, 'Waldtag <span class="gl-sub">Wald</span>')
    assert row["places_column"] == f'2 signed up <span class="gl-sub">{people("1 adult", "1 child")}</span>'
    assert "cu-bar" not in row["places_column"]


def test_a_full_session_with_waiting_and_pending_sign_ups(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().full
    row = row_of(listing(admin_client), s)
    # Round 90 (Ruling 4505): the full session's bar in the waiting list's violet.
    assert row["places_column"] == (
        '4 of 4 places taken <span class="cu-bar gl-full" aria-hidden="true"><span style="width:100%"></span></span>'
        f' <span class="gl-sub">{people("2 adults", "2 children")}</span>'
        ' <span class="gl-sub">1 sign-up not yet confirmed · 2 on the waiting list</span>'
    )


def test_a_called_off_session_says_so_once_and_shows_no_numbers(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    s = programme().called_off
    row = row_of(listing(admin_client), s)
    # Only «Abgesagt», in red since round 90 (Ruling 4505): it is no longer in the spotlight, and
    # its numbers mean nothing.
    assert row["session_column"] == link(
        s, 'Singen <span class="gl-sub">Saal</span> <span class="gl-badge gl-bad">Cancelled</span>'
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
    assert row_of(html, made.called_off)["session_column"].endswith('<span class="gl-badge gl-bad">Abgesagt</span></a>')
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
    found = {}
    for column, heading in re.findall(r'<th scope="col"\s+class="[^"]*column-(\w+)[^"]*">(.*?)</th>', table(html), re.S):
        primary = re.search(r'<div class="text"><a href="([^"]+)">', heading)
        if primary:
            found[column] = primary.group(1)
    return found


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


def test_the_model_keeps_its_order_and_the_list_starts_with_the_coming_sessions(admin_client):
    """The list: coming soonest first, then past latest first (Ruling 3124, round 76); the
    model's own order is still the latest start first. The coming ones are counted from
    today, so they stay to come (Ruling 3152c)."""
    starts = at(30)
    for days, title in ((1, "Middle"), (0, "First"), (2, "Last")):
        sess(starts + timedelta(days=days), title=title)
    for days, title in ((-3, "Past middle"), (-1, "Past latest"), (-9, "Past first")):
        sess(at(days), title=title)
    assert Session._meta.ordering == ["-starts_at"]
    assert list(Session.objects.values_list("title", flat=True)) == [
        "Last", "Middle", "First", "Past latest", "Past middle", "Past first",
    ]
    assert titles(listing(admin_client)) == ["First", "Middle", "Last", "Past latest", "Past middle", "Past first"]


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
        assert people("1 adult", "2 children") in cell


def test_the_date_hierarchy_still_drills_down(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    coming = timezone.localdate().year + 4  # counted from today: always to come (Ruling 3152c)
    march = sess(local(coming, 3, 14, 15, 0), title="March one")
    make_signup(march)
    sess(local(coming, 5, 2, 15, 0), title="May one")
    sess(local(coming + 1, 1, 9, 15, 0), title="Next year")
    top = listing(admin_client)
    assert f"?starts_at__year={coming}" in top and f"?starts_at__year={coming + 1}" in top
    year = listing(admin_client, data={"starts_at__year": coming})
    assert titles(year) == ["March one", "May one"]  # coming, soonest first (Ruling 3124)
    assert "starts_at__month=3" in year and "starts_at__month=5" in year
    month = listing(admin_client, data={"starts_at__year": coming, "starts_at__month": 3})
    assert titles(month) == ["March one"] and "starts_at__day=14" in month
    day = listing(admin_client, data={"starts_at__year": coming, "starts_at__month": 3, "starts_at__day": 14})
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


def test_the_tools_get_their_own_row_wherever_django_floats_them(admin_client):
    """From 768 to 1024 px the three floated tools squeezed the list beside the sidebar to
    nothing (Ruling 781b); below 768 px Django stops floating them itself."""
    html = re.sub(r"\s+", " ", listing(admin_client))
    rule = re.search(r"@media \(min-width: 768px\) \{ #content-main > \.object-tools \{([^}]*)\}", html)
    assert "float: none;" in rule.group(1) and "margin: 0 0 1rem;" in rule.group(1)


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


# ---- task 3: the sign-ups list (Rulings 746, 750, 751, 766, 772, 776, 777) ----

from signups.admin import SignupAdmin  # noqa: E402

SIGNUPS = reverse("admin:signups_signup_changelist")
ARRIVED = timezone.now().replace(microsecond=0) - timedelta(minutes=5)


def families():
    """Two sessions in 2030 and a sign-up in each status, with each flag."""
    basteln = sess(local(2030, 3, 14, 15, 0), title="Basteln", place="Raum 1")
    waldtag = sess(local(2030, 3, 16, 10, 0), title="Waldtag", place="Wald")
    return SimpleNamespace(
        basteln=basteln, waldtag=waldtag,
        anna=make_signup(basteln, name="Anna Meier", email="anna@example.ch", adults=2, children=1,
                         arrived_at=ARRIVED),
        ben=make_signup(basteln, name="Ben Roth", email="", adults=1, children=0, status=PENDING, manual=True),
        cleo=make_signup(waldtag, name="Cleo Graf", email="cleo@example.ch", adults=0, children=2,
                         status=WAITING),
        dora=make_signup(waldtag, name="Dora Frei", email="dora@example.ch", adults=0, children=0,
                         status=CANCELLED, cancelled_at=timezone.now(), late_cancel=True),
        emil=make_signup(waldtag, name="Emil Huber", email="emil@example.ch", adults=1, children=1,
                         no_show=True),
    )


def badge(status, label):
    return f'<span class="gl-badge"><span class="gl-dot s-{status}" aria-hidden="true"></span>{label}</span>'


def test_the_signups_list_has_four_columns():
    assert SignupAdmin.list_display == ["family_column", "session_column", "people_column", "status_column"]
    assert SignupAdmin.list_display_links == ["family_column"]
    assert SignupAdmin.list_select_related == ["session"]
    assert "arrived_at" not in SignupAdmin.list_display  # a badge in the status cell (Ruling 777)


def test_the_signups_list_headings(admin_client):
    families()
    assert headings(listing(admin_client, SIGNUPS)) == [
        ("family_column", "Family"), ("session_column", "Session"), ("people_column", "People"),
        ("status_column", "Status"),
    ]
    german = dict(headings(listing(admin_client, SIGNUPS, headers=DE)))
    assert german["session_column"] == "Anlass" and german["status_column"] == "Status"


def test_each_status_and_each_flag(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = families()
    html = listing(admin_client, SIGNUPS)
    expected = {
        made.anna: (
            link(made.anna, 'Anna Meier <span class="gl-sub">anna@<wbr>example.ch</span>'),
            'Basteln <span class="gl-sub">Thu, March 14, 2030, 15:00</span>',
            people("2 adults", "1 child"),
            badge("confirmed", "confirmed") + ' <span class="gl-badge">Here</span>',
        ),
        made.ben: (
            link(made.ben, 'Ben Roth <span class="gl-sub"><i>no email address</i></span>'),
            'Basteln <span class="gl-sub">Thu, March 14, 2030, 15:00</span>',
            people("1 adult"),
            badge("pending", "waiting for confirmation") + ' <span class="gl-badge">entered by hand</span>',
        ),
        made.cleo: (
            link(made.cleo, 'Cleo Graf <span class="gl-sub">cleo@<wbr>example.ch</span>'),
            'Waldtag <span class="gl-sub">Sat, March 16, 2030, 10:00</span>',
            people("2 children"),
            badge("waiting", "on the waiting list"),
        ),
        made.dora: (
            link(made.dora, 'Dora Frei <span class="gl-sub">dora@<wbr>example.ch</span>'),
            'Waldtag <span class="gl-sub">Sat, March 16, 2030, 10:00</span>',
            "0",
            badge("cancelled", "deregistered") + ' <span class="gl-badge">late cancellation</span>',
        ),
        made.emil: (
            link(made.emil, 'Emil Huber <span class="gl-sub">emil@<wbr>example.ch</span>'),
            'Waldtag <span class="gl-sub">Sat, March 16, 2030, 10:00</span>',
            people("1 adult", "1 child"),
            badge("confirmed", "confirmed") + ' <span class="gl-badge">did not turn up</span>',
        ),
    }
    for signup, cells in expected.items():
        row = row_of(html, signup)
        assert (row["family_column"], row["session_column"], row["people_column"], row["status_column"]) == cells


def test_every_flag_at_once_in_its_order(admin_client):
    s = make_signup(make_session(), name="All flags", arrived_at=ARRIVED, late_cancel=True, no_show=True,
                    manual=True)
    cell = row_of(listing(admin_client, SIGNUPS), s)["status_column"]
    assert cell == badge("confirmed", "confirmed") + "".join(
        f' <span class="gl-badge">{word}</span>'
        for word in ("Here", "late cancellation", "did not turn up", "entered by hand")
    )


def test_the_signup_cells_in_german(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    made = families()
    html = listing(admin_client, SIGNUPS, headers=DE)
    assert row_of(html, made.anna)["session_column"] == 'Basteln <span class="gl-sub">Do, 14. März 2030, 15:00</span>'
    assert row_of(html, made.anna)["status_column"] == badge("confirmed", "bestätigt") + ' <span class="gl-badge">Da</span>'
    assert row_of(html, made.cleo)["status_column"] == badge("waiting", "auf der Warteliste")
    assert row_of(html, made.emil)["status_column"].endswith('<span class="gl-badge">nicht erschienen</span>')


def test_the_signup_cells_escape_what_was_typed(admin_client):
    session = make_session(title="<b>Gym</b>")
    s = make_signup(session, name="<b>Anna</b>", email="<b>@example.ch")
    html = listing(admin_client, SIGNUPS)
    row = row_of(html, s)
    assert row["family_column"] == link(s, '&lt;b&gt;Anna&lt;/b&gt; <span class="gl-sub">&lt;b&gt;@<wbr>example.ch</span>')
    assert row["session_column"].startswith('&lt;b&gt;Gym&lt;/b&gt; <span class="gl-sub">')
    assert "<b>" not in table(html)


def names(html):
    return [re.search(r'<a href="[^"]+">([^<]*)', row["family_column"]).group(1).strip() for row in rows(html)]


def test_each_signup_column_sorts_and_status_by_what_needs_doing(admin_client):
    assert SignupAdmin.family_column.admin_order_field == "name"
    assert SignupAdmin.session_column.admin_order_field == "session__starts_at"
    assert SignupAdmin.status_column.admin_order_field == "status_rank"
    assert not hasattr(SignupAdmin.people_column, "admin_order_field")
    families()
    links = sort_links(listing(admin_client, SIGNUPS))
    assert set(links) == {"family_column", "session_column", "status_column"}  # not «People»
    assert names(listing(admin_client, SIGNUPS + links["family_column"])) == [
        "Anna Meier", "Ben Roth", "Cleo Graf", "Dora Frei", "Emil Huber",
    ]
    by_session = names(listing(admin_client, SIGNUPS + links["session_column"]))
    assert set(by_session[:2]) == {"Anna Meier", "Ben Roth"}
    # Pending first: it needs the organiser; then confirmed, waiting, deregistered (Ruling 776).
    by_status = names(listing(admin_client, SIGNUPS + links["status_column"]))
    assert by_status[0] == "Ben Roth" and set(by_status[1:3]) == {"Anna Meier", "Emil Huber"}
    assert by_status[3:] == ["Cleo Graf", "Dora Frei"]


def test_the_default_order_of_the_signups_list_is_unchanged(admin_client):
    made = families()
    assert Signup._meta.ordering == ["created_at", "pk"]
    assert names(listing(admin_client, SIGNUPS)) == [
        made.anna.name, made.ben.name, made.cleo.name, made.dora.name, made.emil.name,
    ]


def test_only_the_signups_list_is_annotated():
    s = make_signup(make_session())
    model_admin = SignupAdmin(Signup, admin.site)
    boss = User.objects.create_superuser("boss", password="unused")
    for url, annotated in (
        (SIGNUPS, True),
        (reverse("admin:signups_signup_change", args=[s.pk]), False),
        (reverse("admin:signups_signup_delete", args=[s.pk]), False),
    ):
        request = RequestFactory().get(url)
        request.user, request.resolver_match = boss, resolve(url)
        assert ("status_rank" in model_admin.get_queryset(request).query.annotations) is annotated, url


def test_the_signups_list_costs_the_same_queries_for_2_and_8_signups(admin_client, django_assert_num_queries):
    sessions = [make_session(title="One"), make_session(title="Two")]
    for s in sessions:
        make_signup(s)
    count_queries(admin_client, SIGNUPS)  # warm the caches
    two = count_queries(admin_client, SIGNUPS)
    for n in range(6):
        make_signup(sessions[n % 2], email="", manual=True, no_show=bool(n % 3), arrived_at=ARRIVED)
    with django_assert_num_queries(two):
        listing(admin_client, SIGNUPS)


def test_the_no_show_actions_still_work_from_the_list(admin_client):
    made = families()
    selected = {"_selected_action": [made.anna.pk, made.cleo.pk]}
    response = admin_client.post(SIGNUPS + "?o=4", {"action": "mark_no_show", **selected}, **EN)
    assert response.status_code == 302
    assert set(Signup.objects.filter(no_show=True).values_list("name", flat=True)) == {
        "Anna Meier", "Cleo Graf", "Emil Huber",
    }
    admin_client.post(SIGNUPS, {"action": "clear_no_show", "_selected_action": [made.anna.pk, made.emil.pk]}, **EN)
    assert list(Signup.objects.filter(no_show=True).values_list("name", flat=True)) == ["Cleo Graf"]


def test_the_rest_of_the_signups_list_stays(admin_client):
    made = families()
    html = listing(admin_client, SIGNUPS)
    assert SignupAdmin.list_filter == ["status", "late_cancel", "no_show", "manual", "session"]
    for query in ("?status__exact=pending", "?late_cancel__exact=1", "?no_show__exact=1", "?manual__exact=1",
                  f"?session__id__exact={made.basteln.pk}"):
        assert query in html, query
    assert 'id="searchbar"' in html and SignupAdmin.search_fields == ["name", "email"]
    for action in ("mark_no_show", "clear_no_show", "delete_selected"):
        assert f'<option value="{action}">' in html, action
    assert f'href="{reverse("admin:signups_signup_add")}' in html  # the object tool
    assert names(listing(admin_client, SIGNUPS, data={"q": "cleo@"})) == ["Cleo Graf"]
    pending = listing(admin_client, SIGNUPS, data={"status__exact": "pending"})
    assert names(pending) == ["Ben Roth"]


# ---- task 4: the sheet (Rulings 747-749, 767-771, 779) ----

from hashlib import sha256  # noqa: E402
from pathlib import Path  # noqa: E402

from django.templatetags.static import static  # noqa: E402

from theming.palette import contrast  # noqa: E402
from theming.theme import ADMIN_DARK_BACKGROUNDS, ADMIN_LIGHT_BACKGROUNDS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GLANCE = ROOT / "signups/static/signups/admin-glance.css"
GLANCE_LINK = f'<link rel="stylesheet" href="{static("signups/admin-glance.css")}">'
INDEX_TEMPLATE = ROOT / "theming/templates/admin/index.html"
# Ruling 771: (light, dark) for each status's dot.
DOT_COLOURS = {
    "--gl-ok": ("#1a7f37", "#3fb950"),  # confirmed
    "--gl-wait": ("#9a6700", "#d29922"),  # pending
    "--gl-list": ("#7b46b8", "#b394e2"),  # waiting: the waiting list's violet (Ruling 4505)
    "--gl-off": ("#6e7781", "#8b949e"),  # cancelled
}


def sheet() -> str:
    return GLANCE.read_text(encoding="utf-8")


def block(css: str, opening: str) -> str:
    """The text inside the braces that follow `opening` (an at-rule or a selector)."""
    start = css.index(opening + "{") + len(opening) + 1
    depth = 1
    for end in range(start, len(css)):
        depth += {"{": 1, "}": -1}.get(css[end], 0)
        if depth == 0:
            return css[start:end]
    raise AssertionError(f"{opening} is not closed")


def declarations(css: str, selector: str) -> str:
    """The declarations of the rule whose selector list is exactly `selector`."""
    found = re.search(r"(?:^|[}\s])" + re.escape(selector) + r"\{([^{}]*)\}", css)
    assert found, selector
    return found.group(1)


def test_the_sheet_stays_within_its_cap():
    # Ruling 770; the session page's card (Ruling 936); the families' status and the add link (Ruling 4508);
    # the bars in forced colours (Ruling 5101).
    assert 0 < GLANCE.stat().st_size <= 4800


@pytest.mark.parametrize("url, after", [
    (SESSIONS, "admin/css/changelists.css"),
    (SIGNUPS, "admin/css/changelists.css"),
    ("/admin/", "admin/css/dashboard.css"),
    ("session's change page", "admin/css/forms.css"),  # its card (Ruling 936)
])
def test_the_sheet_is_linked_after_djangos_own(admin_client, url, after):
    if url == "session's change page":
        url = reverse("admin:signups_session_change", args=[make_session().pk])
    html = listing(admin_client, url)
    assert html.count(GLANCE_LINK) == 1
    head = html[:html.index("</head>")]
    for earlier in ("admin/css/base.css", "admin/css/dark_mode.css", after):
        assert head.index(static(earlier)) < head.index(GLANCE_LINK), earlier
    # Django's responsive sheet comes last; the phone rules carry the ids to win (Ruling 769).
    assert head.index(GLANCE_LINK) < head.index(static("admin/css/responsive.css"))


def test_the_index_lost_its_inline_bar_rules_to_the_sheet():
    template = INDEX_TEMPLATE.read_text(encoding="utf-8")
    assert ".cu-bar" not in template
    assert "{% static 'signups/admin-glance.css' %}" in template
    css = sheet()
    assert "display:block" in declarations(css, ".cu-bar") and "var(--darkened-bg)" in declarations(css, ".cu-bar")
    assert "var(--body-quiet-color)" in declarations(css, ".cu-bar span")  # grey since round 90 (Ruling 4505)


# The index's two bar rules before this round, as its inline <style> held them.
OLD_BAR_RULES = (
    ".coming-up .cu-bar{display:block;height:.4rem;margin-top:.25rem;background:var(--darkened-bg);"
    "border:1px solid var(--border-color);border-radius:.25rem;overflow:hidden}\n"
    ".coming-up .cu-bar span{display:block;height:100%;background:var(--link-fg)}\n"
)
# sha256 of the index as served before this round, from fixed_index() with its pks and token masked.
# The start page just before round 48 (re-taken when it landed after rounds 44 and 50). Re-pinned for
# Ruling 4701 (round 92, Ruling 4760c): only the organiser area's dark --link-fg, --link-selected-fg
# (stepped from the dark link) and its four --button-*bg (the dark accent) moved.
INDEX_BEFORE = "3cee12af34482a1c1a5b43ca69d9c10f67b21d1750325b5e53d237d255c4d5ad"


def fixed_index(client):
    """The organiser start page on fixed sessions, with what varies between runs masked."""
    a = sess(local(2030, 3, 14, 15, 0), title="Basteln", place="Raum 1", max_people=20)
    make_signup(a, adults=2, children=3)
    make_signup(a, status=PENDING)
    sess(local(2030, 3, 16, 10, 0), title="Waldtag", place="Wald")
    html = listing(client, "/admin/")
    html = re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', 'name="csrfmiddlewaretoken" value=""', html)
    return re.sub(r"(/session/|cu-title-|copy_from=)[0-9]+", r"\g<1>0", html)


def test_the_index_is_the_same_page_but_for_the_moved_rules_and_the_link(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    html = fixed_index(admin_client)
    assert html.count(GLANCE_LINK) == 1 and ".cu-bar{" not in html and ".cu-bar span{" not in html
    restored = html.replace(GLANCE_LINK, "").replace(".coming-up .cu-links{", OLD_BAR_RULES + ".coming-up .cu-links{")
    # Round 76's shared admin rules (Rulings 3121, 3130, 3131, 3150c) come out too.
    from tests.test_organisers_pages_tidy import LOGO_RULE, SENTENCE_CASE_RULE, TOOLS_ROW_RULE

    assert html.count(TOOLS_ROW_RULE + SENTENCE_CASE_RULE + LOGO_RULE) == 1
    restored = restored.replace(TOOLS_ROW_RULE + SENTENCE_CASE_RULE + LOGO_RULE, "")
    assert sha256(restored.encode()).hexdigest() == INDEX_BEFORE, sha256(html.encode()).hexdigest()


def test_the_dot_colours_are_set_once_per_theme_and_read_at_3_to_1():
    css = sheet()
    light = declarations(css, ':root,html[data-theme="light"]')
    dark_auto = block(block(css, "@media (prefers-color-scheme:dark)"), ":root")
    dark_chosen = declarations(css, 'html[data-theme="dark"]')
    for name, (light_hex, dark_hex) in DOT_COLOURS.items():
        assert f"{name}:{light_hex}" in light, name
        assert f"{name}:{dark_hex}" in dark_auto and f"{name}:{dark_hex}" in dark_chosen, name
        for background in ADMIN_LIGHT_BACKGROUNDS:  # the selected row #ffffcc included
            assert contrast(light_hex, background) >= 3, (name, background)
        for background in ADMIN_DARK_BACKGROUNDS:  # the selected row #00363a included
            assert contrast(dark_hex, background) >= 3, (name, background)


def test_each_status_has_its_dot_rule():
    css = sheet()
    for status, name in (("confirmed", "--gl-ok"), ("pending", "--gl-wait"), ("waiting", "--gl-list"),
                         ("cancelled", "--gl-off")):
        assert status in Signup.Status.values
        assert declarations(css, f".gl-dot.s-{status}") == f"background:var({name})"
    dot = declarations(css, ".gl-dot")
    assert "border-radius:50%" in dot and "display:inline-block" in dot


def test_badges_and_muted_lines_follow_djangos_theme_variables():
    css = sheet()
    badge = declarations(css, ".gl-badge")
    for part in ("color:var(--body-fg)", "background:var(--darkened-bg)", "border:1px solid var(--border-color)"):
        assert part in badge, part
    assert "nowrap" not in badge  # «wartet auf Bestätigung» wraps in a 200 px list (Ruling 781d)
    sub = declarations(css, ".gl-sub")
    assert "display:block" in sub and "color:var(--body-quiet-color)" in sub and "overflow-wrap:anywhere" in sub
    assert "style=" not in css and "!important" not in css


def test_in_forced_colours_the_dot_is_canvastext():
    rules = block(sheet(), "@media (forced-colors:active)")
    dot = re.search(r"\.gl-dot[^{]*\{([^}]*)\}", rules).group(1)
    assert "background:CanvasText" in dot and "forced-color-adjust:none" in dot
    # It outweighs the four status rules, whatever their order.
    assert re.search(r"\.gl-dot\[class\]\{", rules)


# Ruling 781a: the rows stack wherever the list itself is narrow, not only below 768 px: beside
# Django's sidebar and the filter, a 768 to 1024 px screen leaves the list 200 to 455 px.
PHONE = "@container (max-width:34rem)"  # Ruling 893
LIST = "#changelist #result_list"


def phone_rules() -> str:
    return block(sheet(), PHONE)


def test_the_rows_stack_where_the_list_is_narrow():
    css = sheet()
    assert css.count("@container") == 1 and "@media (max-width" not in css
    assert declarations(css, "#changelist-form") == "container-type:inline-size"
    rules = phone_rules()
    assert "display:block" in declarations(rules, f"{LIST},{LIST} thead,{LIST} tbody")
    row = declarations(rules, f"{LIST} tbody tr")
    assert "display:grid" in row and "grid-template-columns:2rem 1fr" in row
    assert "border-bottom:1px solid var(--hairline-color)" in row
    cell = declarations(rules, f"{LIST} tbody :is(th,td)")
    assert "grid-column:2" in cell and "border:0" in cell and "padding:.15rem .5rem" in cell
    assert "grid-column:1" in declarations(rules, f"{LIST} tbody .action-checkbox")
    assert declarations(rules, "#changelist-form .results") == "overflow-x:visible"
    # Every selector in the block is scoped to the list (or its scrolling box).
    for selectors in re.findall(r"([^{}]+)\{", rules):
        for selector in re.split(r",(?![^(]*\))", selectors):  # not the commas inside :not(…)
            assert selector.strip().startswith(("#changelist #result_list", "#changelist-form .results")), selector


def test_the_heading_row_stays_on_a_phone_with_select_all_and_sorting():
    rules = phone_rules()
    heading = declarations(rules, f"{LIST} thead tr")
    assert "display:flex" in heading and "flex-wrap:wrap" in heading
    assert "display:none" not in rules  # never hidden from a screen reader (Ruling 767)


def test_the_select_all_box_keeps_its_place_in_the_heading_row():
    """Beside the rows' boxes, and never under the first heading's link (Ruling 781e)."""
    rules = phone_rules()
    assert declarations(rules, f"{LIST} thead .action-checkbox-column") == "flex:0 0 2rem"
    assert declarations(rules, f"{LIST} thead .action-checkbox-column span") == "padding-inline:0"
    assert declarations(rules, f"{LIST} thead th") == "border:0"
    assert "border-block:1px solid var(--hairline-color)" in declarations(rules, f"{LIST} thead tr")


def test_a_heading_that_cannot_sort_is_hidden_only_visually_on_a_phone():
    hidden = declarations(phone_rules(), f"{LIST} thead th:not(.sortable,.action-checkbox-column)")
    for part in ("position:absolute", "width:1px", "height:1px", "overflow:hidden", "clip:rect(0 0 0 0)"):
        assert part in hidden, part


def test_a_row_without_a_checkbox_spans_the_whole_width():
    """A view-only user has no actions, so no checkbox column (Ruling 768)."""
    assert declarations(phone_rules(), f"{LIST} tr:not(:has(.action-checkbox))>*") == "grid-column:1/-1"


def test_a_view_only_user_sees_the_sessions_list_without_checkboxes(client):
    from django.contrib.auth.models import Permission

    families()
    viewer = User.objects.create_user("viewer", password="unused", is_staff=True)
    viewer.user_permissions.add(*Permission.objects.filter(codename__in=["view_session", "view_signup"]))
    client.force_login(viewer)
    html = listing(client, SESSIONS)  # calling off needs the change permission: no actions
    assert GLANCE_LINK in html and "action-checkbox" not in table(html)
    assert all(set(row) == {"session_column", "when_column", "places_column"} for row in rows(html))
