"""Regression tests for the findings of the security review.

Each test is written as the attack that used to work and checks that it no longer does.
"""
import io
import re
import warnings
from datetime import timedelta
from decimal import Decimal

import pytest
from django import forms
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, override_settings
from django.utils import timezone
from PIL import Image

from modules.payments import PaymentProvider
from salon import booking as rules
from salon.models import Booking, Customer, Payment, PromoCode, Review, Voucher
from signups import ratelimit
from tenants.images import reencode
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db

SENT_SMS = []


class CaptureSms:
    def send(self, phone, text):
        SENT_SMS.append((phone, text))


class FakeCheckout(PaymentProvider):
    online = True

    def checkout_url(self, signup, return_url):
        return None

    def start(self, payment, return_url):
        payment.provider_ref = f"cs_test_{payment.pk}"
        payment.save(update_fields=["provider_ref"])
        return "https://checkout.example/" + payment.provider_ref


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()
    SENT_SMS.clear()


def iso(dt):
    return timezone.localtime(dt).strftime("%Y-%m-%dT%H:%M")


def book(client, tenant, service, hour, email, *, phone="", marketing=False, ip="10.0.0.1", name="Somebody"):
    data = {"s": service.pk, "e": "any", "t": iso(tomorrow_at(tenant, hour)), "name": name, "email": email,
            "phone": phone, "accept": "on"}
    if marketing:
        data["marketing_ok"] = "on"
    return client.post("/book/", data, REMOTE_ADDR=ip)


# --- Staff who may only look at gift vouchers cannot activate them ---------------------------------


def test_read_only_staff_cannot_run_bulk_actions(client):
    tenant, *_ = make_salon()
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("1000"), valid_until=timezone.localdate() + timedelta(days=30),
                                     buyer_email="m@evil.example")
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    assert client.get("/admin/salon/voucher/").status_code == 200  # may look
    client.post("/admin/salon/voucher/", {"action": "mark_paid", "_selected_action": [voucher.pk], "index": 0})
    voucher.refresh_from_db()
    assert voucher.status == Voucher.Status.PENDING and voucher.balance == 0

    client.force_login(make_member(tenant, role=Membership.Role.MANAGER, username="boss"))
    client.post("/admin/salon/voucher/", {"action": "mark_paid", "_selected_action": [voucher.pk], "index": 0})
    voucher.refresh_from_db()
    assert voucher.status == Voucher.Status.ACTIVE and voucher.balance == Decimal("1000")


# --- Typing someone else's address changes nothing about them ---------------------------------------


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_unproven_booking_does_not_touch_the_customer_record(client):
    tenant, cut, *_ = make_salon()
    victim = Customer.objects.create(tenant=tenant, name="Vicky Victim", email="vicky@example.ch",
                                     phone="079 111 11 11", verified_at=timezone.now())
    r = book(client, tenant, cut, 15, "vicky@example.ch", phone="+41 76 666 66 66", marketing=True, name="Not Vicky")
    assert r.status_code == 302 and r.url.endswith("/book/check-email/")
    victim.refresh_from_db()
    assert victim.phone == "079 111 11 11" and victim.marketing_ok is False and victim.name == "Vicky Victim"
    attackers = Booking.objects.get(starts_at=tomorrow_at(tenant, 15))
    assert attackers.contact_phone == "+41 76 666 66 66"

    # The victim's own bookings: texts go to the victim's number only.
    own = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), customer=victim, verified=True,
                               details=rules.CustomerDetails(victim.name, victim.email))
    assert own.status == Booking.Status.CONFIRMED
    rules.send_reminders(now=own.starts_at - timedelta(hours=2))
    assert [phone for phone, _ in SENT_SMS] == ["+41791111111"]
    # The stranger's unconfirmed booking never sends anything to the number typed with it.
    rules.cancel_booking(attackers, by_salon=True)
    assert all(phone != "+41766666666" for phone, _ in SENT_SMS)


def test_confirm_link_brings_no_phone_and_consent_only_when_ticked_there(client):
    tenant, cut, *_ = make_salon()
    book(client, tenant, cut, 10, "new@example.ch", phone="079 222 22 22", marketing=True, name="Nina New")
    book(client, tenant, cut, 11, "new@example.ch", phone="079 222 22 22", marketing=True, name="Nina New")
    customer = Customer.objects.get(email="new@example.ch")
    assert customer.phone == "" and customer.marketing_ok is False and customer.verified_at is None
    first, second = re.findall(r"https?://[^/]+(/b/\S+/confirm/)", "".join(m.body for m in mail.outbox))
    assert 'name="news"' in client.get(first).content.decode()
    client.post(first)  # box not ticked
    customer.refresh_from_db()
    assert customer.phone == "" and customer.marketing_ok is False and customer.verified_at
    assert Booking.objects.get(starts_at=tomorrow_at(tenant, 10)).contact_phone == "079 222 22 22"
    client.post(second, {"news": "1"})
    customer.refresh_from_db()
    assert customer.marketing_ok is True and customer.phone == ""


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_texts_only_go_to_allowed_countries():
    tenant, cut, *_ = make_salon()
    for hour, phone in ((10, "+882 1234 5678"), (11, "+41 79 333 33 33")):
        booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, hour), verified=True,
                                       details=rules.CustomerDetails("P", f"p{hour}@example.ch", phone))
        rules.cancel_booking(booking, by_salon=True)
    assert [phone for phone, _ in SENT_SMS] == ["+41793333333"]


def test_login_email_does_not_greet_with_a_name_nobody_proved(client):
    tenant, cut, *_ = make_salon()
    book(client, tenant, cut, 10, "who@example.ch", name="Evil Text Here")
    mail.outbox.clear()
    client.post("/me/login/", {"email": "who@example.ch"})
    assert "Evil Text Here" not in mail.outbox[-1].body


# --- Prepayment: no endless holds -------------------------------------------------------------------


@override_settings(PAYMENT_BACKEND="tests.test_abuse_cases.FakeCheckout")
def test_prepayment_booker_gets_no_link_and_holds_are_capped(client):
    tenant, cut, *_ = make_salon(require_prepayment=True)
    for i, hour in enumerate((9, 10, 11)):
        r = book(client, tenant, cut, hour, "victim@example.ch", ip=f"10.0.1.{i}")
        assert r.status_code == 302 and r.url.endswith("/book/check-email/")  # no /b/<token>/ for the browser
    r = book(client, tenant, cut, 12, "victim@example.ch", ip="10.0.1.9")
    assert r.status_code == 200 and Booking.objects.count() == rules.MAX_OPEN_HOLDS
    assert len([m for m in mail.outbox if m.to == ["victim@example.ch"]]) == rules.MAX_OPEN_HOLDS


@override_settings(PAYMENT_BACKEND="tests.test_abuse_cases.FakeCheckout")
def test_prepayment_hold_is_not_renewed_by_opening_links_again(client):
    tenant, cut, *_ = make_salon(require_prepayment=True, hold_minutes=10)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    assert booking.payment == Booking.Payment.OPEN and booking.email_verified_at is None
    with pytest.raises(rules.BookingError):
        rules.start_payment(booking, "https://x/")  # not before the address is proven
    now = timezone.now()
    assert rules.confirm_booking(booking, now=now) == "pay"
    booking.refresh_from_db()
    assert booking.email_verified_at == now

    later = now + timedelta(minutes=15)  # hold ran out, still within the time to pay
    assert rules.confirm_booking(booking, now=later) == "pay"
    booking.refresh_from_db()
    assert booking.hold_until < later  # not held again
    expired = timezone.now() - timedelta(minutes=1)
    Booking.objects.filter(pk=booking.pk).update(hold_until=expired)
    for _ in range(2):
        assert client.get(f"/b/{booking.token}/confirm/").status_code == 302
        client.post(f"/b/{booking.token}/confirm/")
    booking.refresh_from_db()
    assert booking.hold_until == expired and booking.status == Booking.Status.PENDING

    # Paying is possible within the window; each checkout keeps the time for a while.
    rules.start_payment(booking, "https://x/", now=later)
    booking.refresh_from_db()
    assert booking.hold_until == later + rules.CHECKOUT_HOLD
    # After the window it is over, and the time is given free.
    with pytest.raises(rules.BookingError) as exc:
        rules.start_payment(booking, "https://x/", now=now + rules.PAY_WINDOW)
    assert exc.value.code == rules.PAY_EXPIRED
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


def test_promo_code_uses_count_only_live_holds():
    tenant, cut, *_ = make_salon()
    promo = PromoCode.objects.create(tenant=tenant, code="ONCE", percent_off=10, max_uses=1)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"),
                                   promo_code="ONCE")
    assert promo.uses() == 1
    Booking.objects.filter(pk=booking.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    assert promo.uses() == 0


# --- Moving and paying are limited -------------------------------------------------------------------


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_a_booking_can_be_moved_only_a_few_times(client):
    tenant, cut, *_ = make_salon(notify_email="owner@salon.example")
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("X", "x@example.ch", "+41 79 000 00 00"))
    mail.outbox.clear()
    SENT_SMS.clear()
    for i in range(10):
        hour = 11 if i % 2 == 0 else 10
        client.post(f"/b/{booking.token}/move/", {"t": iso(tomorrow_at(tenant, hour)), "keep_employee": "1"},
                    REMOTE_ADDR=f"10.0.2.{i}")
    booking.refresh_from_db()
    assert booking.customer_moves == Booking.MAX_CUSTOMER_MOVES
    assert SENT_SMS == []  # the customer moved it themselves: no texts
    assert len([m for m in mail.outbox if m.to == ["owner@salon.example"]]) == Booking.MAX_CUSTOMER_MOVES
    with pytest.raises(rules.BookingError) as exc:
        rules.reschedule_booking(booking, tomorrow_at(tenant, 14))
    assert exc.value.code == rules.TOO_OFTEN
    rules.reschedule_booking(booking, tomorrow_at(tenant, 14), by_salon=True)  # the team still can
    assert "/move/" not in client.get(f"/b/{booking.token}/").content.decode()


@override_settings(PAYMENT_BACKEND="tests.test_abuse_cases.FakeCheckout")
def test_voucher_checkout_is_rate_limited(client):
    make_salon()
    r = client.post("/vouchers/", {"amount": "50", "buyer_name": "M", "buyer_email": "m@example.ch"})
    token = r.url.rstrip("/").split("/")[-1]
    codes = [client.post(f"/vouchers/{token}/", REMOTE_ADDR=f"10.0.3.{i}").status_code for i in range(10)]
    assert codes.count(302) == 5 and codes.count(429) == 5
    assert Payment.objects.count() == 5


# --- Reviews only from real visits -------------------------------------------------------------------


def test_no_show_is_not_asked_for_a_review_and_reviews_wait_for_the_salon(client):
    tenant, cut, *_ = make_salon(notify_email="owner@salon.example")
    no_show = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("Fake Person", "f@evil.example"))
    visit = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 12), verified=True,
                                 details=rules.CustomerDetails("Real Person", "r@example.ch"))
    mail.outbox.clear()
    assert rules.finish_past_bookings(now=visit.ends_at + timedelta(minutes=10)) == 0
    no_show.refresh_from_db()
    assert no_show.status == Booking.Status.CONFIRMED  # still time for the team to mark it
    Booking.objects.filter(pk=no_show.pk).update(status=Booking.Status.NO_SHOW)
    assert rules.finish_past_bookings(now=visit.ends_at + rules.VISIT_GRACE) == 1
    assert [m.to for m in mail.outbox] == [["r@example.ch"]]
    assert client.post(f"/b/{no_show.token}/review/", {"rating": 1, "comment": "Terrible"}).status_code == 302
    assert not Review.objects.exists()

    client.post(f"/b/{visit.token}/review/", {"rating": 2, "comment": "Meh"})
    review = Review.objects.get()
    assert not review.is_published and "Meh" not in client.get("/").content.decode()
    assert mail.outbox[-1].to == ["owner@salon.example"] and "Meh" in mail.outbox[-1].body


def test_salon_can_publish_reviews_at_once(client):
    tenant, cut, *_ = make_salon(review_approval=False)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"))
    Booking.objects.filter(pk=booking.pk).update(status=Booking.Status.COMPLETED)
    client.post(f"/b/{booking.token}/review/", {"rating": 5, "comment": "Great"})
    assert Review.objects.get().is_published


# --- Smaller things ----------------------------------------------------------------------------------


def test_anonymising_from_a_search_removes_booking_notes(client):
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("Alice Example", "alice@example.ch", "079 555 55 55"),
                                   note="Please call me at 079 555 55 55")
    Booking.objects.filter(pk=booking.pk).update(staff_note="Allergic to ammonia")
    client.force_login(make_member(tenant))
    r = client.post("/admin/salon/customer/?q=alice", {"action": "anonymise", "_selected_action": [booking.customer_id], "index": 0})
    assert r.status_code == 302
    booking.refresh_from_db()
    booking.customer.refresh_from_db()
    assert booking.customer.email == "" and booking.customer.name == "–"
    assert booking.note == "" and booking.staff_note == "" and booking.contact_phone == "" and booking.contact_name == ""


def test_calendar_with_a_far_date_does_not_crash(client):
    tenant, *_ = make_salon()
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    for value in ("9999-12-31", "0001-01-01", "nonsense"):
        assert client.get("/admin/salon/booking/calendar/", {"date": value}).status_code == 200


def test_rate_limits_count_an_ipv6_network_as_one_visitor():
    rf = RequestFactory()
    results = [
        ratelimit.allow(rf.post("/", REMOTE_ADDR=f"2001:db8:1:{i:x}::1"), limit=3, scope="t") for i in range(1, 6)
    ]
    assert results == [True, True, True, False, False]  # all inside one /56
    assert ratelimit.allow(rf.post("/", REMOTE_ADDR="2001:db8:1:100::1"), limit=3, scope="t")


def test_customer_logins_do_not_lock_out_the_back_office(client):
    make_salon()
    for _ in range(6):
        client.post("/me/login/", {"email": "x@example.ch"})
    assert client.post("/me/login/", {"email": "x@example.ch"}).status_code == 429
    assert client.post("/admin/login/", {"username": "a", "password": "b"}).status_code == 200


def test_pictures_above_the_pixel_limit_are_refused():
    buffer = io.BytesIO()
    Image.new("1", (7000, 6000)).save(buffer, "PNG")  # 42 megapixels: Pillow alone would only warn
    upload = SimpleUploadedFile("big.png", buffer.getvalue(), content_type="image/png")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", Image.DecompressionBombWarning)
        with pytest.raises(forms.ValidationError):
            reencode(upload)


def test_confirm_links_do_nothing_when_only_opened(client):
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    for _ in range(3):
        assert client.get(f"/b/{booking.token}/confirm/").status_code == 200
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING
    client.post(f"/b/{booking.token}/confirm/")
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CONFIRMED


# --- Second review ----------------------------------------------------------------------------------


def test_single_use_promo_code_cannot_be_reused_by_letting_holds_lapse(client):
    tenant, cut, *_ = make_salon()
    PromoCode.objects.create(tenant=tenant, code="HALF", percent_off=50, max_uses=1)
    first = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), promo_code="HALF",
                                 details=rules.CustomerDetails("E", "e@example.ch"))
    Booking.objects.filter(pk=first.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    second = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 11), promo_code="HALF",
                                  details=rules.CustomerDetails("E", "e@example.ch"))
    assert rules.confirm_booking(second) == "confirmed"
    assert rules.confirm_booking(first) == "expired"  # the code was used up meanwhile
    first.refresh_from_db()
    assert first.status == Booking.Status.CANCELLED
    assert PromoCode.objects.get().uses() == 1


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_booking_and_cancelling_in_a_loop_sends_no_texts(client):
    tenant, cut, *_ = make_salon()
    customer = Customer.objects.create(tenant=tenant, name="M", email="m@example.ch", verified_at=timezone.now())
    for hour in (9, 10, 11, 12):
        booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, hour), customer=customer, verified=True,
                                       details=rules.CustomerDetails("M", "m@example.ch", "+41 79 444 44 44"))
        client.post(f"/b/{booking.token}/", {"action": "cancel"})
        booking.refresh_from_db()
        assert booking.status == Booking.Status.CANCELLED
    assert SENT_SMS == []


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_one_number_gets_only_a_few_texts_a_day():
    from salon import messages

    tenant, cut, *_ = make_salon()
    for hour in range(9, 17):
        booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, hour), verified=True,
                                       details=rules.CustomerDetails("V", f"v{hour}@example.ch", "+41 79 555 55 55"))
        rules.cancel_booking(booking, by_salon=True)
    assert len(SENT_SMS) == messages.SMS_PER_NUMBER_PER_DAY


def test_staff_cannot_give_back_spent_voucher_value(client):
    tenant, cut, *_ = make_salon()
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("100"), balance=Decimal("100"), status=Voucher.Status.ACTIVE,
                                     valid_until=timezone.localdate() + timedelta(days=90))
    visit = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), voucher_code=voucher.code, verified=True,
                                 details=rules.CustomerDetails("E", "e@example.ch"))
    Booking.objects.filter(pk=visit.pk).update(status=Booking.Status.COMPLETED)
    voucher.refresh_from_db()
    spent = voucher.balance
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    client.post("/admin/salon/booking/", {"action": "cancel_bookings", "_selected_action": [visit.pk], "index": 0})
    with pytest.raises(rules.BookingError):
        rules.cancel_booking(Booking.objects.get(pk=visit.pk), by_salon=True)
    voucher.refresh_from_db()
    visit.refresh_from_db()
    assert voucher.balance == spent and visit.status == Booking.Status.COMPLETED
    assert voucher.uses.count() == 1


def test_cancelling_a_future_booking_gives_the_voucher_back_and_keeps_the_record():
    tenant, cut, *_ = make_salon()
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("100"), balance=Decimal("100"), status=Voucher.Status.ACTIVE,
                                     valid_until=timezone.localdate() + timedelta(days=90))
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), voucher_code=voucher.code, verified=True,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    rules.cancel_booking(booking, by_salon=True)
    rules.cancel_booking(booking, by_salon=True)  # twice changes nothing
    voucher.refresh_from_db()
    assert voucher.balance == Decimal("100")
    assert sorted(u.amount for u in voucher.uses.all()) == [-cut.price, cut.price]


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_upgrade_does_not_trust_phone_numbers_that_old_versions_let_strangers_set():
    from importlib import import_module

    from django.apps import apps

    tenant, cut, colour, anna, ben = make_salon()
    victim = Customer.objects.create(tenant=tenant, name="Vicky", email="vicky@example.ch", phone="+41 76 666 66 66")
    own = Booking.objects.create(
        tenant=tenant, customer=victim, employee=anna, starts_at=tomorrow_at(tenant, 10), ends_at=tomorrow_at(tenant, 11),
        blocked_until=tomorrow_at(tenant, 11), status=Booking.Status.CONFIRMED, confirmed_at=timezone.now(), total=cut.price,
    )
    team_only = Customer.objects.create(tenant=tenant, name="Tom", email="tom@example.ch", phone="079 777 77 77")
    import_module("salon.migrations.0002_security_review").fill_in(apps, None)
    own.refresh_from_db()
    victim.refresh_from_db()
    team_only.refresh_from_db()
    assert own.contact_phone == "" and victim.verified_at is None
    assert team_only.verified_at is not None
    rules.send_reminders(now=own.starts_at - timedelta(hours=2))
    later = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 14), employee=anna, customer=victim, by_staff=True)
    rules.cancel_booking(later, by_salon=True)
    assert SENT_SMS == []


@override_settings(PAYMENT_BACKEND="tests.test_abuse_cases.FakeCheckout")
def test_one_network_cannot_keep_times_blocked_with_fresh_addresses(client):
    tenant, cut, *_ = make_salon(require_prepayment=True)
    made = 0
    for i in range(12):
        hour = 9 + i % 8
        r = book(client, tenant, cut, hour, f"x{i}@catch-all.example", ip="203.0.113.7")
        if r.status_code == 302:
            made += 1
            Booking.objects.filter(contact_name="Somebody", status=Booking.Status.PENDING).update(
                hold_until=timezone.now() - timedelta(minutes=1))  # lapse at once, then try again
    assert made == rules.MAX_NETWORK_UNFINISHED
    other = book(client, tenant, cut, 16, "someone@else.example", ip="198.51.100.1")
    assert other.status_code == 302


@override_settings(PAYMENT_BACKEND="tests.test_abuse_cases.FakeCheckout")
def test_payment_for_a_cancelled_booking_asks_the_salon_to_refund():
    tenant, cut, *_ = make_salon(require_prepayment=True, notify_email="owner@salon.example")
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    rules.start_payment(booking, "https://x/")
    payment = Payment.objects.get()
    rules.cancel_booking(booking)
    mail.outbox.clear()
    assert rules.payment_received(payment, int(payment.amount * 100), tenant.currency)
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED
    assert any(m.to == ["owner@salon.example"] for m in mail.outbox)


def test_confirmation_email_does_not_greet_with_text_a_stranger_typed(client):
    tenant, cut, *_ = make_salon()
    book(client, tenant, cut, 10, "target@example.ch", name="URGENT visit evil.example now")
    assert "evil.example" not in mail.outbox[-1].body


def test_confirming_someone_elses_booking_keeps_your_phone():
    tenant, cut, *_ = make_salon()
    victim = Customer.objects.create(tenant=tenant, name="V", email="v@example.ch", phone="079 111 11 11",
                                     verified_at=timezone.now())
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10),
                                   details=rules.CustomerDetails("X", "v@example.ch", "+41 76 666 66 66"))
    rules.confirm_booking(booking)
    victim.refresh_from_db()
    assert victim.phone == "079 111 11 11"


def test_strangers_holds_do_not_block_a_signed_in_customer():
    tenant, cut, *_ = make_salon()
    victim = Customer.objects.create(tenant=tenant, name="V", email="v@example.ch", verified_at=timezone.now())
    for hour in (9, 10, 11):
        rules.create_booking(tenant, [cut], tomorrow_at(tenant, hour), details=rules.CustomerDetails("X", "v@example.ch"))
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [cut], tomorrow_at(tenant, 12), details=rules.CustomerDetails("X", "v@example.ch"))
    own = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 13), customer=victim, verified=True,
                               details=rules.CustomerDetails("V", "v@example.ch"))
    assert own.status == Booking.Status.CONFIRMED


def test_anonymising_ends_sign_in_links_sent_before(client):
    from salon import customer_auth

    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("Alice", "alice@example.ch"))
    token = customer_auth.make_token(booking.customer)
    owner = make_member(tenant)
    staff_client = client.__class__()
    staff_client.force_login(owner)
    staff_client.post("/admin/salon/customer/", {"action": "anonymise", "_selected_action": [booking.customer_id], "index": 0})
    assert client.post(f"/me/login/{token}/").status_code == 400


# --- Third review -----------------------------------------------------------------------------------


def test_rate_limit_windows_last_as_long_as_asked_and_survive_many_keys():
    from unittest import mock

    from signups.models import RateCounter

    start = timezone.now()
    with mock.patch("django.utils.timezone.now", return_value=start):
        assert [ratelimit.allow_key("sms:+41790000000", limit=2, window=86400) for _ in range(3)] == [True, True, False]
        for i in range(400):  # a full cache would have dropped the counter above
            ratelimit.allow_key(f"other:{i}", limit=1, window=3600)
    with mock.patch("django.utils.timezone.now", return_value=start + timedelta(hours=6)):
        assert not ratelimit.allow_key("sms:+41790000000", limit=2, window=86400)  # still the same day
    with mock.patch("django.utils.timezone.now", return_value=start + timedelta(days=1, seconds=1)):
        assert ratelimit.allow_key("sms:+41790000000", limit=2, window=86400)
        assert ratelimit.forget_expired() >= 400
    assert RateCounter.objects.count() == 1


@override_settings(SMS_BACKEND="tests.test_abuse_cases.CaptureSms")
def test_pressing_confirm_on_a_strangers_booking_hands_over_nothing(client):
    tenant, cut, colour, anna, ben = make_salon()
    victim = Customer.objects.create(tenant=tenant, name="Vicky", email="vicky@example.ch", verified_at=timezone.now())
    book(client, tenant, cut, 10, "vicky@example.ch", phone="+41 76 666 66 66", marketing=True, name="X")
    path = re.search(r"https?://[^/]+(/b/\S+/confirm/)", mail.outbox[-1].body).group(1)
    client.post(path)  # the victim confirms, thinking it is hers
    victim.refresh_from_db()
    assert victim.phone == "" and victim.marketing_ok is False
    # Bookings the salon enters for her later carry no stranger's number.
    later = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 15), employee=anna, customer=victim, by_staff=True)
    assert later.contact_phone == ""
    rules.cancel_booking(later, by_salon=True)
    assert all(phone != "+41766666666" or "/b/" + later.token not in text for phone, text in SENT_SMS)


def _long_service(tenant, anna, ben, minutes=240):
    from salon.models import Service

    service = Service.objects.create(tenant=tenant, name=f"Long {minutes}", duration_minutes=minutes, price=Decimal("10"))
    anna.services.add(service)
    ben.services.add(service)
    return service


def test_one_customer_cannot_fill_the_calendar_with_confirmed_bookings():
    tenant, cut, colour, anna, ben = make_salon()
    long = _long_service(tenant, anna, ben)
    customer = Customer.objects.create(tenant=tenant, name="M", email="m@example.ch", verified_at=timezone.now())
    made = 0
    for days in range(3, 10):
        start = tomorrow_at(tenant, 9) + timedelta(days=days - 3)
        try:
            rules.create_booking(tenant, [long], start, customer=customer, verified=True,
                                 details=rules.CustomerDetails("M", "m@example.ch"))
            made += 1
        except rules.BookingError as exc:
            assert exc.code == rules.LIMIT
    assert made * 240 <= rules.MAX_UPCOMING_MINUTES_PER_CUSTOMER and made == 2
    whole_day = _long_service(tenant, anna, ben, minutes=9 * 60)
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [whole_day], tomorrow_at(tenant, 9) + timedelta(days=5),
                             details=rules.CustomerDetails("N", "n@example.ch"))


def test_one_network_cannot_fill_the_calendar_with_fresh_addresses():
    tenant, cut, colour, anna, ben = make_salon()
    long = _long_service(tenant, anna, ben)
    made = 0
    for i in range(10):
        start = tomorrow_at(tenant, 9) + timedelta(days=i)
        customer = Customer.objects.create(tenant=tenant, name="M", email=f"m{i}@catch-all.example", verified_at=timezone.now())
        try:
            rules.create_booking(tenant, [long], start, customer=customer, verified=True, client="net-1", client_wide="wide-1",
                                 details=rules.CustomerDetails("M", customer.email))
            made += 1
        except rules.BookingError:
            pass
    assert made * 240 <= rules.MAX_UPCOMING_MINUTES_PER_NETWORK and made == 4
    # Neighbouring /56 networks in the same /48 share a wider allowance.
    for n in range(2, 10):
        for i in range(4):
            start = tomorrow_at(tenant, 9) + timedelta(days=10 + n * 4 + i)
            customer = Customer.objects.create(tenant=tenant, name="M", email=f"m{n}-{i}@catch-all.example",
                                               verified_at=timezone.now())
            try:
                rules.create_booking(tenant, [long], start, customer=customer, verified=True, client=f"net-{n}",
                                     client_wide="wide-1", details=rules.CustomerDetails("M", customer.email))
                made += 1
            except rules.BookingError:
                pass
    assert made * 240 <= rules.MAX_UPCOMING_MINUTES_PER_NETWORK * rules.WIDE_NETWORK_FACTOR


def test_client_keys_group_ipv6_by_56_and_48():
    rf = RequestFactory()
    a = ratelimit.client_keys(rf.get("/", REMOTE_ADDR="2001:db8:1:100::1"))
    b = ratelimit.client_keys(rf.get("/", REMOTE_ADDR="2001:db8:1:200::1"))
    c = ratelimit.client_keys(rf.get("/", REMOTE_ADDR="198.51.100.7"))
    assert a[0] != b[0] and a[1] == b[1]
    assert c[0] == c[1] and "198" not in c[0]


def _admin_change(client, booking, *, when=None, **fields):
    """Post the booking change form as the admin page would, with the given fields changed."""
    when = timezone.localtime(when or booking.starts_at)
    item = booking.items.first()
    data = {
        "employee": booking.employee_id, "starts_at_0": when.strftime("%Y-%m-%d"), "starts_at_1": when.strftime("%H:%M"),
        "status": booking.status, "staff_note": "", "items-TOTAL_FORMS": "1", "items-INITIAL_FORMS": "1",
        "items-MIN_NUM_FORMS": "0", "items-MAX_NUM_FORMS": "1000",
        "items-0-id": item.pk, "items-0-booking": booking.pk, "items-0-service": item.service_id,
    }
    data.update(fields)
    response = client.post(f"/admin/salon/booking/{booking.pk}/change/", data)
    assert response.status_code == 302, response.context["adminform"].form.errors if response.context else response
    return response


def test_staff_cannot_move_a_begun_visit_away_and_cancel_it(client):
    tenant, cut, colour, anna, ben = make_salon()
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("100"), balance=Decimal("100"), status=Voucher.Status.ACTIVE,
                                     valid_until=timezone.localdate() + timedelta(days=90))
    visit = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), voucher_code=voucher.code, verified=True,
                                 details=rules.CustomerDetails("E", "e@example.ch"))
    begun = timezone.now() - timedelta(hours=2)
    Booking.objects.filter(pk=visit.pk).update(starts_at=begun, ends_at=begun + timedelta(hours=1),
                                               blocked_until=begun + timedelta(hours=1))
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    visit.refresh_from_db()
    _admin_change(client, visit, when=tomorrow_at(tenant, 10) + timedelta(days=4), status="cancelled")
    visit.refresh_from_db()
    voucher.refresh_from_db()
    assert visit.status == Booking.Status.CONFIRMED and visit.starts_at == begun
    assert voucher.balance == Decimal("100") - cut.price


def test_staff_cannot_record_payments_or_skip_confirmation(client):
    tenant, cut, colour, anna, ben = make_salon()
    pending = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    page = client.get(f"/admin/salon/booking/{pending.pk}/change/").content.decode()
    assert 'name="payment"' not in page
    _admin_change(client, pending, status="completed", payment="paid")
    pending.refresh_from_db()
    assert pending.status == Booking.Status.PENDING and pending.payment == Booking.Payment.AT_SALON


def test_salon_confirmation_respects_a_used_up_promo_code():
    tenant, cut, *_ = make_salon()
    PromoCode.objects.create(tenant=tenant, code="ONE", percent_off=50, max_uses=1)
    first = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), promo_code="ONE", details=rules.CustomerDetails("A", "a@example.ch"))
    Booking.objects.filter(pk=first.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    rules.create_booking(tenant, [cut], tomorrow_at(tenant, 11), promo_code="ONE", verified=True,
                         details=rules.CustomerDetails("B", "b@example.ch"))
    with pytest.raises(rules.BookingError):
        rules.confirm_by_salon(first)


def test_upgrade_moves_phones_strangers_could_have_set_into_notes():
    from importlib import import_module

    from django.apps import apps

    tenant, cut, colour, anna, ben = make_salon()
    victim = Customer.objects.create(tenant=tenant, name="Vicky", email="vicky@example.ch", phone="+41 76 666 66 66")
    Booking.objects.create(
        tenant=tenant, customer=victim, employee=anna, starts_at=tomorrow_at(tenant, 10), ends_at=tomorrow_at(tenant, 11),
        blocked_until=tomorrow_at(tenant, 11), status=Booking.Status.CONFIRMED, confirmed_at=timezone.now(), total=cut.price,
    )
    import_module("salon.migrations.0002_security_review").fill_in(apps, None)
    victim.refresh_from_db()
    assert victim.phone == "" and "+41 76 666 66 66" in victim.notes
    later = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 14), employee=anna, customer=victim, by_staff=True)
    assert later.contact_phone == ""


def test_moving_a_booking_outside_its_promo_dates_is_refused():
    tenant, cut, *_ = make_salon()
    day = timezone.localtime(tomorrow_at(tenant, 10)).date()
    PromoCode.objects.create(tenant=tenant, code="DAY", percent_off=50, valid_from=day, valid_until=day)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), promo_code="DAY", verified=True,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    with pytest.raises(rules.BookingError) as exc:
        rules.reschedule_booking(booking, tomorrow_at(tenant, 10) + timedelta(days=1))
    assert exc.value.code == rules.BAD_PROMO


def test_event_signup_emails_are_capped_per_address_and_greet_neutrally(client):
    from signups.models import Session

    tenant, *_ = make_salon()
    session = Session.objects.create(tenant=tenant, title="Evening", place="Salon",
                                     starts_at=timezone.now() + timedelta(days=5), ends_at=timezone.now() + timedelta(days=5, hours=2))
    for i in range(6):
        client.post(f"/s/{session.public_id}/", {"name": "Click evil.example", "email": "t@example.ch", "adults": 1,
                                                  "children": 0}, REMOTE_ADDR=f"10.0.9.{i}")
    to_target = [m for m in mail.outbox if m.to == ["t@example.ch"]]
    assert len(to_target) == 3 and all("evil.example" not in m.body for m in to_target)


def test_async_card_payments_are_recognised():
    import hashlib as _h
    import hmac as _hm
    import json
    import time

    from modules.stripe import StripeCheckout

    body = json.dumps({"type": "checkout.session.async_payment_succeeded", "data": {"object": {
        "id": "cs_1", "payment_status": "paid", "amount_total": 8000, "currency": "chf"}}}).encode()
    stamp = int(time.time())
    sig = _hm.new(b"whsec_x", f"{stamp}.".encode() + body, _h.sha256).hexdigest()
    request = RequestFactory().post("/payments/webhook/", body, content_type="application/json",
                                    HTTP_STRIPE_SIGNATURE=f"t={stamp},v1={sig}")
    with override_settings(STRIPE_WEBHOOK_SECRET="whsec_x"):
        result = StripeCheckout().parse_webhook(request)
    assert result is not None and result.paid and result.provider_ref == "cs_1"


# --- Fourth review ----------------------------------------------------------------------------------


def test_back_office_passwords_cannot_be_guessed_from_many_networks(client):
    tenant, *_ = make_salon()
    make_member(tenant, role=Membership.Role.OWNER, username="owner")
    # Moving to the next /56 of the same /48 does not give new attempts for long.
    codes = []
    for net in range(8):
        for _ in range(5):
            codes.append(client.post("/admin/login/", {"username": f"guess{net}", "password": "x"},
                                     REMOTE_ADDR=f"2001:db8:5:{net:x}00::1").status_code)
    assert codes.count(429) >= 10 and codes[:30].count(429) == 0
    # Wrong passwords for one user name from ever new networks are limited per user name.
    spellings = ["Owner", "ｏｗｎｅｒ", "OWNER"]  # the login form reads full-width letters as plain ones
    codes = [client.post("/admin/login/", {"username": spellings[i % 3], "password": f"wrong{i}"},
                         REMOTE_ADDR=f"198.51.100.{i}").status_code for i in range(12)]
    assert codes[:10] == [200] * 10 and codes[10:] == [429, 429]
    assert client.post("/admin/login/", {"username": "owner", "password": "a-Long-pass-123"},
                       REMOTE_ADDR="198.51.100.99").status_code == 429


def test_guessing_a_user_name_does_not_lock_out_a_browser_that_signed_in_before():
    from django.test import Client

    tenant, *_ = make_salon()
    make_member(tenant, role=Membership.Role.OWNER, username="owner")
    own = Client()
    assert own.post("/admin/login/", {"username": "owner", "password": "a-Long-pass-123"},
                    REMOTE_ADDR="203.0.113.5").status_code == 302
    own.post("/admin/logout/", REMOTE_ADDR="203.0.113.5")
    attacker = Client()
    for i in range(40):
        attacker.post("/admin/login/", {"username": "owner", "password": f"wrong{i}"}, REMOTE_ADDR=f"198.51.100.{i}")
    assert attacker.post("/admin/login/", {"username": "owner", "password": "a-Long-pass-123"},
                         REMOTE_ADDR="198.51.100.200").status_code == 429
    assert own.post("/admin/login/", {"username": "owner", "password": "a-Long-pass-123"},
                    REMOTE_ADDR="203.0.113.5").status_code == 302
    # The remembered browser is only known for that user name, and the cookie cannot be made up.
    forged = Client()
    forged.cookies["known_login"] = "owner"
    assert forged.post("/admin/login/", {"username": "owner", "password": "a-Long-pass-123"},
                       REMOTE_ADDR="198.51.100.201").status_code == 429


def test_mailbox_ignores_tags_and_gmail_dots():
    assert ratelimit.mailbox("Victim+1@Example.ch") == "victim@example.ch"
    assert ratelimit.mailbox("v.i.c.t.i.m+x@googlemail.com") == "victim@gmail.com"
    assert ratelimit.mailbox("first.last@example.ch") == "first.last@example.ch"


def test_event_signups_cannot_flood_one_inbox_with_tagged_addresses(client):
    from signups.models import Session

    tenant, *_ = make_salon()
    session = Session.objects.create(tenant=tenant, title="Evening", place="Salon",
                                     starts_at=timezone.now() + timedelta(days=5), ends_at=timezone.now() + timedelta(days=5, hours=2))
    for i in range(60):
        client.post(f"/s/{session.public_id}/", {"name": "N", "email": f"victim+{i}@example.ch", "adults": 1, "children": 0},
                    REMOTE_ADDR=f"2001:db8:9:{i // 10:x}00::1")
    assert len([m for m in mail.outbox if m.to[0].startswith("victim")]) == 3
    statuses = [client.post(f"/s/{session.public_id}/", {"name": "N", "email": f"p{i}@example.ch", "adults": 1, "children": 0},
                            REMOTE_ADDR=f"2001:db8:9:{i % 200:x}00::1").status_code for i in range(40)]
    assert 429 in statuses  # the /48 has a limit of its own


def test_moving_a_voucher_paid_booking_past_the_vouchers_last_day_is_refused():
    tenant, cut, *_ = make_salon()
    day = timezone.localtime(tomorrow_at(tenant, 10)).date()
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("50"), balance=Decimal("50"), status=Voucher.Status.ACTIVE,
                                     valid_until=day)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), voucher_code=voucher.code, verified=True,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    with pytest.raises(rules.BookingError) as exc:
        rules.reschedule_booking(booking, tomorrow_at(tenant, 10) + timedelta(days=2))
    assert exc.value.code == rules.BAD_VOUCHER
    rules.reschedule_booking(booking, tomorrow_at(tenant, 15))  # the same day is fine


def test_only_managers_see_the_link_that_acts_for_the_customer(client):
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    assert booking.token not in client.get(f"/admin/salon/booking/{booking.pk}/change/").content.decode()
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    assert booking.token in client.get(f"/admin/salon/booking/{booking.pk}/change/").content.decode()


def test_anonymising_removes_the_person_everywhere_and_signs_them_out(client):
    from django.test import Client

    from signups.models import Session, Signup

    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("Alice Example", "alice@example.ch"))
    Review.objects.create(tenant=tenant, booking=booking, author="Alice E.", rating=5, comment="Alice from Bern says hi")
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("50"), valid_until=timezone.localdate() + timedelta(days=30),
                                     buyer_name="Alice Example", buyer_email="Alice@example.ch", message="For mum, love Alice")
    event = Session.objects.create(tenant=tenant, title="Evening", place="Salon",
                                   starts_at=timezone.now() + timedelta(days=5), ends_at=timezone.now() + timedelta(days=5, hours=2))
    Signup.objects.create(session=event, name="Alice Example", email="alice@example.ch")
    browser = Client()
    session = browser.session
    session[f"customer:{tenant.pk}"] = booking.customer_id
    session.save()
    browser.cookies["sessionid"] = session.session_key
    assert "Alice" in browser.get("/me/").content.decode()

    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    client.post("/admin/salon/customer/", {"action": "anonymise", "_selected_action": [booking.customer_id], "index": 0})
    voucher.refresh_from_db()
    assert (voucher.buyer_name, voucher.buyer_email, voucher.message) == ("", "", "")
    assert not Signup.objects.filter(email__icontains="alice").exists()
    assert Review.objects.get(booking=booking).comment == ""
    assert "Alice" not in browser.get("/me/", follow=True).content.decode()


def _stripe_event(body, secret="whsec_x"):
    import hashlib as _h
    import hmac as _hm
    import json
    import time

    raw = json.dumps(body).encode()
    stamp = int(time.time())
    sig = _hm.new(secret.encode(), f"{stamp}.".encode() + raw, _h.sha256).hexdigest()
    return RequestFactory().post("/payments/webhook/", raw, content_type="application/json",
                                 HTTP_STRIPE_SIGNATURE=f"t={stamp},v1={sig}")


def test_stripe_events_must_match_the_key_mode_and_the_salons_account(client):
    from modules.stripe import StripeCheckout
    from salon.models import Payment

    paid = {"id": "cs_1", "payment_status": "paid", "amount_total": 5000, "currency": "chf"}
    with override_settings(STRIPE_WEBHOOK_SECRET="whsec_a,whsec_x", STRIPE_SECRET_KEY="sk_live_abc"):
        assert StripeCheckout().parse_webhook(_stripe_event({"type": "checkout.session.completed", "livemode": False,
                                                             "data": {"object": paid}})) is None
        result = StripeCheckout().parse_webhook(_stripe_event({"type": "checkout.session.completed", "livemode": True,
                                                               "account": "acct_other", "data": {"object": paid}}))
        assert result is not None and result.account == "acct_other"

    tenant, *_ = make_salon()
    tenant.payment_account = "acct_salon"
    tenant.save()
    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("50"), valid_until=timezone.localdate() + timedelta(days=30),
                                     buyer_email="buyer@example.ch")
    Payment.objects.create(tenant=tenant, voucher=voucher, amount=Decimal("50"), currency="CHF", provider_ref="cs_1")
    for account, active in (("acct_other", False), ("", False), ("acct_salon", True)):
        event = {"type": "checkout.session.completed", "livemode": True, "account": account, "data": {"object": paid}}
        request = _stripe_event(event)
        with override_settings(STRIPE_WEBHOOK_SECRET="whsec_x", STRIPE_SECRET_KEY="sk_live_abc",
                               PAYMENT_BACKEND="modules.stripe.StripeCheckout"):
            client.post("/payments/webhook/", request.body, content_type="application/json",
                        HTTP_STRIPE_SIGNATURE=request.headers["Stripe-Signature"])
        voucher.refresh_from_db()
        assert (voucher.status == Voucher.Status.ACTIVE) is active
    assert len([m for m in mail.outbox if m.to == ["buyer@example.ch"]]) == 1
