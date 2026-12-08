"""Emails to customers and to the salon."""
import logging
from dataclasses import dataclass

from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation

from modules.loader import get_notifier, get_sms
from modules.sms import allowed as sms_allowed
from modules.sms import normalise_phone
from modules.notifications import Message, NotificationError

log = logging.getLogger(__name__)

BOOKING_CONFIRM = "booking_confirm"
BOOKING_CONFIRMED = "booking_confirmed"
BOOKING_CHANGED = "booking_changed"
BOOKING_CANCELLED = "booking_cancelled"
BOOKING_REMINDER = "booking_reminder"
REVIEW_REQUEST = "review_request"
LOGIN_LINK = "login_link"
VOUCHER_ISSUED = "voucher_issued"
SALON_BOOKED = "salon_booked"
SALON_CHANGED = "salon_changed"
SALON_CANCELLED = "salon_cancelled"
SALON_REFUND = "salon_refund"
SALON_REVIEW = "salon_review"


@dataclass(frozen=True)
class Recipient:
    email: str


def booking_urls(booking) -> dict:
    tenant = booking.tenant
    return {
        "confirm": tenant.absolute(reverse("salon:confirm", args=[booking.token])),
        "manage": tenant.absolute(reverse("salon:booking", args=[booking.token])),
        "ics": tenant.absolute(reverse("salon:booking_ics", args=[booking.token])),
        "review": tenant.absolute(reverse("salon:review", args=[booking.token])),
        "salon": tenant.absolute(reverse("salon:home")),
    }


def build(kind: str, tenant, **context) -> Message:
    context = {"tenant": tenant, **context}
    with translation.override(tenant.language), timezone.override(tenant.zone):
        subject = render_to_string(f"salon/email/{kind}_subject.txt", context)
        body = render_to_string(f"salon/email/{kind}_body.txt", context)
    return Message(
        kind=kind,
        subject=" ".join(subject.split()),
        body=body.strip() + "\n",
        sender_name=tenant.name,
        reply_to=tenant.email,
    )


def send(recipient, kind: str, tenant, *, quiet: bool = False, **context) -> bool:
    """Send one message. With quiet=True a failure is logged instead of raised."""
    try:
        get_notifier().send(recipient, build(kind, tenant, **context))
    except NotificationError:
        if not quiet:
            raise
        log.warning("Could not send %s to a recipient of tenant %s", kind, tenant.pk)
        return False
    return True


SMS_KINDS = {BOOKING_CONFIRMED, BOOKING_CHANGED, BOOKING_CANCELLED, BOOKING_REMINDER}


def sms_text(booking, kind: str) -> str:
    tenant = booking.tenant
    with translation.override(tenant.language), timezone.override(tenant.zone):
        return " ".join(render_to_string(
            "salon/sms.txt", {"kind": kind, "booking": booking, "tenant": tenant, "urls": booking_urls(booking)}
        ).split())


@dataclass(frozen=True)
class Contact:
    """Who a booking is for, as given with that booking."""

    name: str
    email: str
    phone: str


def contact(booking) -> Contact:
    customer = booking.customer
    return Contact(
        name=booking.contact_name or customer.name,
        email=customer.email,
        # The customer record only ever holds a phone from the team or a proven address.
        phone=booking.contact_phone or customer.phone,
    )


def sms_phone(booking) -> str | None:
    """The mobile number texts about this booking go to, if any.

    Only the number given with this very booking, and only once its email
    address is proven (or the team entered it): a stranger who types someone
    else's address into the form never receives anything about their bookings.
    """
    if booking.email_verified_at is None and booking.source != booking.Source.STAFF:
        return None
    phone = normalise_phone(booking.contact_phone)
    return phone if phone and sms_allowed(phone) else None


def to_customer(booking, kind: str, *, quiet: bool = False) -> bool:
    who = contact(booking)
    sent = send(
        booking.customer, kind, booking.tenant, quiet=quiet,
        booking=booking, customer=who, urls=booking_urls(booking),
    )
    phone = sms_phone(booking) if kind in SMS_KINDS else None
    if phone:
        get_sms().send(phone, sms_text(booking, kind))
    return sent


def to_salon(booking, kind: str) -> None:
    """Tell the salon and the team member. Never raises: the customer's action already happened."""
    addresses = {a for a in (booking.tenant.notify_email, booking.employee.email) if a}
    for address in sorted(addresses):
        send(
            Recipient(address), kind, booking.tenant, quiet=True,
            booking=booking, customer=contact(booking), urls=booking_urls(booking),
        )


def review_to_salon(review) -> None:
    """A new review waits to be checked. Never raises."""
    tenant = review.tenant
    if not tenant.notify_email:
        return
    url = tenant.absolute(reverse("admin:salon_review_change", args=[review.pk]))
    send(Recipient(tenant.notify_email), SALON_REVIEW, tenant, quiet=True, review=review, admin_url=url)
