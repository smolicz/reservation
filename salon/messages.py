"""Emails to customers and to the salon."""
import logging
from dataclasses import dataclass

from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation

from modules.loader import get_notifier, get_sms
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


def to_customer(booking, kind: str, *, quiet: bool = False) -> bool:
    sent = send(
        booking.customer, kind, booking.tenant, quiet=quiet,
        booking=booking, customer=booking.customer, urls=booking_urls(booking),
    )
    phone = normalise_phone(booking.customer.phone)
    if kind in SMS_KINDS and phone:
        get_sms().send(phone, sms_text(booking, kind))
    return sent


def to_salon(booking, kind: str) -> None:
    """Tell the salon and the team member. Never raises: the customer's action already happened."""
    addresses = {a for a in (booking.tenant.notify_email, booking.employee.email) if a}
    for address in sorted(addresses):
        send(
            Recipient(address), kind, booking.tenant, quiet=True,
            booking=booking, customer=booking.customer, urls=booking_urls(booking),
        )
