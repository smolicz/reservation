from unittest import mock

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def session_post(s, **changes):
    start, end = timezone.localtime(s.starts_at), timezone.localtime(s.ends_at)
    data = dict(
        title=s.title, description=s.description, place=s.place,
        starts_at_0=start.date(), starts_at_1=start.time(),
        ends_at_0=end.date(), ends_at_1=end.time(),
        fee_text=s.fee_text, max_people="", cutoff_hours=s.cutoff_hours,
        question=s.question,  # the form sends the box back as loaded (Ruling 1602)
    )
    data.update({
        "signups-TOTAL_FORMS": 0, "signups-INITIAL_FORMS": 0,
        "signups-MIN_NUM_FORMS": 0, "signups-MAX_NUM_FORMS": 1000,
    })
    data.update(changes)
    return data


def change_url(s):
    return reverse("admin:signups_session_change", args=[s.pk])


def test_change_page_shows_public_link_and_headcount(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    make_signup(s, adults=2, children=3)
    body = admin_client.get(change_url(s), **EN).content.decode()
    assert f"https://club.example/s/{s.public_id}/" in body
    # In the card above the form (Rulings 931, 934).
    assert (
        '5 signed up <span class="gl-sub"><span class="nowrap">2 adults</span>, '
        '<span class="nowrap">3 children</span></span>'
    ) in body


def test_session_can_be_created(admin_client):
    s = make_session()
    data = session_post(s, title="Brand new")
    r = admin_client.post(reverse("admin:signups_session_add"), data)
    assert r.status_code == 302
    assert Session.objects.filter(title="Brand new").exists() and mail.outbox == []


def test_moving_the_place_emails_confirmed_members_and_clears_late_flags(admin_client):
    s = make_session(place="Hall A")
    make_signup(s, email="in@example.ch")
    make_signup(s, email="gone@example.ch", status=Signup.Status.CANCELLED, late_cancel=True)
    r = admin_client.post(change_url(s), session_post(s, place="Hall B"))
    assert r.status_code == 302
    assert [m.to for m in mail.outbox] == [["in@example.ch"]]
    assert "Hall B" in mail.outbox[0].body
    assert not Signup.objects.filter(late_cancel=True).exists()


def test_editing_only_the_description_sends_nothing(admin_client):
    s = make_session()
    make_signup(s)
    r = admin_client.post(change_url(s), session_post(s, description="new"))
    assert r.status_code == 302
    s.refresh_from_db()
    assert s.description == "new" and mail.outbox == []


def test_failed_emails_are_reported_to_the_organiser(admin_client):
    s = make_session(place="Hall A")
    make_signup(s)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        r = admin_client.post(change_url(s), session_post(s, place="Hall B"), follow=True, **EN)
    assert "1 email could not be sent" in r.content.decode()


def test_cancel_action(admin_client):
    s = make_session()
    make_signup(s, email="in@example.ch")
    admin_client.post(
        reverse("admin:signups_session_changelist"),
        {"action": "cancel_sessions", "_selected_action": [s.pk], "post": "yes"},
    )
    s.refresh_from_db()
    assert s.is_cancelled and len(mail.outbox) == 1


def test_session_with_signups_cannot_be_deleted(admin_client):
    s = make_session()
    make_signup(s)
    r = admin_client.post(reverse("admin:signups_session_delete", args=[s.pk]), {"post": "yes"})
    assert r.status_code == 403 and Session.objects.filter(pk=s.pk).exists()


def test_bulk_delete_is_not_offered_for_sessions(admin_client):
    s = make_session()
    make_signup(s)
    admin_client.post(
        reverse("admin:signups_session_changelist"),
        {"action": "delete_selected", "_selected_action": [s.pk], "post": "yes"},
    )
    assert Session.objects.filter(pk=s.pk).exists()


def test_empty_session_can_be_deleted(admin_client):
    s = make_session()
    admin_client.post(reverse("admin:signups_session_delete", args=[s.pk]), {"post": "yes"})
    assert not Session.objects.filter(pk=s.pk).exists()


def test_manual_signup_is_confirmed_without_email_and_may_exceed_max(admin_client):
    s = make_session(max_people=1)
    r = admin_client.post(
        reverse("admin:signups_signup_add"),
        {"session": s.pk, "name": "Via WhatsApp", "email": "", "adults": 2, "children": 2,
         "status": Signup.Status.CONFIRMED},
    )
    assert r.status_code == 302
    su = Signup.objects.get()
    assert su.manual and su.status == Signup.Status.CONFIRMED and su.confirmed_at
    assert s.headcount() == (2, 2) and mail.outbox == []


def test_manual_signup_through_the_session_page(admin_client):
    s = make_session()
    data = session_post(s)
    data.update({
        "signups-TOTAL_FORMS": 1,
        "signups-0-name": "Inline", "signups-0-email": "", "signups-0-adults": 1,
        "signups-0-children": 2, "signups-0-status": Signup.Status.CONFIRMED,
    })
    r = admin_client.post(change_url(s), data)
    assert r.status_code == 302
    su = Signup.objects.get()
    assert su.manual and su.confirmed_at and s.headcount() == (1, 2)
    assert mail.outbox == []


def test_no_show_actions(admin_client):
    su = make_signup(make_session())
    cl = reverse("admin:signups_signup_changelist")
    admin_client.post(cl, {"action": "mark_no_show", "_selected_action": [su.pk]})
    su.refresh_from_db()
    assert su.no_show
    admin_client.post(cl, {"action": "clear_no_show", "_selected_action": [su.pk]})
    su.refresh_from_db()
    assert not su.no_show


def test_a_viewer_cannot_mark_no_shows(client):
    """Marking and clearing a no-show changes a sign-up: it needs the change permission,
    not only the view permission (Ruling 892)."""
    from django.contrib.auth.models import Permission, User

    viewer = User.objects.create_user("viewer", password="x", is_staff=True)
    viewer.user_permissions.add(Permission.objects.get(codename="view_signup", content_type__app_label="signups"))
    client.force_login(viewer)
    cl = reverse("admin:signups_signup_changelist")
    su = make_signup(make_session())
    page = client.get(cl, **EN).content.decode()
    assert "mark_no_show" not in page and "clear_no_show" not in page
    client.post(cl, {"action": "mark_no_show", "_selected_action": [su.pk]})
    su.refresh_from_db()
    assert not su.no_show
    Signup.objects.filter(pk=su.pk).update(no_show=True)
    client.post(cl, {"action": "clear_no_show", "_selected_action": [su.pk]})
    su.refresh_from_db()
    assert su.no_show


def test_admin_requires_login(client):
    assert client.get(reverse("admin:signups_session_changelist")).status_code == 302


def test_editing_a_cancelled_session_sends_nothing(admin_client):
    s = make_session(place="Hall A", cancelled_at=timezone.now())
    make_signup(s)
    admin_client.post(change_url(s), session_post(s, place="Hall B"))
    assert mail.outbox == []
