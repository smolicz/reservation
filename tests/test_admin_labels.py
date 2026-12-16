"""Every box in the organiser forms has a name a screen reader can say.

Django's split date/time widget shows "Date:" and "Time:" as bare text, and a
tabular inline has only column headings, so axe reported unlabelled fields.
"""
import re

import pytest
from django.urls import reverse

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def tag(page, element_id):
    return re.search(rf'<(?:input|select)[^>]*\bid="{element_id}"[^>]*>', page).group(0)


def label_of(page, element_id):
    found = re.search(r'aria-label="([^"]*)"', tag(page, element_id))
    return found and found.group(1)


@pytest.mark.parametrize("lang,expected", [
    (EN, {"starts_at_0": "Starts at, date", "starts_at_1": "Starts at, time",
          "ends_at_0": "Ends at, date", "ends_at_1": "Ends at, time"}),
    (DE, {"starts_at_0": "Beginn, Datum", "starts_at_1": "Beginn, Zeit",
          "ends_at_0": "Ende, Datum", "ends_at_1": "Ende, Zeit"}),
])
def test_date_and_time_boxes_are_named(admin_client, lang, expected):
    for url in (reverse("admin:signups_session_add"),
                reverse("admin:signups_session_change", args=[make_session().pk])):
        page = admin_client.get(url, **lang).content.decode()
        for suffix, name in expected.items():
            assert label_of(page, f"id_{suffix}") == name


def test_sign_up_table_cells_are_named(admin_client):
    s = make_session()
    make_signup(s, name="Anna")
    page = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **EN).content.decode()
    names = {
        "name": "Name", "email": "Email", "adults": "Adults", "children": "Children",
        "status": "Status", "late_cancel": "Late cancellation", "no_show": "Did not turn up",
    }
    for field, name in names.items():
        assert label_of(page, f"id_signups-0-{field}") == name
        # The blank row that "Add another" copies is named too.
        assert label_of(page, f"id_signups-__prefix__-{field}") == name


def test_sign_up_table_cells_are_named_in_german(admin_client):
    s = make_session()
    make_signup(s)
    page = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode()
    assert label_of(page, "id_signups-0-adults") == "Erwachsene"
    assert label_of(page, "id_signups-0-no_show") == "Nicht erschienen"


def test_sign_up_form_date_boxes_stay_as_they_were(admin_client):
    """The sign-up's own page has no editable date: nothing to name, nothing broken."""
    s = make_session()
    su = make_signup(s)
    r = admin_client.get(reverse("admin:signups_signup_change", args=[su.pk]), **EN)
    assert r.status_code == 200


def test_delete_boxes_in_the_sign_up_table_are_named(admin_client):
    s = make_session()
    make_signup(s)
    url = reverse("admin:signups_session_change", args=[s.pk])
    assert label_of(admin_client.get(url, **EN).content.decode(), "id_signups-0-DELETE") == "Delete"
    assert label_of(admin_client.get(url, **DE).content.decode(), "id_signups-0-DELETE") == "Löschen"


def test_login_page_has_a_main_heading(client):
    page = client.get(reverse("admin:login"), **EN).content.decode()
    assert re.search(r'<h1 id="site-name"><a href="/admin/">[^<]*</a></h1>', page)
    assert page.count("<h1") == 1


def test_other_pages_keep_the_club_name_out_of_the_heading_outline(admin_client):
    page = admin_client.get(reverse("admin:index"), **EN).content.decode()
    assert '<div id="site-name">' in page and '<h1 id="site-name">' not in page
