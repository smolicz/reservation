import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import translation

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def url(s):
    return reverse("admin:signups_session_attendance", args=[s.pk])


def test_sorted_confirmed_only_totals_and_pending(admin_client):
    s = make_session(title="Play", place="Hall")
    make_signup(s, name="Bert", adults=2, children=1)
    make_signup(s, name="anna", adults=1, children=3)
    make_signup(s, name="Pending Pete", status=Signup.Status.PENDING)
    make_signup(s, name="Cancelled Cara", status=Signup.Status.CANCELLED)
    r = admin_client.get(url(s), **EN)
    assert r.status_code == 200
    assert [x.name for x in r.context["rows"]] == ["anna", "Bert"]
    assert (r.context["adults"], r.context["children"], r.context["total"]) == (3, 4, 7)
    assert r.context["pending_count"] == 1
    html = r.content.decode()
    assert html.index("anna") < html.index("Bert")
    assert "Pending Pete" not in html and "Cancelled Cara" not in html
    assert "1 sign-up is still waiting for confirmation." in html
    assert "data-print" in html and "Hall" in html


def test_empty_state(admin_client):
    s = make_session()
    html = admin_client.get(url(s), **EN).content.decode()
    assert "Nobody has signed up yet." in html
    assert "<table class=\"attendance-table\"" not in html
    assert "waiting for confirmation" not in html


def test_staff_without_permission_gets_403(client):
    u = User.objects.create_user("staffer", password="x", is_staff=True)
    client.force_login(u)
    assert client.get(url(make_session())).status_code == 403


def test_staff_with_view_permission_ok(client):
    u = User.objects.create_user("viewer", password="x", is_staff=True)
    u.user_permissions.add(Permission.objects.get(codename="view_session", content_type__app_label="signups"))
    client.force_login(u)
    assert client.get(url(make_session())).status_code == 200


def test_anonymous_redirects_to_login(client):
    r = client.get(url(make_session()))
    assert r.status_code == 302 and "login" in r["Location"]


def test_unknown_session_404(admin_client):
    assert admin_client.get(reverse("admin:signups_session_attendance", args=[99999])).status_code == 404


def test_change_page_has_link_add_page_not(admin_client):
    s = make_session()
    change = admin_client.get(reverse("admin:signups_session_change", args=[s.pk])).content.decode()
    assert url(s) in change
    add = admin_client.get(reverse("admin:signups_session_add")).content.decode()
    assert "attendance" not in add


def test_change_only_staff_ok(client):
    u = User.objects.create_user("editor", password="x", is_staff=True)
    u.user_permissions.add(Permission.objects.get(codename="change_session", content_type__app_label="signups"))
    client.force_login(u)
    assert client.get(url(make_session())).status_code == 200


def test_header_lines(admin_client):
    from django.utils import timezone
    from django.utils.dateformat import format as dformat
    from django.utils.formats import date_format

    s = make_session(title="Play", place="Hall")
    make_signup(s, name="Bert", adults=2, children=1)
    html = admin_client.get(url(s), **EN).content.decode()
    start, end = timezone.localtime(s.starts_at), timezone.localtime(s.ends_at)
    with translation.override("en"):
        line = (
            f"{dformat(start, 'l')}, {date_format(start, 'DATE_FORMAT')}, "
            f"{start:%H:%M}–{end:%H:%M}"
        )
    assert line in html
    assert "Hall" in html
    assert "Adults: 2 · Children: 1 · Total: 3" in html
    assert "<h1>Attendance list</h1>" in html and "<h2>Play</h2>" in html  # Ruling 3127


def test_names_with_accents_sort_with_their_letter(admin_client):
    s = make_session()
    for name in ("Manage Me", "Bert", "Ärger Ömer", "anna", "Zoë", "Émile"):
        make_signup(s, name=name)
    r = admin_client.get(url(s), **EN)
    assert [x.name for x in r.context["rows"]] == [
        "anna", "Ärger Ömer", "Bert", "Émile", "Manage Me", "Zoë",
    ]


def test_print_button_appears_only_with_javascript(admin_client):
    html = admin_client.get(url(make_session()), **EN).content.decode()
    assert '<button type="button" class="button" data-print hidden>' in html
    assert 'removeAttribute("hidden")' in html


def test_printing_hides_the_sidebar_and_its_toggle(admin_client):
    html = admin_client.get(url(make_session()), **EN).content.decode()
    print_css = html.split("@media print{", 1)[1].split("</style>", 1)[0]
    assert "#toggle-nav-sidebar" in print_css and "#nav-sidebar" in print_css


def test_printing_uses_the_full_page_width_and_black_totals(admin_client):
    html = admin_client.get(url(make_session()), **EN).content.decode()
    print_css = html.split("@media print{", 1)[1].split("</style>", 1)[0]
    # Django's nav_sidebar.css keeps room for the hidden sidebar unless reset.
    assert ".main.shifted > #nav-sidebar + .content" in print_css
    assert "max-width:none" in print_css
    # The totals row must not keep the admin's (possibly dark-mode) text colour on paper.
    assert ".attendance-table tfoot th,.attendance-table tfoot td{color:#000}" in print_css
