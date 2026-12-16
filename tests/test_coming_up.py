import re
from datetime import timedelta

import pytest
from django.contrib.auth.models import Permission, User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups.models import Session, Signup
from tests.factories import make_session, make_signup

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
INDEX = "/admin/"
pytestmark = pytest.mark.django_db


def staff_client(client, *codenames):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(*Permission.objects.filter(content_type__app_label="signups", codename__in=codenames))
    client.force_login(user)
    return client


def at(days):
    return (timezone.now() + timedelta(days=days)).replace(microsecond=0)


def page(client):
    response = client.get(INDEX, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_rows_are_in_date_order(admin_client):
    make_session(title="Later one", starts_at=at(9))
    make_session(title="Sooner one", starts_at=at(3))
    html = page(admin_client)
    assert "Coming up" in html
    assert html.index("Sooner one") < html.index("Later one")


def test_cancelled_and_ended_sessions_are_absent(admin_client):
    make_session(title="Cancelled one", cancelled_at=timezone.now())
    make_session(title="Ended one", starts_at=at(-3))
    make_session(title="Live one")
    html = page(admin_client)
    assert "Live one" in html
    assert "Cancelled one" not in html
    assert "Ended one" not in html


def test_only_the_next_five(admin_client):
    for i in range(7):
        make_session(title=f"Session number {i}", starts_at=at(i + 1))
    html = page(admin_client)
    assert "Session number 4" in html
    assert "Session number 5" not in html


def test_numbers(admin_client):
    s = make_session(title="Limited", max_people=20)
    make_signup(s, adults=8, children=5)
    make_signup(s, adults=1, children=1, status=Signup.Status.PENDING)
    make_signup(s, adults=1, children=0, status=Signup.Status.PENDING)
    make_session(title="Unlimited", max_people=None, starts_at=at(20))
    html = page(admin_client)
    assert "13 of 20 places taken" in html
    assert "2 sign-ups not yet confirmed" in html
    assert "0 signed up" in html
    assert s.places_left() == 7


def test_unlimited_shows_signed_up(admin_client):
    s = make_session(max_people=None)
    make_signup(s, adults=2, children=1)
    assert "3 signed up" in page(admin_client)


def test_overbooked_session_shows_true_count_and_full_bar(admin_client):
    s = make_session(max_people=4)
    make_signup(s, adults=3, children=3)
    html = page(admin_client)
    assert "6 of 4 places taken" in html
    assert "width:100%" in html


def test_staff_without_permission_do_not_see_it(client):
    html = page(staff_client(client, "view_signup"))
    assert "Coming up" not in html


def test_staff_who_may_change_sessions_see_it(client):
    # Django admin treats change as including view; so do the poster and attendance pages.
    make_session(title="Editable one")
    html = page(staff_client(client, "change_session"))
    assert "Coming up" in html and "Editable one" in html


def test_view_only_staff_see_it_without_add_link(client):
    make_session(title="Visible one")
    html = page(staff_client(client, "view_session"))
    assert "Visible one" in html
    assert reverse("admin:signups_session_add") not in html


def test_empty_state_offers_add_for_those_who_may(admin_client, client):
    html = page(admin_client)
    assert "No sessions coming up." in html
    assert reverse("admin:signups_session_add") in html
    html = page(staff_client(client, "view_session"))
    assert "No sessions coming up." in html
    assert reverse("admin:signups_session_add") not in html


def test_hostile_title_is_escaped(admin_client):
    make_session(title="<script>alert(1)</script>")
    html = page(admin_client)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_example_label(admin_client):
    s = make_session()
    type(s).objects.filter(pk=s.pk).update(is_example=True)
    assert "(Example)" in page(admin_client)


def test_links_and_share_anchor(admin_client):
    s = make_session()
    html = page(admin_client)
    change = reverse("admin:signups_session_change", args=[s.pk])
    assert f'href="{change}#share-heading"' in html
    assert reverse("admin:signups_session_poster", args=[s.pk]) in html
    assert reverse("admin:signups_session_attendance", args=[s.pk]) in html
    assert 'id="share-heading"' in admin_client.get(change, **EN).content.decode()


def count_queries(client):
    with CaptureQueriesContext(connection) as ctx:
        client.get(INDEX, **EN)
    return len(ctx)


def test_query_count_does_not_grow_with_sessions(admin_client):
    make_session(starts_at=at(1))
    count_queries(admin_client)  # warm the permission and content type caches
    one = count_queries(admin_client)
    for i in range(9):
        s = make_session(starts_at=at(i + 2))
        make_signup(s)
    assert count_queries(admin_client) == one


def test_title_links_to_the_session(admin_client):
    s = make_session(title="Linked title")
    html = page(admin_client)
    assert f'<a href="{reverse("admin:signups_session_change", args=[s.pk])}" class="cu-title" id="cu-title-{s.pk}">Linked title</a>' in html
    assert ">Open<" not in html


def test_date_reads_like_the_rest_of_the_site(admin_client, settings):
    settings.TIME_ZONE = "Europe/Zurich"
    make_session(starts_at=timezone.make_aware(timezone.datetime(2099, 1, 3, 10, 0)))  # a Saturday
    assert "Sat, Jan. 3, 2099, 10:00" in page(admin_client)  # Django's English DATE_FORMAT, as elsewhere
    german = admin_client.get(INDEX, HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert "Sa, 3. Januar 2099, 10:00" in german


def test_panel_sits_in_the_main_column_so_the_sidebar_lines_up(admin_client):
    make_session()
    html = page(admin_client)
    main = html.index('<div id="content-main">')
    assert main < html.index('class="module coming-up"') < html.index('id="content-related"')
    assert html.count('<div id="content-main">') == 1


def test_row_links_say_which_session_they_belong_to(admin_client):
    s = make_session(title="Named row")
    html = page(admin_client)
    assert f'id="cu-title-{s.pk}"' in html
    links = re.findall(r'<a href="[^"]+"([^>]*)>(Share|Poster|Attendance list|Copy)</a>', html)
    assert [name for _, name in links] == ["Share", "Poster", "Attendance list", "Copy"]
    assert all(f'aria-describedby="cu-title-{s.pk}"' in attrs for attrs, _ in links)


def test_sessions_at_the_same_minute_keep_a_stable_order(admin_client):
    when = at(30)
    first = make_session(title="Created first", starts_at=when)
    make_session(title="Created second", starts_at=when)
    html = page(admin_client)
    assert html.index("Created first") < html.index("Created second")
    assert first.pk < Session.objects.get(title="Created second").pk
    # SQLite happens to keep insertion order for ties; the query must not rely on it.
    with CaptureQueriesContext(connection) as queries:
        page(admin_client)
    overview = [q["sql"] for q in queries if "signups_signup" in q["sql"] and "LIMIT 5" in q["sql"]]
    assert overview and re.search(r'ORDER BY .*"starts_at" ASC, .*"id" ASC', overview[0])
