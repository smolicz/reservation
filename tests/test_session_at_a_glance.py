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
PLACES = ["max_people", "fee_text"]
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
