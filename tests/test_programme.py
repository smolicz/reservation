"""The printable programme: the coming sessions on an A4 sheet for the notice board."""
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import timezone

from signups.models import Session
from tests.factories import make_session

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
URL = "/admin/signups/session/programme/"
TEMPLATE = Path(__file__).resolve().parent.parent / "signups/templates/admin/signups/programme.html"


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
def english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"


def get(client, query="", **extra):
    return client.get(URL + query, **{**EN, **extra})


# ---- URL, permissions, method, language ----

def test_url():
    assert reverse("admin:signups_session_programme") == URL


def test_anonymous_goes_to_the_admin_login(client):
    for method in (client.get, client.post):
        r = method(URL)
        assert r.status_code == 302
        assert r["Location"].startswith(reverse("admin:login"))


def test_staff_without_session_permission_gets_403(client):
    assert get(staff(client, "view_signup")).status_code == 403


@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_view_or_change_permission_is_enough(client, codename):
    assert get(staff(client, codename)).status_code == 200


def test_get_only(admin_client):
    assert admin_client.post(URL).status_code == 405
    assert admin_client.head(URL).status_code == 200


def test_poster_rule_is_shared():
    from signups.poster import may_see_sessions

    class FakeUser:
        def __init__(self, *perms):
            self.perms = perms

        def has_perm(self, perm):
            return perm in self.perms

    assert may_see_sessions(FakeUser("signups.view_session"))
    assert may_see_sessions(FakeUser("signups.change_session"))
    assert not may_see_sessions(FakeUser("signups.view_signup"))


@pytest.mark.parametrize("language", ["en", "de"])
def test_language_is_the_installation_language(admin_client, settings, freeze, language):
    settings.LANGUAGE_CODE = language
    freeze(2026, 12, 16, 9, 0)
    make_session(starts_at=local(2027, 1, 9, 14, 0), ends_at=local(2027, 1, 9, 16, 0))
    r = get(admin_client)  # an English browser
    html = r.content.decode()
    assert f'<html lang="{language}"' in html
    assert r["Content-Language"] == language
    month = {"en": "January 2027", "de": "Januar 2027"}[language]
    assert f">{month}</h2>" in html
    if language == "de":
        assert "January" not in html and "December" not in html
        assert "Dezember 2026 – Februar 2027" in html


# ---- The period and the sessions in it ----

def titles(response):
    return [s.title for _month, rows in response.context["groups"] for s in rows]


@pytest.mark.parametrize("today, months, first, last, end", [
    ((2026, 12, 16), 3, (2026, 12, 1), (2027, 2, 1), (2027, 3, 1)),
    ((2026, 12, 16), 6, (2026, 12, 1), (2027, 5, 1), (2027, 6, 1)),
    ((2026, 12, 31), 1, (2026, 12, 1), (2026, 12, 1), (2027, 1, 1)),
    ((2026, 10, 1), 3, (2026, 10, 1), (2026, 12, 1), (2027, 1, 1)),
    ((2026, 7, 31), 6, (2026, 7, 1), (2026, 12, 1), (2027, 1, 1)),
    ((2026, 11, 30), 3, (2026, 11, 1), (2027, 1, 1), (2027, 2, 1)),
    ((2027, 1, 1), 1, (2027, 1, 1), (2027, 1, 1), (2027, 2, 1)),
])
def test_period_month_arithmetic(today, months, first, last, end):
    from datetime import date

    from signups.programme import period
    start, final, until = period(date(*today), months)
    assert (start, final) == (date(*first), date(*last))
    assert until == local(*end)  # midnight, local time: the exclusive end


@pytest.mark.parametrize("query, months", [
    ("", 3), ("?months=1", 1), ("?months=3", 3), ("?months=6", 6),
    ("?months=2", 3), ("?months=abc", 3), ("?months=", 3), ("?months=6.0", 3),
    ("?months=-1", 3), ("?months=99999999999999999999", 3), ("?months=%206", 3),
])
def test_months_parameter(admin_client, query, months):
    r = get(admin_client, query)
    assert r.status_code == 200
    assert r.context["months"] == months


@pytest.mark.parametrize("months, last_day", [(1, (2026, 12, 31)), (3, (2027, 2, 28)), (6, (2027, 5, 31))])
def test_last_day_is_in_the_next_is_out(admin_client, freeze, months, last_day):
    freeze(2026, 12, 16, 9, 0)
    y, m, d = last_day
    late = local(y, m, d, 23, 30)
    after = local(y, m, d, 23, 30) + timedelta(hours=1)  # 00:30 the next day
    make_session(title="Last evening", starts_at=late, ends_at=late + timedelta(minutes=20))
    make_session(title="Just after", starts_at=after, ends_at=after + timedelta(hours=1))
    assert titles(get(admin_client, f"?months={months}")) == ["Last evening"]


def test_today_running_and_later_are_in_ended_and_cancelled_out(admin_client, freeze):
    freeze(2026, 12, 16, 15, 0)
    make_session(title="Ended this morning", starts_at=local(2026, 12, 16, 9, 0), ends_at=local(2026, 12, 16, 10, 0))
    make_session(title="Running now", starts_at=local(2026, 12, 16, 14, 0), ends_at=local(2026, 12, 16, 16, 0))
    make_session(title="Tonight", starts_at=local(2026, 12, 16, 19, 0), ends_at=local(2026, 12, 16, 21, 0))
    make_session(title="Camp since yesterday", starts_at=local(2026, 12, 15, 10, 0), ends_at=local(2026, 12, 17, 11, 0))
    make_session(
        title="Cancelled", starts_at=local(2026, 12, 20, 14, 0), ends_at=local(2026, 12, 20, 16, 0),
        cancelled_at=timezone.now(),
    )
    example = make_session(title="Example one", starts_at=local(2026, 12, 21, 14, 0), ends_at=local(2026, 12, 21, 16, 0))
    Session.objects.filter(pk=example.pk).update(is_example=True)
    assert titles(get(admin_client)) == ["Camp since yesterday", "Running now", "Tonight", "Example one"]


def test_grouped_by_month_in_order(admin_client, freeze, english):
    from datetime import date
    freeze(2026, 12, 16, 9, 0)
    same = local(2027, 1, 9, 14, 0)
    make_session(title="Feb", starts_at=local(2027, 2, 3, 10, 0), ends_at=local(2027, 2, 3, 12, 0))
    make_session(title="Jan B", starts_at=same, ends_at=same + timedelta(hours=1))
    make_session(title="Jan C", starts_at=same, ends_at=same + timedelta(hours=2))  # same start: by pk
    make_session(title="Dec", starts_at=local(2026, 12, 31, 23, 30), ends_at=local(2027, 1, 1, 1, 0))
    make_session(title="Jan A", starts_at=local(2027, 1, 1, 0, 30), ends_at=local(2027, 1, 1, 2, 0))
    r = get(admin_client)
    groups = [(month, [s.title for s in rows]) for month, rows in r.context["groups"]]
    assert groups == [
        (date(2026, 12, 1), ["Dec"]),
        (date(2027, 1, 1), ["Jan A", "Jan B", "Jan C"]),
        (date(2027, 2, 1), ["Feb"]),
    ]
    html = r.content.decode()
    headings = re.findall(r"<h2[^>]*>([^<]+)</h2>", html)
    assert headings == ["December 2026", "January 2027", "February 2027"]
    rows = re.findall(r'<h3[^>]*>(?:<span class="ex">[^<]*</span> )?([^<]+)</h3>', html)
    assert rows == ["Dec", "Jan A", "Jan B", "Jan C", "Feb"]


def test_a_session_running_since_before_the_period_is_under_its_first_month(admin_client, freeze, english):
    # Ruling 231: a "November 2026" heading on a sheet for December to February confused.
    from datetime import date
    freeze(2026, 12, 16, 9, 0)
    make_session(title="Lager", starts_at=local(2026, 11, 28, 10, 0), ends_at=local(2026, 12, 20, 16, 0))
    make_session(title="Since yesterday", starts_at=local(2026, 12, 15, 10, 0), ends_at=local(2026, 12, 17, 11, 0))
    make_session(title="Later", starts_at=local(2026, 12, 18, 10, 0), ends_at=local(2026, 12, 18, 12, 0))
    r = get(admin_client)
    groups = [(month, [s.title for s in rows]) for month, rows in r.context["groups"]]
    assert groups == [(date(2026, 12, 1), ["Lager", "Since yesterday", "Later"])]
    html = r.content.decode()
    assert re.findall(r"<h2[^>]*>([^<]+)</h2>", html) == ["December 2026"]
    assert "November" not in html
    # The badge shows day and month, so it does not read as 28 December.
    assert (
        '<time datetime="2026-11-28T10:00:00+01:00" class="dt since"><span class="vh">Saturday, Nov. 28, 2026</span>'
        '<span class="wd" aria-hidden="true">Sat</span><span class="day" aria-hidden="true">28/11</span></time>'
    ) in html
    # Started this month: the day number alone is right.
    assert (
        '<time datetime="2026-12-15T10:00:00+01:00" class="dt"><span class="vh">Tuesday, Dec. 15, 2026</span>'
        '<span class="wd" aria-hidden="true">Tue</span><span class="day" aria-hidden="true">15</span></time>'
    ) in html
    assert html.count('class="dt since"') == 1


def test_one_query_for_the_sessions(admin_client, freeze):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    freeze(2026, 12, 16, 9, 0)

    def queries():
        with CaptureQueriesContext(connection) as ctx:
            assert get(admin_client).status_code == 200
        return [q["sql"] for q in ctx]

    make_session(starts_at=local(2026, 12, 17, 10, 0), ends_at=local(2026, 12, 17, 12, 0))
    queries()  # warm the caches
    one = queries()
    for i in range(29):
        start = local(2026, 12, 18, 10, 0) + timedelta(days=2 * i)
        make_session(title=f"Session {i}", starts_at=start, ends_at=start + timedelta(hours=2))
    thirty = queries()
    assert len(thirty) == len(one)
    session_queries = [q for q in thirty if '"signups_session"' in q]
    assert len(session_queries) == 1
    sql = session_queries[0]
    assert "JOIN" not in sql and "signups_sessionpicture" not in sql and '"description"' not in sql
    assert re.search(r'ORDER BY .*"starts_at" ASC, .*"id" ASC', sql)
    assert sum(len(rows) for _m, rows in get(admin_client).context["groups"]) == 30


# ---- The sheet ----

def set_club_name(name):
    from theming.models import Appearance
    appearance = Appearance.load()
    appearance.club_name = name
    appearance.save()


def one_row(html):
    return re.search(r"<li>.*?</li>", html, re.S).group(0)


def meta(html):
    inner = re.search(r'<p class="meta">(.*?)</p>', html, re.S).group(1)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", inner)).strip()


def test_structure_and_headings(admin_client, freeze, english):
    set_club_name("Elternverein Sonnenberg")
    freeze(2026, 12, 16, 9, 0)
    make_session(title="Kerzenziehen", starts_at=local(2026, 12, 19, 14, 0), ends_at=local(2026, 12, 19, 16, 30))
    make_session(title="Schlitteln", starts_at=local(2027, 1, 9, 13, 0), ends_at=local(2027, 1, 9, 16, 0))
    html = get(admin_client).content.decode()
    assert "<title>Programme – Elternverein Sonnenberg</title>" in html
    main = re.search(r'<main class="sheet roomy">(.*)</main>', html, re.S).group(1)
    assert re.findall(r"<h1[^>]*>([^<]*)</h1>", main) == ["Programme"]
    assert '<p class="period">December 2026 – February 2027</p>' in main
    assert '<header class="bar">' in main and "Elternverein Sonnenberg" in main
    sections = re.findall(r'<section aria-labelledby="([^"]+)">\s*<h2 id="([^"]+)">', main)
    assert sections == [("month-2026-12", "month-2026-12"), ("month-2027-01", "month-2027-01")]
    assert main.count("<ul>") == 2 and main.count("<li>") == 2
    assert re.search(r"<h3>Kerzenziehen</h3>", main)
    # The foot comes last on the sheet.
    assert re.search(r'<footer class="foot">.*</footer>\s*$', main, re.S)
    assert main.index("Schlitteln") < main.index('<footer class="foot">')


def test_one_month_shows_one_month_in_the_period(admin_client, freeze, english):
    freeze(2026, 12, 16, 9, 0)
    html = get(admin_client, "?months=1").content.decode()
    assert '<p class="period">December 2026</p>' in html


def test_date_block(admin_client, freeze, english):
    freeze(2026, 12, 16, 9, 0)
    make_session(starts_at=local(2027, 1, 9, 14, 0), ends_at=local(2027, 1, 9, 16, 30))  # a Saturday
    row = one_row(get(admin_client).content.decode())
    assert (
        '<time datetime="2027-01-09T14:00:00+01:00" class="dt"><span class="vh">Saturday, Jan. 9, 2027</span>'
        '<span class="wd" aria-hidden="true">Sat</span><span class="day" aria-hidden="true">9</span></time>'
    ) in row


def test_date_block_in_german(admin_client, freeze, settings):
    settings.LANGUAGE_CODE = "de"
    freeze(2026, 12, 16, 9, 0)
    make_session(starts_at=local(2027, 1, 9, 14, 0), ends_at=local(2027, 1, 9, 16, 30))
    row = one_row(get(admin_client).content.decode())
    assert '<span class="vh">Samstag, 9. Januar 2027</span><span class="wd" aria-hidden="true">Sa</span>' in row


def test_meta_line_with_and_without_fee(admin_client, freeze, english):
    freeze(2026, 12, 16, 9, 0)
    make_session(
        place="Turnhalle Schulhaus Sonnenberg", fee_text="CHF 5 per child",
        starts_at=local(2027, 1, 9, 14, 0), ends_at=local(2027, 1, 9, 16, 30),
    )
    html = get(admin_client).content.decode()
    assert meta(html) == "14:00–16:30 · Turnhalle Schulhaus Sonnenberg · CHF 5 per child"
    # Each part on its own, so the paper can cut the place and the fee each with its own
    # ellipsis and never the time (Rulings 229, 233).
    assert (
        '<p class="meta"><span class="time">14:00–16:30</span>'
        '<span class="place"> · Turnhalle Schulhaus Sonnenberg</span>'
        '<span class="fee"> · CHF 5 per child</span></p>'  # the fee: the part a tight sheet leaves out
    ) in html
    Session.objects.update(fee_text="")
    assert meta(get(admin_client).content.decode()) == "14:00–16:30 · Turnhalle Schulhaus Sonnenberg"


def test_end_on_another_day_shows_its_weekday_and_day(admin_client, freeze, english):
    # Ruling 230: "Sun 11:00" alone read as the same weekend's Sunday, whichever it was. Since
    # round 74 the programme writes the range as every page does (Rulings 2927, 2950j): the next
    # day by its weekday, which can only be the day after the date beside it.
    freeze(2026, 12, 16, 9, 0)
    make_session(place="Hut", starts_at=local(2027, 1, 9, 14, 0), ends_at=local(2027, 1, 10, 11, 0))
    assert meta(get(admin_client).content.decode()) == "14:00–Sun 11:00 · Hut"


def test_a_stay_of_a_week_shows_which_saturday_it_ends(admin_client, freeze, english):
    freeze(2026, 12, 16, 9, 0)
    make_session(place="Hut", starts_at=local(2027, 1, 2, 14, 0), ends_at=local(2027, 1, 9, 11, 0))
    html = get(admin_client).content.decode()
    assert '<span class="wd" aria-hidden="true">Sat</span><span class="day" aria-hidden="true">2</span>' in html
    assert meta(html) == "14:00–Sat 9 Jan 11:00 · Hut"  # two days or more: the end's date (Ruling 2927)


def test_end_after_midnight_is_another_day(admin_client, freeze, settings):
    settings.LANGUAGE_CODE = "de"
    freeze(2026, 12, 16, 9, 0)
    make_session(place="Hut", starts_at=local(2027, 1, 9, 22, 0), ends_at=local(2027, 1, 10, 0, 30))
    # The German short weekday (Ruling 2927).
    assert meta(get(admin_client).content.decode()) == "22:00–So 00:30 · Hut"


def test_example_is_marked(admin_client, freeze, english):
    freeze(2026, 12, 16, 9, 0)
    make_session(title="Real one", starts_at=local(2026, 12, 20, 10, 0), ends_at=local(2026, 12, 20, 12, 0))
    example = make_session(title="Sample one", starts_at=local(2026, 12, 21, 10, 0), ends_at=local(2026, 12, 21, 12, 0))
    Session.objects.filter(pk=example.pk).update(is_example=True)
    html = get(admin_client).content.decode()
    assert '<h3><span class="ex">Example</span> Sample one</h3>' in html
    assert "<h3>Real one</h3>" in html
    assert html.count('class="ex"') == 1


def test_empty_period(admin_client, freeze, english):
    set_club_name("Elternverein Sonnenberg")
    freeze(2026, 12, 16, 9, 0)
    make_session(starts_at=local(2027, 3, 1, 10, 0), ends_at=local(2027, 3, 1, 12, 0))  # after the period
    r = get(admin_client)
    html = r.content.decode()
    assert r.context["groups"] == []
    assert '<p class="empty">No sessions in this period.</p>' in html
    assert "<section" not in html and "<h2" not in html and "<li>" not in html
    assert '<header class="bar">' in html
    assert re.search(r'<svg[^>]*class="qr"', html)
    assert "All sessions and sign-up" in html


def test_foot_qr_encodes_exactly_the_home_page(admin_client, english):
    from signups.qr import qr_modules, qr_svg
    r = get(admin_client)
    html = r.content.decode()
    assert str(r.context["qr"]) == str(qr_svg("https://club.example/"))
    foot = re.search(r'<footer class="foot">.*?</footer>', html, re.S).group(0)
    assert str(qr_svg("https://club.example/")) in foot
    modules = qr_modules("https://club.example/")
    ratio = f"{(modules + 8) / modules:.4f}"
    assert r.context["qr_ratio"] == ratio
    assert (
        f'<div class="qr-box" role="img" aria-label="QR code: link to the home page" style="--qr-ratio:{ratio}">'
    ) in foot
    assert "All sessions and sign-up" in foot
    assert ">club.example<" in foot
    assert "https://" not in re.sub(r"<svg.*?</svg>", "", html, flags=re.S)


def test_printed_address_keeps_port_and_path(admin_client, settings):
    from signups.qr import qr_svg
    settings.SITE_URL = "http://localhost:8000"
    r = get(admin_client)
    assert r.context["home_address"] == "localhost:8000"
    assert str(r.context["qr"]) == str(qr_svg("http://localhost:8000/"))
    settings.SITE_URL = "https://example.org/club"
    r = get(admin_client)
    assert r.context["home_address"] == "example.org/club"
    assert str(r.context["qr"]) == str(qr_svg("https://example.org/club/"))


def test_qr_ratio_has_a_decimal_point_in_german(admin_client, settings):
    settings.LANGUAGE_CODE = "de"
    html = get(admin_client).content.decode()
    assert re.search(r'--qr-ratio:\d\.\d{4}"', html)


def test_club_name_in_the_foot(admin_client, english):
    set_club_name("Elternverein Sonnenberg")
    foot = re.search(r'<footer class="foot">.*?</footer>', get(admin_client).content.decode(), re.S).group(0)
    assert "Elternverein Sonnenberg" in foot


def test_everything_typed_in_is_escaped(admin_client, freeze, english):
    set_club_name("<b>Club</b> & Co")
    freeze(2026, 12, 16, 9, 0)
    make_session(
        title="Fun <b>games</b>", place="Hall <b>B</b>", fee_text="CHF <b>5</b>",
        starts_at=local(2026, 12, 20, 10, 0), ends_at=local(2026, 12, 20, 12, 0),
    )
    html = get(admin_client).content.decode()
    assert "<b>" not in html
    assert "<title>Programme – &lt;b&gt;Club&lt;/b&gt; &amp; Co</title>" in html
    assert "Fun &lt;b&gt;games&lt;/b&gt;" in html
    assert "Hall &lt;b&gt;B&lt;/b&gt;" in html
    assert "CHF &lt;b&gt;5&lt;/b&gt;" in html


def test_toolbar(admin_client, english):
    html = get(admin_client, "?months=6").content.decode()
    nav = re.search(r'<nav class="toolbar" aria-label="Programme">(.*?)</nav>', html, re.S).group(1)
    assert f'<a href="{reverse("admin:index")}">Back to the start page</a>' in nav
    assert '<span id="period-label" class="vh">Period</span>' in nav
    group = re.search(r'<div class="periods" role="group" aria-labelledby="period-label">(.*?)</div>', nav, re.S).group(1)
    links = re.findall(r'<a href="([^"]+)"([^>]*)>([^<]+)</a>', group)
    assert [(href, text) for href, _attrs, text in links] == [
        ("?months=1", "1 month"), ("?months=3", "3 months"), ("?months=6", "6 months"),
    ]
    assert [attrs.strip() for _href, attrs, _text in links] == ["", "", 'aria-current="page"']
    button = re.search(r"<button[^>]*data-print[^>]*>([^<]*)</button>", nav)
    assert "hidden" in button.group(0) and button.group(1) == "Print"


def test_the_toolbar_follows_the_page_and_the_sheet_the_installation(admin_client, english):
    # Rulings 2903, 2924: the organiser's own words in the page's language, not printed.
    r = get(admin_client, "?months=6", HTTP_ACCEPT_LANGUAGE="de")
    html = r.content.decode()
    assert '<html lang="en"' in html and "<h1>Programme</h1>" in html and r["Content-Language"] == "en"
    nav = re.search(r'<nav class="toolbar"[^>]*>.*?</nav>', html, re.S).group(0)
    assert nav.startswith('<nav class="toolbar" lang="de" aria-label="Programm">')
    for german in ("Zurück zur Übersicht", ">Zeitraum<", ">1 Monat<", ">6 Monate<", ">Drucken</button>"):
        assert german in nav, german
    assert "Back to the start page" not in html


def test_the_toolbar_has_no_lang_of_its_own_when_the_languages_agree(admin_client, english):
    html = get(admin_client).content.decode()
    assert '<nav class="toolbar" aria-label="Programme">' in html


def test_default_period_is_marked_current(admin_client, english):
    html = get(admin_client, "?months=junk").content.decode()
    assert re.findall(r'<a href="(\?months=\d)" aria-current="page">', html) == ["?months=3"]


def test_logo_in_the_header_bar(admin_client, english):
    from theming.models import Appearance
    appearance = Appearance.load()
    appearance.club_name = "Elternverein"
    appearance.logo_type = "image/png"
    appearance.save()
    html = get(admin_client).content.decode()
    bar = re.search(r'<header class="bar">(.*?)</header>', html, re.S).group(1)
    assert re.search(r'<span class="logo"><img src="/brand/logo\?v=[^"]+" alt="Elternverein"></span>', bar)


def test_standalone_and_light_only(admin_client):
    from theming.theme import current_theme
    r = get(admin_client)
    html = r.content.decode()
    assert "site.css" not in html and "admin/css" not in html
    assert "prefers-color-scheme" not in html
    assert r.context["theme_css"] == current_theme().css_for_mode("light")
    assert "color-scheme:light;" in html


# ---- Density and paper ----

def test_density_constants():
    from signups.programme import COMPACT_MAX, LONG_TITLE, ROOMY_MAX, density
    assert (ROOMY_MAX, COMPACT_MAX, LONG_TITLE) == (8, 14, 70)
    assert [density(n) for n in (0, 1, 8, 8.5, 9, 14, 14.5, 15, 40)] == [
        "roomy", "roomy", "roomy", "compact", "compact", "compact", "tight", "tight", "tight",
    ]


# The review's title: two lines in roomy and compact rows.
LONG = "Familien-Waldtag mit Znüni, Feuerstelle, Geschichtenzelt und Spielen für Kinder ab drei Jahren"
FIRST_DAYS = [local(2026, 12, 17, 10, 0)] + [local(2027, m, 4, 10, 0) for m in range(1, 6)]


def rows(count, months=1, title="Play afternoon"):
    """`count` sessions in the first `months` months of a six-month period, one a day."""
    for i in range(count):
        start = FIRST_DAYS[i % months] + timedelta(days=i // months)
        make_session(title=title, starts_at=start, ends_at=start + timedelta(hours=2))


def density_of(client):
    r = get(client, "?months=6")
    name = r.context["density"]
    assert f'<main class="sheet {name}">' in r.content.decode()
    return name


@pytest.mark.parametrize("count, name", [(8, "roomy"), (9, "compact"), (14, "compact"), (15, "tight")])
def test_density_class_by_number_of_rows(admin_client, freeze, count, name):
    # One-line titles in one month: each row counts one.
    freeze(2026, 12, 16, 9, 0)
    rows(count)
    assert density_of(admin_client) == name


@pytest.mark.parametrize("long, short, name", [
    (5, 0, "roomy"),     # 7.5
    (5, 1, "compact"),   # 8.5
    (9, 0, "compact"),   # 13.5
    (9, 1, "tight"),     # 14.5
    (14, 0, "tight"),    # the review's 14 compact rows with two-line titles: 21
])
def test_a_long_title_counts_one_and_a_half_rows(admin_client, freeze, long, short, name):
    # Ruling 232: two-line titles pushed a row and the foot onto page 2.
    assert len(LONG) > 70
    freeze(2026, 12, 16, 9, 0)
    rows(long, title=LONG)
    rows(short)
    assert density_of(admin_client) == name


# Ruling 247: 70 letters in capitals print as wide as about 78 lower-case ones and wrap in
# compact rows; 80 letters with many narrow ones print as about 64 and do not.
CAPITALS = "WALDWEIHNACHT MIT MUSIK, GESCHICHTEN UND GUETZLI FÜR GROSS UND KLEIN!!"
NARROW = "Lieder, Licht und Zvieri: ein stiller Abend für die Kleinen, die Eltern und alle"


def test_title_width_counts_wide_letters_more_and_narrow_ones_less():
    from signups.programme import title_width
    assert len(CAPITALS) == 70 and len(NARROW) == 80
    assert title_width("x" * 10) == 10  # an average lower-case letter counts one
    assert title_width("ABCÄ") == pytest.approx(4 * 1.3)  # capitals
    assert title_width("mwMW") == pytest.approx(4 * 1.6)  # the widest letters
    assert title_width("il I.,!") == pytest.approx(7 * 0.5)  # the narrowest, and the space
    assert title_width("frt-()") == pytest.approx(6 * 0.7)
    assert title_width(CAPITALS) > 70 > title_width(NARROW)
    assert title_width(LONG) > 70


@pytest.mark.parametrize("title, name", [
    ("x" * 70, "roomy"), ("x" * 71, "compact"), (CAPITALS, "compact"), (NARROW, "roomy"),
])
def test_a_long_title_is_wider_than_70_lower_case_letters(admin_client, freeze, title, name):
    freeze(2026, 12, 16, 9, 0)
    rows(7)
    rows(1, title=title)
    assert density_of(admin_client) == name


def test_fourteen_rows_in_capitals_step_down_to_tight(admin_client, freeze):
    # They counted as one row each and spilled onto page 2 in compact rows.
    freeze(2026, 12, 16, 9, 0)
    rows(14, title=CAPITALS)
    assert density_of(admin_client) == "tight"


@pytest.mark.parametrize("count, months, name", [
    (7, 3, "roomy"),     # 7 + 2 × 0.5
    (8, 2, "compact"),   # 8.5
    (13, 3, "compact"),  # 14
    (14, 2, "tight"),    # 14.5
    (6, 6, "compact"),   # 8.5
])
def test_each_month_heading_after_the_first_counts_half_a_row(admin_client, freeze, count, months, name):
    freeze(2026, 12, 16, 9, 0)
    rows(count, months)
    assert density_of(admin_client) == name


def test_the_reviews_roomy_sheet_steps_down(admin_client, freeze):
    # 8 rows with long titles over four months put the foot alone on page 2: 12 + 1.5.
    freeze(2026, 12, 16, 9, 0)
    rows(8, months=4, title=LONG)
    assert density_of(admin_client) == "compact"


def test_a_session_running_since_last_month_adds_no_heading(admin_client, freeze):
    freeze(2026, 12, 16, 9, 0)
    make_session(starts_at=local(2026, 11, 28, 10, 0), ends_at=local(2026, 12, 20, 16, 0))
    rows(7)
    assert density_of(admin_client) == "roomy"  # 8 rows under one heading


# ---- Ruling 246: the QR code goes first when tight rows do not fit one page ----

def test_tight_rows_constant():
    from signups.programme import TIGHT_MAX, tight_rows
    assert TIGHT_MAX == 28.5
    month = [object()] * 8
    assert tight_rows([(None, month)] * 3) == 24 + 3 * 1.5  # each month heading counts 1.5


@pytest.mark.parametrize("count, months, first", [
    (24, 2, False),  # 24 + 2 × 1.5 = 27
    (25, 2, False),  # 28
    (26, 2, True),   # 29
    (24, 3, False),  # 28.5: measured 5 mm to spare
    (25, 3, True),   # 29.5: the foot went alone onto page 2
    (19, 6, False),  # 28
    (20, 6, True),   # 29
])
def test_the_qr_code_goes_first_when_the_rows_do_not_fit_one_page(admin_client, freeze, count, months, first):
    freeze(2026, 12, 16, 9, 0)
    rows(count, months)
    r = get(admin_client, "?months=6")
    assert r.context["density"] == "tight"
    assert r.context["qr_first"] is first


def sheet_of(html):
    return re.search(r'<main class="sheet [a-z]+">(.*)</main>', html, re.S).group(1)


def test_a_long_sheet_has_the_qr_block_below_the_period(admin_client, freeze, english):
    set_club_name("Elternverein Sonnenberg")
    freeze(2026, 12, 16, 9, 0)
    rows(30, 3)
    main = sheet_of(get(admin_client).content.decode())
    assert main.count("<footer") == 1 and main.count("</footer>") == 1
    period, foot, first_month = (
        main.index('<p class="period">'), main.index('<footer class="foot first">'), main.index("<section"),
    )
    assert period < foot < first_month
    block = re.search(r'<footer class="foot first">.*?</footer>', main, re.S).group(0)
    assert re.search(r'<div class="qr-box" role="img" aria-label="QR code: link to the home page"', block)
    assert '<svg' in block and "All sessions and sign-up" in block
    assert ">club.example<" in block
    assert "Elternverein Sonnenberg" in block
    assert re.search(r"</section>\s*$", main)  # the rows end the sheet


@pytest.mark.parametrize("count", [0, 3, 24])
def test_a_sheet_that_fits_keeps_the_foot_at_the_bottom(admin_client, freeze, count):
    freeze(2026, 12, 16, 9, 0)
    rows(count, 3)
    r = get(admin_client, "?months=6")
    assert r.context["qr_first"] is False
    main = sheet_of(r.content.decode())
    assert 'class="foot first"' not in main
    assert re.search(r'<footer class="foot">.*</footer>\s*$', main, re.S)


def test_the_last_page_never_holds_a_row_alone():
    # Measured in Chrome: 27 tight rows with the QR code first left the last row alone on
    # page 2; a last month of one row moved there alone with its heading.
    css = template_css()
    assert (
        "section:last-of-type li:last-child, section:last-of-type:has(li:only-child) "
        "{ break-before: avoid; }"
    ) in css


def test_the_qr_block_at_the_top_is_a_little_smaller():
    css = template_css()
    block = rule(css, ".foot.first")
    assert "margin: 4mm 0 0;" in block and "padding: 0 0 3mm;" in block
    assert "border-top: 0;" in block and "border-bottom: 1px solid var(--border);" in block
    box = rule(css, ".first .qr-box")
    assert "width: 22mm;" in box and "height: 22mm;" in box
    assert "font-size: 1.125rem;" in rule(css, ".first .cta")


def template_css():
    text = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", text, flags=re.S))


def test_paper_is_a4_and_the_toolbar_does_not_print():
    css = template_css()
    assert "@page { size: A4; margin: 15mm }" in css
    print_block = re.search(r"@media print \{(.*?\}) \}", css).group(1)
    assert ".toolbar { display: none !important; }" in print_block
    sheet = re.search(r"\.sheet \{([^}]*)\}", print_block).group(1)
    assert "height: auto;" in sheet and "padding: 0;" in sheet and "box-shadow: none;" in sheet


def test_wide_screen_shows_the_page_and_grows_with_a_long_list():
    css = template_css()
    wide = re.search(r"@media screen and \(min-width: 53rem\) \{ \.sheet \{([^}]*)\} \}", css).group(1)
    assert "min-height: 296mm;" in wide and "padding: 15mm;" in wide
    assert "overflow" not in wide and re.search(r"(?<!min-)height", wide) is None
    first_sheet_rule = re.search(r"\.sheet \{([^}]*)\}", css).group(1)
    assert "display: block;" in first_sheet_rule and "overflow" not in first_sheet_rule


def line_limits(css):
    """The rules that hold on paper and in the on-screen preview of it."""
    return re.search(r"@media print, \(min-width: 40\.01rem\) \{(.*?\}) \}", css).group(1)


def rule(css, selector):
    """The declarations of the rule for exactly this selector."""
    return re.search(r"(?:^|\} )" + re.escape(selector) + r" \{([^}]*)\}", css).group(1)


def test_rows_never_split_and_month_headings_stay_with_their_rows():
    css = template_css()
    assert "li, .foot { break-inside: avoid; }" in css
    assert re.search(r"(^|[ ,])h2 \{[^}]*break-after: avoid;", css)
    assert "h3 { -webkit-line-clamp: 2; }" in line_limits(css)


def test_the_time_stays_whole_and_the_place_and_the_fee_are_cut_each_on_its_own():
    # Rulings 229 and 233: the details were clamped to one line as a whole, so a long
    # place hid the fee. Now the time never shrinks, and the place and the fee each end
    # in an ellipsis of their own; the fee keeps up to 40 % of the line.
    limits = line_limits(template_css())
    assert "-webkit-line-clamp: 1" not in limits
    meta = rule(limits, ".meta")
    assert "display: flex;" in meta and "white-space: nowrap;" in meta
    assert "flex: none;" in rule(limits, ".time")
    place, fee = rule(limits, ".place"), rule(limits, ".fee")
    for part in (place, fee):
        assert "min-width: 0;" in part and "overflow: hidden;" in part and "text-overflow: ellipsis;" in part
    assert "flex: 0 1 auto;" in place
    assert "flex: 1 0 40%;" in fee and "max-width: max-content;" in fee


def test_tight_rows_give_the_title_its_own_ellipsis_and_keep_the_time():
    # Ruling 229: tight rows cut the whole line at its end, so a long title hid the time
    # and the place. The title now keeps about 45 % of the line (only its own length when
    # shorter, more when the details are short) and ends in its own ellipsis.
    css = template_css()
    assert ".tight h3, .tight .meta { display: inline;" in css  # phones: one flowing line
    assert ".tight .fee { display: none; }" in css
    limits = line_limits(css)
    text = rule(limits, ".tight .text")
    assert "display: flex;" in text and "white-space: nowrap;" in text and "ellipsis" not in text
    title = rule(limits, ".tight h3")
    assert "flex: 1 0 45%;" in title and "max-width: max-content;" in title and "min-width: 0;" in title
    assert "overflow: hidden;" in title and "text-overflow: ellipsis;" in title
    meta = rule(limits, ".tight .meta")
    assert "display: flex;" in meta and "flex: 0 1 auto;" in meta and "min-width: 0;" in meta


def test_visible_qr_code_is_28mm_wide():
    css = template_css()
    # The box is the visible code; the symbol with its quiet zone is scaled up around it,
    # so the white margin adds no spacing and does not count when Chrome decides whether
    # the foot still fits the page (a transform does not change the layout).
    box = re.search(r"\.qr-box \{([^}]*)\}", css).group(1)
    assert "width: 28mm;" in box and "height: 28mm;" in box and "margin" not in box
    qr = re.search(r"\.qr \{([^}]*)\}", css).group(1)
    assert "width: 100%;" in qr and "height: 100%;" in qr
    assert "transform: scale(var(--qr-ratio));" in qr
    # Clipped at the foot's edge, a large quiet zone cannot paint over the foot's top line.
    foot = " ".join(re.findall(r"\.foot \{([^}]*)\}", css))
    assert "padding-top: 4mm;" in foot and "overflow: clip;" in foot


def test_template_loads_nothing_from_other_servers():
    text = re.sub(r"\{\{.*?\}\}", "", TEMPLATE.read_text(encoding="utf-8"))
    assert "http://" not in text and "https://" not in text


# ---- Entry points ----

PRINT_LINK = f'<a href="{URL}">Print programme</a>'


def admin_page(client, url):
    r = client.get(url, **EN)
    assert r.status_code == 200
    return r.content.decode()


@pytest.mark.parametrize("with_sessions", [True, False])
def test_coming_up_links_to_the_programme(admin_client, english, with_sessions):
    if with_sessions:
        make_session(title="Soon")
    html = admin_page(admin_client, "/admin/")
    paragraph = f'<p class="cu-print">{PRINT_LINK}</p>'
    assert paragraph in html
    panel = re.search(r'<section class="module coming-up".*?</section>', html, re.S).group(0)
    assert paragraph in panel
    list_end = panel.index("</ul>") if with_sessions else panel.index('class="cu-empty"')
    assert list_end < panel.index(paragraph) < panel.index('class="cu-feed"')
    assert ".coming-up .cu-print{padding:.6rem .75rem;margin:0;border-top:1px solid var(--hairline-color)}" in html


@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_organisers_who_may_open_it_see_the_links(client, english, codename):
    staff(client, codename)
    assert PRINT_LINK in admin_page(client, "/admin/")
    assert f"<li>{PRINT_LINK}</li>" in admin_page(client, reverse("admin:signups_session_changelist"))


def test_others_do_not_see_the_link(client, english):
    staff(client, "view_signup")
    assert URL not in admin_page(client, "/admin/")


def test_session_list_object_tool_before_penalties(admin_client, english):
    html = admin_page(admin_client, reverse("admin:signups_session_changelist"))
    tools = re.search(r'<ul class="object-tools">(.*?)</ul>', html, re.S).group(1)
    items = re.findall(r'<li>\s*<a href="([^"]+)"', tools)
    # Django's «Add session» first, the list's main button (Ruling 4506).
    assert items[:3] == [reverse("admin:signups_session_add"), URL, reverse("admin:signups_penalties")]


def test_object_tools_do_not_cover_the_title_on_wide_screens(admin_client, english):
    # Django floats the tools up onto the title's line; with three of them the German title
    # (then "Anlass zur Änderung auswählen", now "Anlass auswählen") ran under them on a
    # 1280 px screen.
    html = admin_page(admin_client, reverse("admin:signups_session_changelist"))
    css = re.sub(r"\s+", " ", html)
    rule = re.search(r"@media \(min-width: 768px\) \{ #content-main > \.object-tools \{([^}]*)\}", css)
    assert "float: none;" in rule.group(1) and "margin: 0 0 1rem;" in rule.group(1)
    assert "admin/css/changelists.css" in html  # Django's own styles are kept
