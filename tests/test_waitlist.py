"""The waiting list: who may join, the confirmation, and the news when a time frees up."""
import re
from datetime import timedelta

import pytest
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone

from salon import booking as rules
from salon import waitlist
from salon.models import Absence, WaitlistEntry
from tests.salon_factories import make_salon, make_tenant, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def full_day(tenant, anna, ben, cut):
    """Fill the day of tomorrow_at(): Ben is away, Anna is away until 17:00 and booked 17:00–18:00."""
    start = tomorrow_at(tenant, 0)
    Absence.objects.create(employee=ben, starts_at=start, ends_at=start + timedelta(days=1))
    Absence.objects.create(employee=anna, starts_at=start, ends_at=tomorrow_at(tenant, 17))
    return rules.create_booking(
        tenant, [cut], tomorrow_at(tenant, 17), employee=anna, by_staff=True,
        details=rules.CustomerDetails("Kim", "kim@example.ch"),
    )


def link(message):
    return re.search(r"https?://\S+", message.body).group(0)


def join(client, cut, day, email="eva@example.ch", e="any"):
    return client.post(f"/waitlist/?s={cut.pk}&e={e}&d={day:%Y-%m-%d}", {
        "s": cut.pk, "e": e, "d": day.isoformat(), "name": "Eva", "email": email, "phone": "",
    })


def test_a_full_day_offers_the_waiting_list_and_tells_once_when_a_time_frees_up(client):
    tenant, cut, _colour, anna, ben = make_salon()
    taken = full_day(tenant, anna, ben, cut)
    day = taken.starts_at.astimezone(tenant.zone).date()
    page = client.get(f"/book/?s={cut.pk}&e=any&d={day:%Y-%m-%d}").content.decode()
    assert "/waitlist/?" in page

    mail.outbox.clear()
    response = join(client, cut, day)
    assert response.status_code == 302 and response.url == "/waitlist/sent/"
    entry = WaitlistEntry.objects.get()
    assert entry.day == day and entry.services == str(cut.pk) and entry.confirmed_at is None
    assert len(mail.outbox) == 1 and "Eva" not in mail.outbox[0].body  # neutral greeting: the name is anyone's
    url = link(mail.outbox[0])
    assert url.endswith(f"/waitlist/{entry.token}/")

    # Opening the link changes nothing (link checkers in mail programs open links too).
    path = url.split("://", 1)[1].split("/", 1)[1]
    assert client.get("/" + path).status_code == 200
    entry.refresh_from_db()
    assert entry.confirmed_at is None
    client.post("/" + path, {"action": "confirm"})
    entry.refresh_from_db()
    assert entry.confirmed_at is not None and entry.notified_at is None  # still full

    mail.outbox.clear()
    rules.cancel_booking(taken, by_salon=True, notify=False)
    entry.refresh_from_db()
    assert entry.notified_at is not None
    news = [m for m in mail.outbox if m.to == ["eva@example.ch"]]
    assert len(news) == 1
    assert f"/book/?s={cut.pk}&e=any&d={day:%Y-%m-%d}" in news[0].body

    # Told once only, also when the jobs run again.
    mail.outbox.clear()
    call_command("run_jobs", stdout=open("/dev/null", "w"))
    assert not mail.outbox


def test_only_confirmed_entries_hear_and_only_for_their_team_member(client):
    tenant, cut, _colour, anna, ben = make_salon()
    taken = full_day(tenant, anna, ben, cut)
    day = taken.starts_at.astimezone(tenant.zone).date()
    unconfirmed = waitlist.join(tenant, [cut], day, name="A", email="a@example.ch")
    for_ben = waitlist.join(tenant, [cut], day, employee=ben, name="B", email="b@example.ch")
    waitlist.confirm(for_ben)
    mail.outbox.clear()
    rules.cancel_booking(taken, by_salon=True, notify=False)
    assert not mail.outbox  # Anna is free, but nobody waiting for her has confirmed
    unconfirmed.refresh_from_db()
    for_ben.refresh_from_db()
    assert unconfirmed.notified_at is None and for_ben.notified_at is None
    # Confirming when a time is already free tells at once.
    waitlist.confirm(unconfirmed)
    unconfirmed.refresh_from_db()
    assert unconfirmed.notified_at is not None and len(mail.outbox) == 1


def test_moving_a_booking_away_tells_the_waiting_list_of_the_old_day():
    tenant, cut, _colour, anna, ben = make_salon()
    taken = full_day(tenant, anna, ben, cut)
    day = taken.starts_at.astimezone(tenant.zone).date()
    waitlist.confirm(waitlist.join(tenant, [cut], day, name="A", email="a@example.ch"))
    mail.outbox.clear()
    rules.reschedule_booking(taken, taken.starts_at + timedelta(days=1), by_salon=True)
    assert WaitlistEntry.objects.get().notified_at is not None


def test_days_that_cannot_be_waited_for(client):
    tenant, cut, _colour, anna, ben = make_salon(max_advance_days=10)
    today = timezone.localdate()
    assert join(client, cut, today - timedelta(days=1)).status_code == 404
    assert join(client, cut, today + timedelta(days=11)).status_code == 404
    assert client.post("/waitlist/?d=2026-01-01", {"s": "abc"}).status_code == 404
    assert join(client, cut, today + timedelta(days=3), e="999999").status_code == 404
    tenant.waitlist_enabled = False
    tenant.save()
    assert join(client, cut, today + timedelta(days=3)).status_code == 404
    assert "/waitlist/" not in client.get(f"/book/?s={cut.pk}&e=any&d={today + timedelta(days=3):%Y-%m-%d}").content.decode()
    assert not WaitlistEntry.objects.exists()


def test_joining_again_or_too_often_does_not_pile_up(client):
    tenant, cut, *_ = make_salon()
    day = timezone.localdate() + timedelta(days=3)
    assert join(client, cut, day).url == "/waitlist/sent/"
    assert join(client, cut, day, email="EVA@example.ch").url == "/waitlist/sent/"  # same answer, no new entry
    assert WaitlistEntry.objects.count() == 1
    for n in range(1, waitlist.MAX_PER_ADDRESS):
        waitlist.join(tenant, [cut], day + timedelta(days=n), name="E", email="eva+%d@example.ch" % n)
    with pytest.raises(waitlist.WaitlistError):
        waitlist.join(tenant, [cut], day + timedelta(days=9), name="E", email="eva+x@example.ch")
    for n in range(waitlist.MAX_PER_NETWORK):
        waitlist.join(tenant, [cut], day, name="X", email=f"x{n}@example.ch", client="net")
    with pytest.raises(waitlist.WaitlistError):
        waitlist.join(tenant, [cut], day, name="X", email="last@example.ch", client="net")


def test_leaving_the_list_and_other_salons_entries(client):
    tenant, cut, *_ = make_salon()
    day = timezone.localdate() + timedelta(days=3)
    entry = waitlist.join(tenant, [cut], day, name="A", email="a@example.ch")
    response = client.post(f"/waitlist/{entry.token}/", {"action": "leave"})
    assert response.status_code == 200 and not WaitlistEntry.objects.exists()
    assert client.get(f"/waitlist/{entry.token}/").status_code == 404

    other_tenant, other_cut, *_ = make_salon(make_tenant(slug="other", name="Other"))
    elsewhere = waitlist.join(other_tenant, [other_cut], day, name="B", email="b@example.ch")
    assert client.get(f"/waitlist/{elsewhere.token}/").status_code == 404
    client.post(f"/waitlist/{elsewhere.token}/", {"action": "leave"})
    assert WaitlistEntry.objects.filter(pk=elsewhere.pk).exists()


def test_the_jobs_tell_about_times_freed_by_other_changes_and_forget_past_days():
    tenant, cut, _colour, anna, ben = make_salon()
    taken = full_day(tenant, anna, ben, cut)
    day = taken.starts_at.astimezone(tenant.zone).date()
    waiting = waitlist.join(tenant, [cut], day, name="A", email="a@example.ch")
    waitlist.confirm(waiting)
    Absence.objects.filter(employee=ben).delete()  # Ben is back: no booking was cancelled
    mail.outbox.clear()
    assert waitlist.notify_all() == 1
    old = waitlist.join(tenant, [cut], timezone.localdate(), name="O", email="o@example.ch")
    WaitlistEntry.objects.filter(pk=old.pk).update(day=timezone.localdate() - timedelta(days=3))
    assert waitlist.forget_past() == 1
    assert WaitlistEntry.objects.filter(pk=waiting.pk).exists()
