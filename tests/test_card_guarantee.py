"""A saved card secures online bookings; fees for missed appointments and late cancellations go to it."""
import io
import json
import re
import urllib.error
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.cache import cache
from django.forms import modelform_factory
from django.test import override_settings
from django.utils import timezone

from modules.payments import WebhookResult
from salon import booking as rules
from salon.models import Booking, CardGuarantee, Payment
from tenants.models import Membership, Tenant
from tests.salon_factories import make_member, make_salon, make_tenant, tomorrow_at
from tests.test_abuse_cases import FakeCheckout, _stripe_event

pytestmark = pytest.mark.django_db
CARDS = "tests.test_card_guarantee.FakeCards"
CHARGED = []


class FakeCards(FakeCheckout):
    card_setup = True
    decline = False

    def start_card_setup(self, guarantee, return_url):
        guarantee.provider_ref, guarantee.customer_ref = f"cs_setup_{guarantee.pk}", "cus_1"
        guarantee.save(update_fields=["provider_ref", "customer_ref"])
        return "https://checkout.example/" + guarantee.provider_ref

    def charge_saved_card(self, payment, guarantee):
        CHARGED.append((payment.amount, guarantee.setup_ref))
        return not FakeCards.decline

    def parse_webhook(self, request):
        data = json.loads(request.body)
        return WebhookResult(provider_ref=data["ref"], paid=False, setup_ref=data.get("setup"), account=data.get("account"))


GUARANTEE = {"card_guarantee": True, "no_show_fee_percent": 50, "late_cancel_fee_percent": 25, "cancel_hours": 24}


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()
    CHARGED.clear()
    FakeCards.decline = False


def iso(dt):
    return timezone.localtime(dt).isoformat(timespec="minutes")


def card_booking(client, tenant, service, hour=10):
    """Book online, confirm by the email link and save a card. Returns the confirmed booking."""
    client.post("/book/", {"s": service.pk, "e": "any", "t": iso(tomorrow_at(tenant, hour)), "name": "Eva",
                           "email": "eva@example.ch", "accept": "on"})
    booking = Booking.objects.get(starts_at=tomorrow_at(tenant, hour))
    assert booking.status == Booking.Status.PENDING and booking.card_guarantee
    assert client.post(f"/b/{booking.token}/confirm/").url == f"/b/{booking.token}/"
    page = client.get(f"/b/{booking.token}/").content.decode()
    assert 'value="pay"' in page and re.search(r"50\s?%", page)
    r = client.post(f"/b/{booking.token}/", {"action": "pay"})
    assert r.url.startswith("https://checkout.example/cs_setup_")
    guarantee = CardGuarantee.objects.get(booking=booking)
    client.post("/payments/webhook/", json.dumps({"ref": guarantee.provider_ref, "setup": "seti_1", "account": ""}),
                content_type="application/json")
    booking.refresh_from_db()
    return booking


@override_settings(PAYMENT_BACKEND=CARDS)
def test_an_online_booking_is_confirmed_once_a_card_is_saved_and_nothing_is_charged(client):
    tenant, cut, *_ = make_salon(**GUARANTEE)
    assert re.search(r"50\s?%", client.get("/").content.decode())  # the terms are on the salon page
    booking = card_booking(client, tenant, cut)
    assert booking.status == Booking.Status.CONFIRMED and booking.payment == Booking.Payment.AT_SALON
    assert CardGuarantee.objects.get().status == CardGuarantee.Status.SAVED
    assert not Payment.objects.exists() and not CHARGED
    assert "bestätigt" in mail.outbox[-2].subject and mail.outbox[-2].to == ["eva@example.ch"]
    # A repeated callback changes nothing.
    client.post("/payments/webhook/", json.dumps({"ref": CardGuarantee.objects.get().provider_ref, "setup": "seti_2", "account": ""}),
                content_type="application/json")
    assert CardGuarantee.objects.get().setup_ref == "seti_1"


@override_settings(PAYMENT_BACKEND=CARDS)
def test_no_card_without_a_fee_for_bookings_by_the_team_or_without_a_provider_that_saves_cards(client):
    tenant, cut, _colour, anna, _ben = make_salon(**{**GUARANTEE, "no_show_fee_percent": 0, "late_cancel_fee_percent": 0})
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    assert not booking.card_guarantee and booking.payment == Booking.Payment.AT_SALON

    tenant.no_show_fee_percent = 50
    tenant.save()
    staff = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 12), employee=anna, by_staff=True,
                                 details=rules.CustomerDetails("E", "e@example.ch"))
    assert not staff.card_guarantee and staff.status == Booking.Status.CONFIRMED
    with override_settings(PAYMENT_BACKEND="modules.payments.PayOnArrival"):
        plain = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 14), details=rules.CustomerDetails("E", "e@example.ch"))
    assert not plain.card_guarantee


@override_settings(PAYMENT_BACKEND=CARDS)
def test_a_card_saved_with_another_account_does_not_confirm(client):
    tenant, cut, *_ = make_salon(**GUARANTEE, payment_account="acct_salon")
    client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(tomorrow_at(tenant, 10)), "name": "Eva",
                           "email": "eva@example.ch", "accept": "on"})
    booking = Booking.objects.get()
    client.post(f"/b/{booking.token}/confirm/")
    client.post(f"/b/{booking.token}/", {"action": "pay"})
    guarantee = CardGuarantee.objects.get()
    client.post("/payments/webhook/", json.dumps({"ref": guarantee.provider_ref, "setup": "seti_1", "account": "acct_other"}),
                content_type="application/json")
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING
    client.post("/payments/webhook/", json.dumps({"ref": guarantee.provider_ref, "setup": "seti_1", "account": "acct_salon"}),
                content_type="application/json")
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CONFIRMED


@override_settings(PAYMENT_BACKEND=CARDS)
def test_a_card_saved_after_the_time_was_taken_cancels_without_charging(client):
    tenant, cut, _colour, anna, ben = make_salon(**GUARANTEE)
    ben.delete()
    client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(tomorrow_at(tenant, 10)), "name": "Eva",
                           "email": "eva@example.ch", "accept": "on"})
    booking = Booking.objects.get()
    client.post(f"/b/{booking.token}/confirm/")
    client.post(f"/b/{booking.token}/", {"action": "pay"})
    Booking.objects.filter(pk=booking.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), employee=anna, by_staff=True,
                         details=rules.CustomerDetails("Other", "o@example.ch"))
    rules.card_saved(CardGuarantee.objects.get(), "seti_1")
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED and not CHARGED


@override_settings(PAYMENT_BACKEND=CARDS)
def test_a_no_show_fee_is_charged_once_and_a_declined_card_can_be_tried_again(client):
    tenant, cut, *_ = make_salon(**GUARANTEE)
    booking = card_booking(client, tenant, cut)
    assert rules.charge_fee(booking) == "none"  # not missed yet

    rules.set_visit_status(booking, Booking.Status.NO_SHOW)
    FakeCards.decline = True
    assert rules.charge_fee(booking) == "declined"
    assert Payment.objects.get().status == Payment.Status.FAILED
    FakeCards.decline = False
    mail.outbox.clear()
    assert rules.charge_fee(booking) == "charged"
    assert rules.charge_fee(booking) == "already"
    fee = Payment.objects.get(status=Payment.Status.PAID)
    assert fee.is_fee and fee.amount == Decimal("40.00")  # 50% of 80
    assert CHARGED == [(Decimal("40.00"), "seti_1"), (Decimal("40.00"), "seti_1")]
    assert [m.to for m in mail.outbox] == [["eva@example.ch"]] and "CHF 40.–" in mail.outbox[0].body


@override_settings(PAYMENT_BACKEND=CARDS)
def test_only_a_late_cancellation_by_the_customer_costs_a_fee(client):
    tenant, cut, *_ = make_salon(**GUARANTEE)
    early = card_booking(client, tenant, cut, 10)
    rules.cancel_booking(early)  # three days ahead: free
    assert rules.charge_fee(early) == "none"

    late = card_booking(client, tenant, cut, 12)
    salon = card_booking(client, tenant, cut, 14)
    soon = timezone.now() + timedelta(days=3) - timedelta(hours=2)
    # The customer calls two hours before; the team cancels for them.
    rules.cancel_booking(late, by_salon=True, asked_by_customer=True, now=max(soon, late.cancel_deadline))
    rules.cancel_booking(salon, by_salon=True, now=max(soon, salon.cancel_deadline))
    late.refresh_from_db()
    assert not late.cancelled_by_salon
    assert rules.fee_for(late) == Decimal("20.00")  # 25% of 80
    assert rules.charge_fee(late) == "charged"
    assert rules.charge_fee(salon) == "none"  # the salon cancelled: no fee


@override_settings(PAYMENT_BACKEND=CARDS)
def test_only_managers_charge_fees_in_the_back_office(client):
    tenant, cut, *_ = make_salon(**GUARANTEE)
    booking = card_booking(client, tenant, cut)
    rules.set_visit_status(booking, Booking.Status.NO_SHOW)
    data = {"action": "charge_fee", "_selected_action": [booking.pk], "index": 0}

    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    assert "charge_fee" not in client.get("/admin/salon/booking/").content.decode()
    client.post("/admin/salon/booking/", data)
    assert not CHARGED

    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    client.post("/admin/salon/booking/", data)
    assert len(CHARGED) == 1
    page = client.get(f"/admin/salon/booking/{booking.pk}/change/").content.decode()
    assert "40.00" in page


@override_settings(PAYMENT_BACKEND=CARDS)
def test_the_team_cancels_for_a_customer_without_telling_them_the_salon_cancelled(client):
    tenant, cut, *_ = make_salon(**GUARANTEE)
    booking = card_booking(client, tenant, cut)
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    mail.outbox.clear()
    client.post("/admin/salon/booking/", {"action": "cancel_for_customer", "_selected_action": [booking.pk], "index": 0})
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED and not booking.cancelled_by_salon
    assert len(mail.outbox) == 1 and "salon had to cancel" not in mail.outbox[0].body


# --- Stripe -----------------------------------------------------------------------------------------


def _response(body):
    return io.BytesIO(json.dumps(body).encode())


class _Context:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return _response(self.body)

    def __exit__(self, *exc):
        return False


@override_settings(STRIPE_SECRET_KEY="sk_test_abc", STRIPE_WEBHOOK_SECRET="whsec_x")
def test_stripe_reports_a_saved_card_only_with_a_proper_setup_intent():
    from modules.stripe import StripeCheckout

    session = {"id": "cs_9", "mode": "setup", "status": "complete", "setup_intent": "seti_123"}
    result = StripeCheckout().parse_webhook(_stripe_event(
        {"type": "checkout.session.completed", "livemode": False, "data": {"object": session}}))
    assert result.setup_ref == "seti_123" and result.paid is False and result.provider_ref == "cs_9"
    for bad in ({**session, "setup_intent": "seti_1/../../charges"}, {**session, "status": "open"}):
        assert StripeCheckout().parse_webhook(_stripe_event(
            {"type": "checkout.session.completed", "livemode": False, "data": {"object": bad}})) is None


@override_settings(STRIPE_SECRET_KEY="sk_test_abc")
def test_stripe_saves_and_charges_a_card_on_the_salons_account():
    from modules.stripe import StripeCheckout

    tenant, cut, *_ = make_salon(**GUARANTEE, payment_account="acct_salon")
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    guarantee = CardGuarantee.objects.create(tenant=tenant, booking=booking)
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request)
        path = request.full_url.removeprefix("https://api.stripe.com/v1/")
        if path == "customers":
            return _Context({"id": "cus_7"})
        if path == "checkout/sessions":
            return _Context({"id": "cs_7", "url": "https://checkout.stripe.com/c/cs_7"})
        if path == "setup_intents/seti_7":
            return _Context({"id": "seti_7", "status": "succeeded", "customer": "cus_7", "payment_method": "pm_7"})
        if path == "payment_intents":
            return _Context({"id": "pi_7", "status": "succeeded", "amount": 4000, "currency": "chf"})
        raise AssertionError(path)

    with mock.patch("urllib.request.urlopen", fake_urlopen):
        url = StripeCheckout().start_card_setup(guarantee, "https://salon.example/b/x/")
        assert url == "https://checkout.stripe.com/c/cs_7"
        guarantee.refresh_from_db()
        assert (guarantee.provider_ref, guarantee.customer_ref) == ("cs_7", "cus_7")
        setup = dict(pair.split("=", 1) for pair in calls[1].data.decode().split("&"))
        assert setup["mode"] == "setup" and setup["customer"] == "cus_7"
        assert all(c.headers["Stripe-account"] == "acct_salon" for c in calls)

        guarantee.setup_ref = "seti_7"
        fee = Payment.objects.create(tenant=tenant, booking=booking, amount=Decimal("40"), currency="CHF", is_fee=True)
        assert StripeCheckout().charge_saved_card(fee, guarantee) is True
        charge = dict(pair.split("=", 1) for pair in calls[-1].data.decode().split("&"))
        assert charge["amount"] == "4000" and charge["off_session"] == "true" and charge["payment_method"] == "pm_7"
        assert calls[-1].headers["Idempotency-key"] == f"fee-{fee.pk}"

    def declined(request, timeout):
        if "setup_intents" in request.full_url:
            return _Context({"id": "seti_7", "status": "succeeded", "customer": "cus_7", "payment_method": "pm_7"})
        raise urllib.error.HTTPError(request.full_url, 402, "card_declined", {}, io.BytesIO(b"{}"))

    with mock.patch("urllib.request.urlopen", declined):
        assert StripeCheckout().charge_saved_card(fee, guarantee) is False

    guarantee.setup_ref = "seti_7/../../v1/refunds"
    with mock.patch("urllib.request.urlopen", side_effect=AssertionError("no request")):
        assert StripeCheckout().charge_saved_card(fee, guarantee) is False


def test_a_card_guarantee_needs_a_fee():
    tenant = make_tenant(card_guarantee=True)
    with pytest.raises(ValidationError) as caught:
        tenant.full_clean()
    assert list(caught.value.error_dict) == ["card_guarantee"]
    tenant.late_cancel_fee_percent = 20
    tenant.full_clean()


def test_a_form_without_the_field_shows_the_problem_at_the_top():
    tenant = make_tenant(card_guarantee=True)
    form = modelform_factory(Tenant, fields=["name"])({"name": "New name"}, instance=tenant)
    assert not form.is_valid()
    assert form.non_field_errors() and "card_guarantee" not in form.errors
