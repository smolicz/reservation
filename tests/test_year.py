"""The year in numbers: a club's yearly figures for the general meeting (Rulings 184–190)."""
import csv
import io
import re
from html import unescape
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission, User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import resolve, reverse
from django.utils import timezone

from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
URL = "/admin/signups/session/year/"
TEMPLATE = Path(__file__).resolve().parent.parent / "signups/templates/admin/signups/year.html"
CONFIRMED = Signup.Status.CONFIRMED


def staff(client, *codenames):
    user = User.objects.create_user("staffer", password="x", is_staff=True)
    for codename in codenames:
        user.user_permissions.add(
            Permission.objects.get(codename=codename, content_type__app_label="signups")
        )
    client.force_login(user)
    return client


def local(*args):
    return timezone.make_aware(datetime(*args))


@pytest.fixture
def freeze(monkeypatch):
    """Freeze timezone.now() at a local (Europe/Zurich) wall-clock time."""
    def _freeze(*args):
        moment = local(*args)
        monkeypatch.setattr(timezone, "now", lambda: moment)
        return moment
    return _freeze


@pytest.fixture
def admin_at(client, admin_user, freeze):
    """An organiser signed in at a frozen time (a login made earlier would have expired)."""
    def _at(*args):
        freeze(*args)
        client.force_login(admin_user)
        return client
    return _at


@pytest.fixture
def december(freeze):
    """Most tests look at 2026 from 16 December 2026, noon."""
    return freeze(2026, 12, 16, 12, 0)


def get(client, query="", **extra):
    return client.get(URL + query, **{**EN, **extra})


def session_on(month, day, hour=14, year=2026, hours=2, **overrides):
    start = local(year, month, day, hour, 0)
    return make_session(starts_at=start, ends_at=start + timedelta(hours=hours), **overrides)


def example_on(month, day, year=2026, **overrides):
    session = session_on(month, day, year=year, **overrides)
    Session.objects.filter(pk=session.pk).update(is_example=True)
    return session


def came(session, adults=1, children=1, **overrides):
    return make_signup(session, adults=adults, children=children, **overrides)


def data_of(response):
    return response.context["data"]


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def part(html, pattern):
    match = re.search(pattern, html, re.S)
    assert match, pattern
    return match.group(0)


# ---- URL, permissions, method ----

def test_url():
    assert reverse("admin:signups_session_year") == URL
    assert resolve(URL).url_name == "signups_session_year"  # not the admin's object catch-all


def test_anonymous_goes_to_the_admin_login(client):
    for method in (client.get, client.post):
        r = method(URL)
        assert r.status_code == 302
        assert r["Location"].startswith(reverse("admin:login"))


def test_staff_without_session_permission_gets_403(client):
    assert get(staff(client, "view_signup")).status_code == 403
    assert get(client, "?format=csv").status_code == 403


@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_view_or_change_permission_is_enough(client, codename):
    assert get(staff(client, codename)).status_code == 200


def test_get_only(admin_client):
    assert admin_client.post(URL).status_code == 405
    assert admin_client.head(URL).status_code == 200


def test_admin_page_in_the_browser_language(admin_client, settings, december):
    settings.LANGUAGE_CODE = "de"
    session_on(3, 14)
    r = get(admin_client)  # an English browser: no override, unlike the poster
    assert "<h1>Year in numbers 2026</h1>" in r.content.decode()
    assert "Content-Language" not in r or r["Content-Language"] == "en"


# ---- Which year (Ruling 186, §8.2) ----

def test_years_with_sessions_newest_first_examples_left_out(admin_client, december):
    session_on(5, 2, year=2024)
    session_on(3, 14)
    session_on(4, 1, year=2024)
    example_on(6, 1, year=2023)
    # 23:30 on 31 December in UTC: 2025 only in the club's time zone.
    make_session(starts_at=local(2025, 1, 1, 0, 30), ends_at=local(2025, 1, 1, 2, 0))
    r = get(admin_client)
    assert r.context["years"] == [2026, 2025, 2024]
    assert r.context["year"] == 2026


def test_default_is_the_current_year(admin_client, december):
    session_on(3, 14, year=2025)
    session_on(3, 14)
    assert get(admin_client).context["year"] == 2026


def test_in_january_the_year_just_ended(admin_at):
    admin_client = admin_at(2027, 1, 20, 9, 0)
    session_on(3, 14)
    session_on(1, 9, year=2027)
    assert get(admin_client).context["year"] == 2026


def test_in_january_without_sessions_last_year_the_current_year(admin_at):
    admin_client = admin_at(2027, 1, 20, 9, 0)
    session_on(3, 14, year=2025)
    example_on(3, 14)  # examples do not make a year
    assert get(admin_client).context["year"] == 2027


def test_from_february_the_current_year(admin_at):
    admin_client = admin_at(2027, 2, 1, 0, 30)
    session_on(3, 14)
    assert get(admin_client).context["year"] == 2027


def test_a_chosen_year(admin_client, december):
    session_on(3, 14, year=2024)
    session_on(3, 14)
    r = get(admin_client, "?year=2024")
    assert r.context["year"] == 2024
    assert "<h1>Year in numbers 2024</h1>" in r.content.decode()


@pytest.mark.parametrize("value", [
    "", "abc", "2024.0", "-2024", " 2024", "2024 ", "02024", "2023", "1999",
    "99999999999999999999", "¹", "²⁰²⁴", "２０２４", "٢٠٢٤",
])
def test_anything_else_means_the_default(admin_client, december, value):
    session_on(3, 14, year=2024)
    example_on(3, 14, year=2023)  # only an example: not a year to choose
    session_on(3, 14)
    r = admin_client.get(URL, {"year": value}, **EN)
    assert r.status_code == 200
    assert r.context["year"] == 2026


def test_no_sessions_at_all(admin_client, december):
    r = get(admin_client)
    assert r.status_code == 200
    assert r.context["years"] == []
    assert r.context["year"] == 2026
    data = data_of(r)
    assert (data.held, data.families, data.children, data.adults) == (0, 0, 0, 0)
    assert data.best == [] and data.share is None


def test_the_shown_year_is_always_an_option(admin_at):
    admin_client = admin_at(2027, 3, 1, 9, 0)
    session_on(3, 14)
    r = get(admin_client)
    assert r.context["year"] == 2027
    assert r.context["year_options"] == [2027, 2026]
    form = part(r.content.decode(), r'<form class="yin-nav".*?</form>')
    assert re.findall(r'<option value="(\d+)"( selected)?>', form) == [("2027", " selected"), ("2026", "")]


# ---- What counts (Ruling 185, §8.3) ----

def test_held_cancelled_example_and_future(admin_client, december):
    held = session_on(3, 14)
    came(held, adults=2, children=3)
    cancelled = session_on(4, 1, cancelled_at=timezone.now())
    came(cancelled, adults=5, children=5)
    came(example_on(5, 1), adults=7, children=7)
    session_on(4, 2, year=2025)  # another year
    came(session_on(12, 20), adults=9, children=9)  # still to come
    came(session_on(12, 16, hour=11), adults=4, children=4)  # running now: not held yet
    came(session_on(12, 16, hour=9), adults=1, children=0)  # ended at 11:00: held
    data = data_of(get(admin_client))
    assert [s.title for s in data.sessions] == ["Play afternoon", "Play afternoon"]
    assert data.held == 2
    assert (data.adults, data.children, data.people) == (3, 3, 6)
    assert data.cancelled == 1
    assert data.planned == 2


def test_cancelled_example_is_not_counted_as_cancelled(admin_client, december):
    example_on(3, 1, cancelled_at=timezone.now())
    session_on(3, 2, cancelled_at=timezone.now())
    assert data_of(get(admin_client)).cancelled == 1


def test_people_are_confirmed_sign_ups_that_came(admin_client, december):
    s = session_on(3, 14)
    came(s, adults=2, children=3)
    came(s, adults=1, children=2, no_show=True)
    came(s, adults=4, children=4, status=Signup.Status.PENDING)
    came(s, adults=4, children=4, status=Signup.Status.WAITING)
    came(s, adults=4, children=4, status=Signup.Status.CANCELLED, cancelled_at=timezone.now())
    data = data_of(get(admin_client))
    assert (data.adults, data.children, data.families) == (2, 3, 1)
    assert data.no_shows == 1
    row = data.sessions[0]
    assert (row.adults, row.children, row.people, row.families) == (2, 3, 5, 1)


def test_a_no_show_flag_on_a_sign_up_that_was_not_confirmed_is_ignored(admin_client, december):
    """The penalties page lists it; the year does not count it (§8.11)."""
    s = session_on(3, 14, title="Play")
    came(s, name="Pending", status=Signup.Status.PENDING, no_show=True)
    came(s, name="Gone", status=Signup.Status.CANCELLED, cancelled_at=timezone.now(), no_show=True)
    came(s, name="Absent", no_show=True)
    data = data_of(get(admin_client))
    assert data.no_shows == 1
    penalties = admin_client.get(reverse("admin:signups_penalties"), **EN).content.decode()
    assert "Pending" in penalties and "Gone" in penalties


def test_late_cancellations_are_deregistered_sign_ups_with_the_flag(admin_client, december):
    s = session_on(3, 14)
    came(s, status=Signup.Status.CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    came(s, status=Signup.Status.CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    came(s, status=Signup.Status.CANCELLED, cancelled_at=timezone.now())
    came(s, late_cancel=True)  # confirmed again later: not a late cancellation
    later = session_on(12, 20)  # not held yet
    came(later, status=Signup.Status.CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    dropped = session_on(4, 1, cancelled_at=timezone.now())
    came(dropped, status=Signup.Status.CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    came(dropped, no_show=True)
    data = data_of(get(admin_client))
    assert (data.late, data.no_shows) == (2, 0)
    assert data.sessions[0].late == 2


def test_families_by_email_without_case_and_by_name_without_email(admin_client, december):
    first, second = session_on(3, 14), session_on(4, 11)
    came(first, email="anna@example.ch")
    upper = came(second, email="placeholder@example.ch")
    Signup.objects.filter(pk=upper.pk).update(email="Anna@Example.CH")  # .update() skips save()
    came(first, email="", name="Familie Meier", manual=True)
    came(second, email="", name="  familie MEIER ", manual=True)
    came(second, email="", name="Meier", manual=True)  # another spelling: another family
    came(second, email="", name="anna@example.ch", manual=True)  # a name is not an address
    came(second, email="beat@example.ch", no_show=True)  # did not come
    data = data_of(get(admin_client))
    assert data.families == 4
    assert [s.families for s in data.sessions] == [2, 4]  # per session; the year is not their sum


def test_a_session_belongs_to_its_local_start_year(admin_client, december):
    eve = make_session(title="New Year's Eve", starts_at=local(2025, 12, 31, 23, 30), ends_at=local(2026, 1, 1, 1, 0))
    came(eve, adults=2, children=0)
    morning = make_session(title="New Year", starts_at=local(2026, 1, 1, 0, 30), ends_at=local(2026, 1, 1, 2, 0))
    came(morning, adults=0, children=3)
    last = make_session(title="Last", starts_at=local(2026, 12, 31, 23, 30), ends_at=local(2027, 1, 1, 1, 0))
    assert [s.title for s in data_of(get(admin_client, "?year=2025")).sessions] == ["New Year's Eve"]
    data = data_of(get(admin_client))
    assert [s.title for s in data.sessions] == ["New Year"]
    assert data.planned == 1  # "Last" is still to come
    assert data.months[0].children == 3 and data.months[11].people == 0
    assert last.pk not in [s.pk for s in data.sessions]


def test_months_follow_local_time(admin_client, december):
    s = make_session(starts_at=local(2026, 3, 1, 0, 30), ends_at=local(2026, 3, 1, 2, 0))  # 23:30 UTC in February
    came(s, adults=1, children=1)
    months = data_of(get(admin_client)).months
    assert (months[1].people, months[2].people) == (0, 2)
    assert (months[1].held, months[2].held) == (0, 1)


def test_places_taken_over_sessions_with_a_maximum(admin_client, december):
    came(session_on(3, 14, max_people=20), adults=6, children=12)  # 18 of 20
    came(session_on(4, 11, max_people=10), adults=2, children=5)  # 7 of 10
    came(session_on(5, 9), adults=30, children=30)  # no maximum: left out
    assert data_of(get(admin_client)).share == 83  # 25 of 30


def test_places_taken_never_passes_100_percent(admin_client, december):
    """An organiser lowered the maximum or confirmed a sign-up by hand: a full session
    counts as full, not as more than full."""
    came(session_on(3, 14, max_people=30), adults=11, children=30)  # 41 people: 30 of 30
    assert data_of(get(admin_client)).share == 100
    came(session_on(4, 11, max_people=20), adults=4, children=6)  # 10 of 20
    assert data_of(get(admin_client)).share == 80  # 40 of 50, not 51 of 50


def test_places_taken_is_absent_without_a_maximum(admin_client, december):
    came(session_on(3, 14), adults=6, children=12)
    r = get(admin_client)
    assert data_of(r).share is None
    assert "Places taken" not in r.content.decode()


def test_best_attended(admin_client, december):
    came(session_on(3, 14, title="Small"), adults=1, children=1)
    came(session_on(5, 2, title="Tie later"), adults=4, children=6)
    came(session_on(4, 11, title="Tie earlier"), adults=5, children=5)
    came(session_on(6, 6, title="Biggest"), adults=10, children=20)
    came(session_on(7, 4, title="Middle"), adults=3, children=4)
    came(session_on(8, 1, title="Sixth"), adults=1, children=0)
    session_on(9, 5, title="Nobody came")
    best = data_of(get(admin_client)).best
    assert [(s.title, s.people) for s in best] == [
        ("Biggest", 30), ("Tie earlier", 10), ("Tie later", 10), ("Middle", 7), ("Small", 2),
    ]


def test_best_attended_leaves_out_sessions_nobody_came_to(admin_client, december):
    session_on(9, 5, title="Nobody came")
    came(session_on(9, 6, title="Only no-shows"), no_show=True)
    came(session_on(9, 7, title="One"), adults=1, children=0)
    assert [s.title for s in data_of(get(admin_client)).best] == ["One"]


# ---- The page (§8.4) ----

def set_club_name(name):
    from theming.models import Appearance
    appearance = Appearance.load()
    appearance.club_name = name
    appearance.save()


def full_year(admin_client):
    """A year with sessions in March and April; the rest empty."""
    march = session_on(3, 14, title="Kerzenziehen", place="Turnhalle", max_people=50)
    came(march, adults=8, children=20)
    came(march, adults=4, children=10, email="", name="Familie Graf", manual=True)
    april = session_on(4, 11, title="Ostereier", place="Wald")
    came(april, adults=7, children=14)
    return get(admin_client)


def test_title_and_breadcrumbs(admin_client, december):
    set_club_name("Elternverein Sonnenberg")
    html = full_year(admin_client).content.decode()
    assert "<title>Year in numbers 2026 | Elternverein Sonnenberg</title>" in html
    assert "<h1>Year in numbers 2026</h1>" in html
    crumbs = part(html, r'<div class="breadcrumbs">.*?</div>')
    links = re.findall(r'<a href="([^"]+)">([^<]+)</a>', crumbs)
    assert links == [
        (reverse("admin:index"), "Home"),
        (reverse("admin:app_list", args=["signups"]), "Programme"),
        (reverse("admin:signups_session_changelist"), "Sessions"),
    ]
    assert unescape(text(crumbs)).endswith("› Year in numbers")


def test_order_of_the_parts(admin_client, december):
    html = full_year(admin_client).content.decode()
    order = [
        '<form class="yin-nav"', '<p class="yin-club">', '<dl class="yin-figures">',
        '<ol class="yin-chart" role="list">', '<ol class="yin-best">', '<ul class="yin-small">',
        '<p class="yin-note">', '<p class="yin-tools">',
    ]
    positions = [html.index(marker) for marker in order]
    assert positions == sorted(positions)
    assert re.search(r'<div class="yin">\s*<form class="yin-nav"', html)


def test_year_form(admin_client, december):
    session_on(3, 14, year=2025)
    session_on(3, 14)
    form = part(get(admin_client).content.decode(), r'<form class="yin-nav".*?</form>')
    assert 'method="get"' in form and "action=" not in form and "csrf" not in form
    assert '<label for="yin-year">Year</label>' in form
    assert '<select name="year" id="yin-year">' in form
    assert re.findall(r'<option value="(\d+)"( selected)?>\d+</option>', form) == [("2026", " selected"), ("2025", "")]
    assert re.search(r'<button type="submit" class="button">Show</button>', form)


def test_club_name_is_printed(admin_client, december):
    set_club_name("Elternverein <b>Sonnenberg</b>")
    html = full_year(admin_client).content.decode()
    assert '<p class="yin-club">Elternverein &lt;b&gt;Sonnenberg&lt;/b&gt;</p>' in html


def test_figures(admin_client, december):
    html = full_year(admin_client).content.decode()
    figures = part(html, r'<dl class="yin-figures">.*?</dl>')
    pairs = re.findall(r"<dt>([^<]+)</dt>\s*<dd>([^<]+)</dd>", figures)
    assert pairs == [("Sessions held", "2"), ("Families", "3"), ("Children", "44"), ("Adults", "19")]


def test_up_to_today_line(admin_client, december):
    full_year(admin_client)
    session_on(3, 1, year=2025)
    session_on(12, 20)
    html = get(admin_client).content.decode()
    assert '<p class="yin-upto">Up to today; 1 more session is planned this year.</p>' in html
    session_on(12, 27)
    session_on(12, 30, cancelled_at=timezone.now())  # cancelled: not planned
    html = get(admin_client).content.decode()
    assert '<p class="yin-upto">Up to today; 2 more sessions are planned this year.</p>' in html
    assert "Up to today" not in get(admin_client, "?year=2025").content.decode()
    Session.objects.filter(starts_at__gte=local(2026, 12, 17)).delete()
    assert "Up to today" not in get(admin_client).content.decode()


def months_of(html):
    chart = part(html, r'<ol class="yin-chart" role="list">.*?</ol>')
    return re.findall(r"<li>.*?</li>", chart, re.S)


def test_chart_has_twelve_months(admin_client, december):
    html = full_year(admin_client).content.decode()
    rows = months_of(html)
    assert len(rows) == 12
    labels = [re.search(r'<span class="yin-m" aria-hidden="true">([^<]+)</span>', row).group(1) for row in rows]
    assert labels[:4] == ["Jan", "Feb", "Mar", "Apr"]
    values = [re.search(r'<span class="yin-v" aria-hidden="true">([^<]+)</span>', row).group(1) for row in rows]
    assert values == ["–", "–", "42", "21", "–", "–", "–", "–", "–", "–", "–", "–"]
    sentences = [re.search(r'<span class="visually-hidden">([^<]+)</span>', row).group(1) for row in rows]
    assert sentences[0] == "January: no sessions"
    assert sentences[2] == "March: 42 people, 30 children and 12 adults"
    assert sentences[3] == "April: 21 people, 14 children and 7 adults"
    assert sentences[11] == "December: no sessions"


def test_chart_widths(admin_client, december):
    html = full_year(admin_client).content.decode()
    rows = months_of(html)
    march = re.findall(r'<span class="yin-seg yin-(c|a)" style="width:(\d+)%"></span>', rows[2])
    april = re.findall(r'<span class="yin-seg yin-(c|a)" style="width:(\d+)%"></span>', rows[3])
    assert march == [("c", "71"), ("a", "29")]  # the largest month fills the track
    assert april == [("c", "33"), ("a", "17")]  # 21 of 42: half
    assert '<span class="yin-track" aria-hidden="true"></span>' in rows[0]


def test_chart_month_with_sessions_but_nobody(admin_client, december):
    session_on(2, 7)
    came(session_on(3, 14), adults=1, children=1)
    rows = months_of(get(admin_client).content.decode())
    assert '<span class="yin-v" aria-hidden="true">0</span>' in rows[1]
    assert "February: 0 people, 0 children and 0 adults" in rows[1]
    assert "yin-seg" not in rows[1]


def test_chart_sentences_count_in_words(admin_client, december):
    session_on(2, 7)  # nobody came
    came(session_on(3, 14), adults=1, children=0)
    came(session_on(4, 11), adults=0, children=1)
    came(session_on(5, 9), adults=1, children=1)
    came(session_on(6, 6), adults=2, children=2)
    rows = months_of(get(admin_client).content.decode())
    sentences = [re.search(r'<span class="visually-hidden">([^<]+)</span>', row).group(1) for row in rows[1:6]]
    assert sentences == [
        "February: 0 people, 0 children and 0 adults",
        "March: 1 person, 0 children and 1 adult",
        "April: 1 person, 1 child and 0 adults",
        "May: 2 people, 1 child and 1 adult",
        "June: 4 people, 2 children and 2 adults",
    ]


def test_chart_is_announced_as_a_list():
    # Safari drops the list role of a list styled without bullets.
    assert '<ol class="yin-chart" role="list">' in TEMPLATE.read_text(encoding="utf-8")


def test_chart_widths_are_integers_in_german(admin_client, settings, december):
    settings.LANGUAGE_CODE = "de"
    came(session_on(3, 14), adults=1, children=7)
    came(session_on(4, 11), adults=3, children=0)
    html = get(admin_client, HTTP_ACCEPT_LANGUAGE="de").content.decode()
    widths = re.findall(r'style="width:([^"]*)"', html)
    assert widths and all(re.fullmatch(r"\d+%", w) for w in widths)


@pytest.mark.parametrize("adults, children, largest, widths", [
    (12, 30, 42, (29, 71)),  # the largest month: 100
    (7, 14, 42, (17, 33)),
    (0, 0, 42, (0, 0)),
    (0, 5, 10, (0, 50)),
    (5, 0, 10, (50, 0)),
    (1, 999, 1000, (1, 99)),  # a part that is there is never 0 wide
    (999, 1, 1000, (99, 1)),
    (1, 0, 1000, (1, 0)),
    (1, 1, 1000, (1, 1)),
    (1, 2, 3, (33, 67)),
])
def test_bar_widths(adults, children, largest, widths):
    from signups.year import bar_widths
    assert bar_widths(adults, children, largest) == widths


def test_legend(admin_client, december):
    html = full_year(admin_client).content.decode()
    legend = part(html, r'<ul class="yin-legend" aria-hidden="true">.*?</ul>')
    assert re.findall(r'<li><span class="yin-swatch yin-seg yin-(c|a)"></span>([^<]+)</li>', legend) == [
        ("c", "Children"), ("a", "Adults"),
    ]
    assert html.index("People per month</h2>") < html.index('class="yin-legend"') < html.index('class="yin-chart"')


def test_best_attended_on_the_page(admin_client, december):
    html = full_year(admin_client).content.decode()
    best = part(html, r'<ol class="yin-best">.*?</ol>')
    items = re.findall(r"<li>.*?</li>", best, re.S)
    march = Session.objects.get(title="Kerzenziehen")
    assert f'<a href="{reverse("admin:signups_session_change", args=[march.pk])}">Kerzenziehen</a>' in items[0]
    assert "March 14, 2026" in text(items[0])
    assert text(items[0]).endswith("42 of 50 places")
    assert text(items[1]).endswith("21 people")
    assert "Best attended</h2>" in html


def test_best_attended_one_person(admin_client, december):
    came(session_on(3, 14), adults=1, children=0)
    best = part(get(admin_client).content.decode(), r'<ol class="yin-best">.*?</ol>')
    assert text(best).endswith("1 person")


def test_best_attended_full_and_overfull(admin_client, december):
    """More people than places (a lowered maximum, a sign-up confirmed by hand) is not
    "41 of 30 places"."""
    came(session_on(3, 14, title="Overfull", max_people=30), adults=11, children=30)
    came(session_on(4, 11, title="Full", max_people=20), adults=5, children=15)
    best = part(get(admin_client).content.decode(), r'<ol class="yin-best">.*?</ol>')
    items = [text(item) for item in re.findall(r"<li>.*?</li>", best, re.S)]
    assert items[0].startswith("Overfull") and items[0].endswith("41 people (maximum 30)")
    assert items[1].startswith("Full") and items[1].endswith("20 of 20 places")
    assert "of 30 places" not in best


def test_best_attended_absent_when_nobody_came(admin_client, december):
    session_on(3, 14)
    html = get(admin_client).content.decode()
    assert "Best attended" not in html and 'class="yin-best"' not in html


def test_small_print(admin_client, december):
    s = session_on(3, 14, max_people=40)
    came(s, adults=10, children=20)
    came(s, no_show=True)
    came(s, status=Signup.Status.CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    session_on(4, 1, cancelled_at=timezone.now())
    session_on(4, 2, cancelled_at=timezone.now())
    small = part(get(admin_client).content.decode(), r'<ul class="yin-small">.*?</ul>')
    assert re.findall(r"<li>([^<]+)</li>", small) == [
        "Cancelled sessions: 2", "Late cancellations: 1", "No-shows: 1", "Places taken: 75%",
    ]


def test_the_percent_sign_is_the_translators_choice():
    # German writes "75 %"; the msgid is "%(share)s%%".
    content = TEMPLATE.read_text(encoding="utf-8")
    assert "{% blocktranslate with share=data.share %}{{ share }}%{% endblocktranslate %}" in content


def test_footnote(admin_client, december):
    html = get(admin_client).content.decode()
    assert '<p class="yin-note">Families are counted by email address, entries without one by name.</p>' in html


def test_print_and_csv_buttons(admin_client, december):
    session_on(3, 14, year=2025)
    html = get(admin_client, "?year=2025").content.decode()
    tools = part(html, r'<p class="yin-tools">.*?</p>')
    button = re.search(r"<button[^>]*>([^<]*)</button>", tools)
    assert button.group(1) == "Print"
    assert "data-print" in button.group(0) and "hidden" in button.group(0) and 'type="button"' in button.group(0)
    assert '<a class="button" href="?year=2025&amp;format=csv">Download as CSV</a>' in tools
    assert "window.print()" in html


def test_typed_in_text_is_escaped(admin_client, december):
    came(session_on(3, 14, title="Fun <b>games</b>", place="Hall <b>B</b>"), adults=1, children=1)
    html = get(admin_client).content.decode()
    assert "<b>" not in html
    assert "Fun &lt;b&gt;games&lt;/b&gt;" in html


def test_no_names_or_emails(admin_client, december):
    s = session_on(3, 14)
    came(s, name="Anna Beispiel", email="anna.beispiel@example.ch")
    came(s, name="Beat Muster", email="", manual=True)
    for query in ("", "?format=csv"):
        body = get(admin_client, query).content.decode("utf-8-sig")
        assert "Anna" not in body and "Beat" not in body and "example.ch" not in body


def test_template_loads_nothing_from_other_servers():
    content = re.sub(r"\{\{.*?\}\}", "", TEMPLATE.read_text(encoding="utf-8"))
    assert "http://" not in content and "https://" not in content


# ---- Colours (§8.6) ----

ACCENTS = ["#1f6f5c", "#ffcc00", "#ffffff", "#000000", "#d62828", "#1d4ed8", "#808080"]


@pytest.mark.parametrize("accent", ACCENTS)
def test_chart_colours_stand_out_and_differ(accent):
    from theming.palette import _luminance, contrast
    from theming.theme import ADMIN_DARK_BACKGROUNDS, ADMIN_LIGHT_BACKGROUNDS, theme_from
    from theming.models import Appearance
    from signups.year import chart_colours

    colours = chart_colours(theme_from(Appearance(accent=accent)))
    for mode, backgrounds in (("light", ADMIN_LIGHT_BACKGROUNDS[:2]), ("dark", ADMIN_DARK_BACKGROUNDS[:2])):
        children, adults = getattr(colours, f"{mode}_children"), getattr(colours, f"{mode}_adults")
        for colour in (children, adults):
            assert re.fullmatch(r"#[0-9a-f]{6}", colour)
            assert all(contrast(colour, bg) >= 3.0 for bg in backgrounds), (mode, colour)
        assert contrast(children, adults) >= 2.2, (mode, children, adults)
        assert _luminance(children) < _luminance(adults)  # children are the darker tone


def test_chart_colours_follow_the_formula():
    from theming.palette import BLACK, WHITE, contrast, lift_until, mix, step_until
    from theming.theme import current_theme
    from signups.year import chart_colours

    theme = current_theme()
    colours = chart_colours(theme)
    assert colours.light_children == step_until(theme.light.accent, BLACK, ("#ffffff", "#f8f8f8"), 7.0)
    lighter = [mix(WHITE, colours.light_children, 0.02 * k) for k in range(1, 51)]
    k = lighter.index(colours.light_adults)
    assert any(contrast(lighter[k + 1], bg) < 3.0 for bg in ("#ffffff", "#f8f8f8"))  # the lightest
    # Lifted in the club's hue and chroma, not stepped towards white (Ruling 4761f).
    assert colours.dark_adults == lift_until(theme.dark.accent, ("#121212", "#212121"), 7.0)
    darker = [mix(BLACK, colours.dark_adults, 0.02 * k) for k in range(1, 51)]
    k = darker.index(colours.dark_children)
    assert any(contrast(darker[k + 1], bg) < 3.0 for bg in ("#121212", "#212121"))  # the darkest


@pytest.mark.parametrize("accent, before", [("#1f3a5f", "#9aafcc"), ("#6b2d5c", "#cd9ec0"), ("#7a1f2b", "#dd9a9d"),
                                            ("#1f6f5c", "#83b7a9"), ("#d62828", "#f88e8a")])
def test_the_dark_bars_keep_the_club_colours_hue(accent, before):
    """Ruling 4761f: the dark adults' bar is the club's dark colour lifted to 7:1 on the card and the
    track in its hue and chroma, as the dark link is (Ruling 4701); a step towards white greyed it
    (navy's #9aafcc kept two thirds of its chroma); the chroma is less only where the sRGB gamut ends
    (a bright red at lightness .76). The children's bar steps down from it as before."""
    from signups.year import chart_colours
    from tests.test_dark_band import hue_apart
    from theming.models import Appearance
    from theming.palette import _oklch, _srgb, contrast
    from theming.theme import ADMIN_DARK_BACKGROUNDS, theme_from

    theme = theme_from(Appearance(accent=accent))
    adults = chart_colours(theme).dark_adults
    assert adults != before
    assert all(contrast(adults, bg) >= 7.0 for bg in ADMIN_DARK_BACKGROUNDS[:2])
    lightness, chroma, hue = _oklch(adults)
    own_lightness, own_chroma, own_hue = _oklch(theme.dark.accent)
    assert hue_apart(hue, own_hue) <= 1 and lightness > own_lightness
    assert chroma >= 0.99 * own_chroma - 0.002 or _srgb(lightness, own_chroma, own_hue) is None
    assert _oklch(before)[1] < 0.9 * own_chroma


def page_css(html):
    return re.search(r'<style id="yin-css">(.*?)</style>', html, re.S).group(1)


def test_chart_colours_in_the_page(admin_client, december):
    from theming.theme import current_theme
    from signups.year import chart_colours

    c = chart_colours(current_theme())
    css = re.sub(r"\s+", " ", page_css(get(admin_client).content.decode()))
    light = f"--yin-a:{c.light_adults};--yin-c:{c.light_children};"
    dark = f"--yin-a:{c.dark_adults};--yin-c:{c.dark_children};"
    assert f".yin{{{light}}}" in css
    assert f'@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]) .yin{{{dark}}}}}' in css
    assert f'html[data-theme="dark"] .yin{{{dark}}}' in css
    assert ".yin-c { background: var(--yin-c); }" in css and ".yin-a { background: var(--yin-a); }" in css


def test_chart_colours_change_with_the_club_colour(admin_client, december):
    from theming.models import Appearance
    before = page_css(get(admin_client).content.decode())
    appearance = Appearance.load()
    appearance.accent = "#d62828"
    appearance.save()
    assert page_css(get(admin_client).content.decode()) != before


# ---- Print (Ruling 189, §8.7) ----

def template_css():
    content = TEMPLATE.read_text(encoding="utf-8")
    style = re.search(r'<style id="yin-css">(.*?)</style>', content, re.S).group(1)
    return re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", style, flags=re.S))


def print_block(css):
    return re.search(r"@media print \{(.*)\}\s*$", css.strip()).group(1)


def test_one_a4_page_without_the_admin_around_it():
    css = template_css()
    assert "@page { size: A4; margin: 15mm; }" in css
    assert css.rstrip().endswith("}")
    assert css.index("@page") > css.index(".yin-chart")  # last in the style
    block = print_block(css)
    hidden = re.search(r"([^{}]*)\{ display: none !important; \}", block).group(1)
    for selector in ("#header", ".breadcrumbs", "#nav-sidebar", "#toggle-nav-sidebar",
                     ".skip-to-content-link", "#footer", ".messagelist", ".yin-nav", ".yin-tools"):
        assert selector in [s.strip() for s in hidden.split(",")], selector
    # Django's rules are "#container > .main" and ".main.shifted > #nav-sidebar + .content"
    # (room for the sidebar): plain ".main" or ".content" would lose to them.
    assert "#container > .main { display: block; }" in block
    assert ".main > #nav-sidebar + .content, .main.shifted > #nav-sidebar + .content { max-width: none; }" in block
    assert ".content #content { padding: 0; }" in block
    assert "html, body, #container { height: auto; }" in block  # no empty second page
    assert "html, body { background: #fff !important; color: #000 !important; }" in block
    assert ".yin-club { display: block; }" in block
    assert re.search(r"\.yin-seg \{ -webkit-print-color-adjust: exact; print-color-adjust: exact; \}", block)
    assert "break-inside: avoid;" in block


def test_print_forces_the_light_colours(admin_client, december):
    from theming.theme import current_theme
    from signups.year import chart_colours

    c = chart_colours(current_theme())
    css = re.sub(r"\s+", " ", page_css(get(admin_client).content.decode()))
    block = print_block(css)
    light = re.search(r"(?:^| )\.yin \{([^}]*)\}", block).group(1)
    for declaration in ("--body-bg: #fff;", "--body-fg: #000;", "--body-quiet-color: #444;",
                        "--border-color: #999;", "--darkened-bg: #f8f8f8;",
                        f"--yin-a: {c.light_adults} !important;", f"--yin-c: {c.light_children} !important;"):
        assert declaration in light, declaration


def test_club_name_shows_only_in_print():
    css = template_css()
    assert ".yin-club { display: none;" in css


# ---- CSV (§8.8) ----

def rows_of(response):
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";"))


def test_csv(admin_client, december):
    full_year(admin_client)
    came(Session.objects.get(title="Ostereier"), no_show=True)
    r = get(admin_client, "?format=csv")
    assert r["Content-Type"] == "text/csv; charset=utf-8"
    assert r["Content-Disposition"] == 'attachment; filename="year-in-numbers-2026.csv"'
    assert r.content.startswith("﻿".encode())
    assert rows_of(r) == [
        ["date", "title", "place", "families", "adults", "children", "no_shows", "maximum"],
        ["2026-03-14 14:00", "Kerzenziehen", "Turnhalle", "2", "12", "30", "0", "50"],
        ["2026-04-11 14:00", "Ostereier", "Wald", "1", "7", "14", "1", ""],
    ]


def test_csv_for_a_chosen_and_an_empty_year(admin_client, december):
    session_on(3, 14, year=2025, title="Last year")
    r = get(admin_client, "?year=2025&format=csv")
    assert r["Content-Disposition"] == 'attachment; filename="year-in-numbers-2025.csv"'
    assert [row[1] for row in rows_of(r)[1:]] == ["Last year"]
    r = get(admin_client, "?year=junk&format=csv")
    assert r["Content-Disposition"] == 'attachment; filename="year-in-numbers-2026.csv"'
    assert rows_of(r) == [["date", "title", "place", "families", "adults", "children", "no_shows", "maximum"]]


def test_csv_cells_cannot_run_as_formulas(admin_client, december):
    session_on(3, 14, title="=SUM(A1)", place="+41 Hall")
    row = rows_of(get(admin_client, "?format=csv"))[1]
    assert row[1:3] == ["'=SUM(A1)", "'+41 Hall"]


# ---- Speed (Ruling 190) ----

def queries(client, query=""):
    with CaptureQueriesContext(connection) as ctx:
        assert get(client, query).status_code == 200
    return [q["sql"] for q in ctx]


@pytest.mark.parametrize("query", ["", "?format=csv"])
def test_query_count_does_not_grow_with_sign_ups(admin_client, december, query):
    first, second = session_on(3, 14), session_on(4, 11)
    came(first)
    came(second)
    queries(admin_client, query)  # warm the caches
    two = queries(admin_client, query)
    for i in range(14):
        came(first, email=f"a{i}@example.ch")
        came(second, email="", name=f"Family {i}", manual=True)
    thirty = queries(admin_client, query)
    assert len(thirty) == len(two)
    ours = [q for q in thirty if '"signups_session"' in q or '"signups_signup"' in q]
    assert len(ours) == 4


def test_the_query_count_test_has_thirty_families(admin_client, december):
    first, second = session_on(3, 14), session_on(4, 11)
    for i in range(15):
        came(first, email=f"a{i}@example.ch")
        came(second, email="", name=f"Family {i}", manual=True)
    assert data_of(get(admin_client)).families == 30


# ---- Entry points (§8.9) ----

YEAR_LINK = f'<a href="{URL}">Year in numbers</a>'


def admin_page(client, url):
    r = client.get(url, **EN)
    assert r.status_code == 200
    return r.content.decode()


@pytest.mark.parametrize("with_sessions", [True, False])
def test_coming_up_links_to_the_year_after_the_programme(admin_client, with_sessions):
    if with_sessions:
        make_session(title="Soon")
    html = admin_page(admin_client, "/admin/")
    panel = part(html, r'<section class="module coming-up".*?</section>')
    paragraph = f'<p class="cu-year">{YEAR_LINK}</p>'
    assert re.search(r'<p class="cu-print">.*?</p>\s*' + re.escape(paragraph) + r'\s*<p class="cu-feed">', panel, re.S)
    assert (
        ".coming-up .cu-year{padding:.6rem .75rem;margin:0;border-top:1px solid var(--hairline-color)}"
        ".coming-up .cu-print+.cu-year{border-top:0;padding-top:0}"
    ) in html


def test_session_list_object_tool_after_penalties(admin_client):
    html = admin_page(admin_client, reverse("admin:signups_session_changelist"))
    tools = part(html, r'<ul class="object-tools">.*?</ul>')
    items = re.findall(r'<li>\s*<a href="([^"]+)"', tools)
    # Django's «Add session» first, the list's main button (Ruling 4506).
    assert items[:4] == [reverse("admin:signups_session_add"), reverse("admin:signups_session_programme"),
                         reverse("admin:signups_penalties"), URL]
    assert f"<li>{YEAR_LINK}</li>" in tools


@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_organisers_who_may_open_it_see_the_links(client, codename):
    staff(client, codename)
    assert YEAR_LINK in admin_page(client, "/admin/")
    assert f"<li>{YEAR_LINK}</li>" in admin_page(client, reverse("admin:signups_session_changelist"))


def test_others_do_not_see_the_link(client):
    staff(client, "view_signup")
    assert URL not in admin_page(client, "/admin/")
