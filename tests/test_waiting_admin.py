"""Organisers' changes fill free places from the waiting list."""
from datetime import timedelta
from unittest import mock

import pytest
from django.contrib.messages import get_messages
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post

pytestmark = pytest.mark.django_db
CONFIRMED, WAITING, CANCELLED = Signup.Status.CONFIRMED, Signup.Status.WAITING, Signup.Status.CANCELLED


def status_of(signup):
    return Signup.objects.get(pk=signup.pk).status


def recipients():
    return [m.to for m in mail.outbox]


def notes(response) -> list[tuple[str, str]]:
    """The messages the organiser sees after the save, with their level."""
    return [(m.level_tag, str(m)) for m in get_messages(response.wsgi_request)]


def loaded_values(signup) -> dict:
    """What an organiser page shows of a sign-up, and carries hidden as it was loaded."""
    return {
        "name": signup.name, "email": signup.email, "adults": signup.adults,
        "children": signup.children, "status": signup.status,
        "late_cancel": signup.late_cancel, "no_show": signup.no_show,
    }


def row(index, signup, **changes):
    """One row of the sign-up table on the session page, as the browser posts it:
    the boxes with the organiser's changes, and hidden, the values the page was loaded with."""
    loaded = loaded_values(signup)
    shown = {"id": signup.pk, "session": signup.session_id, **loaded, **changes}
    data = {f"signups-{index}-{k}": v for k, v in shown.items() if v is not False}
    data.update({f"initial-signups-{index}-{k}": v for k, v in loaded.items()})
    return data


def table(*rows):
    data = {"signups-TOTAL_FORMS": len(rows), "signups-INITIAL_FORMS": len(rows)}
    for r in rows:
        data.update(r)
    return data


def full_session(**overrides):
    """A full session (max 4) with one confirmed party of 2 and one waiting party of 2."""
    s = make_session(max_people=4, **overrides)
    confirmed = make_signup(s, adults=1, children=1)
    other = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=1)
    return s, confirmed, other, waiting


# ---- the session page ----

def test_raising_the_maximum_moves_the_first_who_fits_up_without_a_changed_email(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    big = make_signup(s, status=WAITING, adults=2, children=2)
    small = make_signup(s, status=WAITING, adults=1, children=0)
    r = admin_client.post(change_url(s), session_post(s, max_people=3), **EN)
    assert r.status_code == 302
    assert status_of(small) == CONFIRMED and status_of(big) == WAITING
    assert recipients() == [[small.email]]
    assert "changed" not in mail.outbox[0].subject.lower()


def test_changing_the_place_and_the_maximum_sends_both_emails(admin_client):
    s = make_session(max_people=2, place="Hall A")
    confirmed = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=1)
    admin_client.post(change_url(s), session_post(s, max_people=4, place="Hall B"), **EN)
    assert status_of(waiting) == CONFIRMED
    # "changed" goes to both families, "moved up" to the waiting one.
    assert sorted(m.to[0] for m in mail.outbox) == sorted([confirmed.email, waiting.email, waiting.email])


def test_saving_without_free_places_moves_nobody(admin_client):
    s, *_, waiting = full_session()
    admin_client.post(change_url(s), session_post(s, max_people=4, description="x"), **EN)
    assert status_of(waiting) == WAITING and mail.outbox == []


def test_deregistering_in_the_table_moves_the_waiting_family_up(admin_client):
    s, confirmed, other, waiting = full_session()
    data = session_post(s, max_people=4)
    data.update(table(row(0, confirmed, status=CANCELLED), row(1, other), row(2, waiting)))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert status_of(confirmed) == CANCELLED and status_of(waiting) == CONFIRMED
    assert recipients() == [[waiting.email]]


def test_deleting_in_the_table_moves_the_waiting_family_up(admin_client):
    s, confirmed, other, waiting = full_session()
    data = session_post(s, max_people=4)
    data.update(table(row(0, confirmed, DELETE="on"), row(1, other), row(2, waiting)))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert not Signup.objects.filter(pk=confirmed.pk).exists()
    assert status_of(waiting) == CONFIRMED and recipients() == [[waiting.email]]


def test_a_failing_notifier_shows_the_could_not_be_sent_warning(admin_client):
    s, confirmed, other, waiting = full_session()
    data = session_post(s, max_people=4)
    data.update(table(row(0, confirmed, status=CANCELLED), row(1, other), row(2, waiting)))
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        r = admin_client.post(change_url(s), data, follow=True, **EN)
    assert status_of(waiting) == CONFIRMED
    assert "1 email could not be sent" in r.content.decode()


def test_both_failures_are_counted_in_one_warning(admin_client):
    s = make_session(max_people=2, place="Hall A")
    make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING, adults=1, children=1)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        r = admin_client.post(change_url(s), session_post(s, max_people=4, place="Hall B"), follow=True, **EN)
    assert "3 emails could not be sent" in r.content.decode()


def test_an_organiser_setting_waiting_by_hand_sets_and_clears_waiting_since(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, adults=1, children=1)
    data = session_post(s, max_people=2)
    data.update(table(row(0, Signup.objects.exclude(pk=su.pk).get()), row(1, su, status=WAITING)))
    admin_client.post(change_url(s), data, **EN)
    su.refresh_from_db()
    assert su.status == WAITING and su.waiting_since is not None
    data = session_post(s, max_people=2)
    data.update(table(row(0, Signup.objects.exclude(pk=su.pk).get()), row(1, su, status=CANCELLED)))
    admin_client.post(change_url(s), data, **EN)
    su.refresh_from_db()
    assert su.status == CANCELLED and su.waiting_since is None


def test_the_organiser_sees_who_moved_up_in_queue_order(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    now = timezone.now()
    second = make_signup(s, status=WAITING, name="Brun", adults=1, children=0, waiting_since=now)
    first = make_signup(
        s, status=WAITING, name="Amrein", adults=1, children=0, email="",
        waiting_since=now - timedelta(hours=1),
    )
    r = admin_client.post(change_url(s), session_post(s, max_people=4), **EN)
    assert status_of(first) == CONFIRMED and status_of(second) == CONFIRMED
    assert ("info", "Moved up from the waiting list: Amrein, Brun.") in notes(r)


def test_a_save_that_moves_nobody_up_says_nothing_about_it(admin_client):
    s, *_ = full_session()
    r = admin_client.post(change_url(s), session_post(s, max_people=4, description="x"), **EN)
    assert not any("Moved up" in text for _level, text in notes(r))


def test_lowering_the_maximum_below_a_waiting_party_warns_the_organiser(admin_client):
    s = make_session(max_people=6)
    make_signup(s, adults=2, children=2)
    make_signup(s, status=WAITING, name="Keller", adults=2, children=2)
    make_signup(s, status=WAITING, name="Small", adults=1, children=0)
    make_signup(s, status=WAITING, name="Meier", adults=2, children=3)
    r = admin_client.post(change_url(s), session_post(s, max_people=3), **EN)
    assert r.status_code == 302
    assert (
        "warning",
        "These families on the waiting list are larger than the new maximum and cannot "
        "move up: Keller, Meier. Please tell them.",
    ) in notes(r)


@pytest.mark.parametrize("maximum", [4, ""])
def test_no_warning_when_every_waiting_party_fits_the_maximum(admin_client, maximum):
    s = make_session(max_people=6)
    make_signup(s, adults=2, children=2)
    make_signup(s, status=WAITING, adults=2, children=2)
    r = admin_client.post(change_url(s), session_post(s, max_people=maximum), **EN)
    assert r.status_code == 302
    assert not any("larger than the new maximum" in text for _level, text in notes(r))


# ---- the sign-up's own page ----

def signup_post(signup, **changes):
    """The sign-up's own page as the browser posts it, like `row`."""
    loaded = {"session": signup.session_id, **loaded_values(signup)}
    data = {k: v for k, v in {**loaded, **changes}.items() if v is not False}
    data.update({f"initial-{k}": v for k, v in loaded.items()})
    return data


def signup_url(signup):
    return reverse("admin:signups_signup_change", args=[signup.pk])


def test_changing_the_status_on_the_signup_page_moves_up(admin_client):
    s, confirmed, other, waiting = full_session()
    r = admin_client.post(signup_url(confirmed), signup_post(confirmed, status=CANCELLED), **EN)
    assert r.status_code == 302
    assert status_of(waiting) == CONFIRMED and recipients() == [[waiting.email]]
    assert ("info", f"Moved up from the waiting list: {waiting.name}.") in notes(r)


def test_moving_a_signup_to_another_session_moves_up_in_the_old_one(admin_client):
    s, confirmed, other, waiting = full_session()
    elsewhere = make_session(title="Elsewhere", max_people=10)
    r = admin_client.post(signup_url(confirmed), signup_post(confirmed, session=elsewhere.pk), **EN)
    assert r.status_code == 302
    assert status_of(waiting) == CONFIRMED and recipients() == [[waiting.email]]


def test_a_waiting_signup_moved_to_another_session_joins_the_end_of_its_list(admin_client):
    s, *_, moving = full_session()
    Signup.objects.filter(pk=moving.pk).update(waiting_since=timezone.now() - timedelta(days=2))
    moving.refresh_from_db()
    elsewhere, *_, already_waiting = full_session(title="Elsewhere")
    before = timezone.now()
    r = admin_client.post(
        signup_url(moving), signup_post(moving, session=elsewhere.pk, status=WAITING), **EN
    )
    assert r.status_code == 302
    moved = Signup.objects.get(pk=moving.pk)
    assert moved.session_id == elsewhere.pk and moved.status == WAITING
    assert moved.waiting_since >= before
    assert (already_waiting.position(), moved.position()) == (1, 2)


def test_saving_a_waiting_signup_in_a_full_session_moves_nobody(admin_client):
    s, *_, waiting = full_session()
    data = signup_post(waiting, status=WAITING)
    admin_client.post(signup_url(waiting), data, **EN)
    assert status_of(waiting) == WAITING and mail.outbox == []


def test_a_family_put_on_the_waiting_list_by_hand_while_places_are_free_moves_straight_up(admin_client):
    s = make_session(max_people=10)
    su = make_signup(s, adults=1, children=1)
    r = admin_client.post(signup_url(su), signup_post(su, status=WAITING), **EN)
    assert r.status_code == 302
    assert status_of(su) == CONFIRMED and recipients() == [[su.email]]
    assert Signup.objects.get(pk=su.pk).waiting_since is None


def test_deleting_a_signup_on_its_page_moves_up(admin_client):
    s, confirmed, other, waiting = full_session()
    r = admin_client.post(reverse("admin:signups_signup_delete", args=[confirmed.pk]), {"post": "yes"}, **EN)
    assert r.status_code == 302
    assert not Signup.objects.filter(pk=confirmed.pk).exists()
    assert status_of(waiting) == CONFIRMED and recipients() == [[waiting.email]]
    assert ("info", f"Moved up from the waiting list: {waiting.name}.") in notes(r)


def test_bulk_deleting_from_the_list_moves_up(admin_client):
    s, confirmed, other, waiting = full_session()
    s2, confirmed2, _o, waiting2 = full_session()
    data = {
        "action": "delete_selected", "post": "yes",
        "_selected_action": [confirmed.pk, confirmed2.pk],
    }
    r = admin_client.post(reverse("admin:signups_signup_changelist"), data, **EN)
    assert r.status_code == 302
    assert Signup.objects.filter(pk__in=[confirmed.pk, confirmed2.pk]).count() == 0
    assert status_of(waiting) == CONFIRMED and status_of(waiting2) == CONFIRMED
    assert sorted(recipients()) == sorted([[waiting.email], [waiting2.email]])
    [moved_up] = [text for level, text in notes(r) if level == "info"]
    assert waiting.name in moved_up and waiting2.name in moved_up


def test_a_failing_notifier_warns_on_the_signup_page_too(admin_client):
    s, confirmed, other, waiting = full_session()
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        r = admin_client.post(signup_url(confirmed), signup_post(confirmed, status=CANCELLED), follow=True, **EN)
    assert "1 email could not be sent" in r.content.decode()


def test_setting_waiting_on_the_signup_page_sets_and_clears_waiting_since(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, adults=1, children=1)
    admin_client.post(signup_url(su), signup_post(su, status=WAITING), **EN)
    su.refresh_from_db()
    assert su.status == WAITING and su.waiting_since is not None
    admin_client.post(signup_url(su), signup_post(su, status=CANCELLED), **EN)
    su.refresh_from_db()
    assert su.waiting_since is None


def test_the_signup_page_shows_waiting_since_read_only(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, status=WAITING, adults=1, children=1)
    body = admin_client.get(signup_url(su), **EN).content.decode()
    assert "On the waiting list since" in body
    assert 'name="waiting_since"' not in body


# ---- the overview and the attendance list ----

def test_the_overview_counts_waiting_signups_and_says_nothing_without(admin_client):
    s = make_session(title="Crowded", max_people=2)
    make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING, adults=3, children=1)
    make_signup(s, status=WAITING, adults=1, children=0)
    html = admin_client.get("/admin/", **EN).content.decode()
    assert "2 on the waiting list" in html
    other = make_session(title="Quiet", starts_at=timezone.now() + timedelta(days=3))
    make_signup(other)
    quiet = admin_client.get("/admin/", **EN).content.decode()
    assert quiet.count("on the waiting list") == 1


def test_one_waiting_signup_reads_in_the_singular(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING)
    assert "1 on the waiting list" in admin_client.get("/admin/", **EN).content.decode()


def test_the_overview_says_nothing_when_nobody_waits(admin_client):
    make_signup(make_session())
    assert "on the waiting list" not in admin_client.get("/admin/", **EN).content.decode()


def test_the_attendance_list_shows_the_waiting_count_only_when_above_zero(admin_client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    url = reverse("admin:signups_session_attendance", args=[s.pk])
    assert "On the waiting list" not in admin_client.get(url, **EN).content.decode()
    make_signup(s, status=WAITING, adults=2, children=2)
    make_signup(s, status=WAITING)
    r = admin_client.get(url, **EN)
    assert r.context["waiting_count"] == 2
    assert "On the waiting list: 2" in r.content.decode()
