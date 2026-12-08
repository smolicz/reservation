"""The rules of booking. Views, the back office and commands call these; nothing else writes status."""
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from modules.loader import get_payments
from salon import availability, messages
from salon.models import Booking, BookingItem, Customer, Payment, PromoCode, Voucher, VoucherUse
from tenants.models import Tenant

MAX_SERVICES = 6
MAX_OPEN_HOLDS = 3  # unconfirmed bookings one email address may hold at a time


class BookingError(Exception):
    """A booking could not be made or changed; the message is shown to the person."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


SLOT_TAKEN = "slot_taken"
TOO_LATE = "too_late"
CLOSED = "closed"
BAD_PROMO = "bad_promo"
BAD_VOUCHER = "bad_voucher"
NOT_ALLOWED = "not_allowed"
TOO_MANY = "too_many"


@dataclass
class CustomerDetails:
    name: str
    email: str
    phone: str = ""
    marketing_ok: bool = False


def _lock_tenant(tenant) -> Tenant:
    """Serialise all booking writes of one tenant (row lock on PostgreSQL; SQLite locks the file)."""
    return Tenant.objects.select_for_update().get(pk=tenant.pk)


def find_customer(tenant, details: CustomerDetails) -> Customer:
    email = details.email.strip().lower()
    customer = Customer.objects.filter(tenant=tenant, email=email).first() if email else None
    if customer is None:
        customer = Customer.objects.create(
            tenant=tenant, name=details.name, email=email, phone=details.phone, marketing_ok=details.marketing_ok
        )
    else:
        changed = []
        if details.phone and details.phone != customer.phone:
            customer.phone = details.phone
            changed.append("phone")
        if details.marketing_ok and not customer.marketing_ok:
            customer.marketing_ok = True
            changed.append("marketing_ok")
        if changed:
            customer.save(update_fields=changed)
    return customer


def find_promo(tenant, code: str, day) -> PromoCode | None:
    code = (code or "").strip().upper()
    if not code:
        return None
    promo = PromoCode.objects.filter(tenant=tenant, code=code).first()
    if promo is None or not promo.usable(day):
        raise BookingError(BAD_PROMO)
    return promo


def find_voucher(tenant, code: str, day, lock=False) -> Voucher | None:
    code = (code or "").strip().upper().replace(" ", "")
    if not code:
        return None
    if "-" not in code and len(code) == 16:
        code = "-".join(code[i : i + 4] for i in range(0, 16, 4))
    qs = Voucher.objects.filter(tenant=tenant, code=code)
    if lock:
        qs = qs.select_for_update()
    voucher = qs.first()
    if voucher is None or not voucher.usable(day):
        raise BookingError(BAD_VOUCHER)
    return voucher


def needs_online_payment(tenant) -> bool:
    return tenant.require_prepayment and get_payments().online


def create_booking(
    tenant, services, start, *, employee=None, details: CustomerDetails = None, customer=None,
    note: str = "", promo_code: str = "", voucher_code: str = "", verified: bool = False,
    by_staff: bool = False, now=None,
) -> Booking:
    """Book services for one start time.

    ``verified`` means the customer's email address is known to be theirs (they
    are signed in), so no confirmation email is needed. Bookings by the team
    are confirmed at once and may lie outside the online booking hours, but
    never overlap another booking.
    """
    now = now or timezone.now()
    services = list(services)
    if not services or len(services) > MAX_SERVICES:
        raise BookingError(NOT_ALLOWED)
    if not by_staff and not tenant.booking_enabled:
        raise BookingError(CLOSED)
    duration, busy = availability.total_minutes(services)
    ends_at = start + timedelta(minutes=duration)
    blocked_until = start + timedelta(minutes=busy)
    day = timezone.localtime(start, tenant.zone).date()

    with transaction.atomic():
        tenant = _lock_tenant(tenant)
        if by_staff:
            if employee is None:
                raise BookingError(NOT_ALLOWED)
            if availability.conflicts(employee, start, blocked_until, now):
                raise BookingError(SLOT_TAKEN)
        else:
            slots = availability.free_slots(tenant, services, day, employee, now)
            match = next((s for s in slots if s.start == start), None)
            if match is None:
                raise BookingError(SLOT_TAKEN)
            employee = match.employee
        promo = find_promo(tenant, promo_code, day)
        voucher = find_voucher(tenant, voucher_code, day, lock=True)
        if customer is None:
            customer = find_customer(tenant, details)
        if not by_staff and not verified:
            holds = Booking.objects.filter(
                customer=customer, status=Booking.Status.PENDING, hold_until__gt=now, payment=Booking.Payment.AT_SALON
            ).count()
            if holds >= MAX_OPEN_HOLDS:
                raise BookingError(TOO_MANY)

        total = sum((s.price for s in services), Decimal("0"))
        discount = promo.discount(total) if promo else Decimal("0")
        voucher_amount = min(voucher.balance, total - discount) if voucher else Decimal("0")
        confirmed = by_staff or verified
        online = (not by_staff) and needs_online_payment(tenant) and total - discount - voucher_amount > 0

        booking = Booking.objects.create(
            tenant=tenant, customer=customer, employee=employee, starts_at=start, ends_at=ends_at,
            blocked_until=blocked_until, note=note, total=total, discount=discount,
            voucher_amount=voucher_amount, promo=promo,
            source=Booking.Source.STAFF if by_staff else Booking.Source.ONLINE,
            status=Booking.Status.CONFIRMED if confirmed and not online else Booking.Status.PENDING,
            confirmed_at=now if confirmed and not online else None,
            hold_until=None if confirmed and not online else now + timedelta(minutes=tenant.hold_minutes),
            payment=Booking.Payment.OPEN if online else Booking.Payment.AT_SALON,
        )
        BookingItem.objects.bulk_create(
            BookingItem(
                booking=booking, service=s, name=s.name, duration_minutes=s.duration_minutes,
                price=s.price, price_is_from=s.price_is_from, position=i,
            )
            for i, s in enumerate(services)
        )
        if voucher_amount:
            voucher.balance -= voucher_amount
            voucher.save(update_fields=["balance"])
            VoucherUse.objects.create(voucher=voucher, booking=booking, amount=voucher_amount)

    if booking.status == Booking.Status.CONFIRMED:
        messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=by_staff)
        if not by_staff:
            messages.to_salon(booking, messages.SALON_BOOKED)
    elif not confirmed:
        messages.to_customer(booking, messages.BOOKING_CONFIRM)
    return booking


def _release_voucher(booking) -> None:
    for use in booking.voucher_uses.select_related("voucher").select_for_update():
        voucher = Voucher.objects.select_for_update().get(pk=use.voucher_id)
        voucher.balance += use.amount
        voucher.save(update_fields=["balance"])
        use.delete()
    if booking.voucher_amount:
        booking.voucher_amount = Decimal("0")
        booking.save(update_fields=["voucher_amount"])


def start_payment(booking, return_url: str) -> str:
    """Open an online checkout for what is still due; returns the provider's address."""
    now = timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if booking.status != Booking.Status.PENDING or booking.starts_at <= now:
            raise BookingError(NOT_ALLOWED)
        if booking.hold_until is None or booking.hold_until <= now:
            if availability.conflicts(booking.employee, booking.starts_at, booking.blocked_until, now, booking):
                _cancel(booking, now, by_salon=False)
                raise BookingError(SLOT_TAKEN)
        # Keep the time while the customer is at the checkout.
        booking.hold_until = now + timedelta(minutes=max(booking.tenant.hold_minutes, 30))
        booking.save(update_fields=["hold_until"])
        payment = Payment.objects.create(
            tenant=booking.tenant, booking=booking, amount=booking.amount_due, currency=booking.tenant.currency
        )
    return get_payments().start(payment, return_url)


def confirm_booking(booking, now=None) -> str:
    """The customer proved their email address. Returns confirmed / pay / expired / already / cancelled."""
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if booking.status == Booking.Status.CANCELLED:
            return "cancelled"
        if booking.status != Booking.Status.PENDING:
            return "already"
        if booking.starts_at <= now:
            return "expired"
        if booking.hold_until is None or booking.hold_until <= now:
            # The hold ran out; take the time if it is still free.
            if availability.conflicts(booking.employee, booking.starts_at, booking.blocked_until, now, booking):
                _cancel(booking, now, by_salon=False)
                return "expired"
            booking.hold_until = now + timedelta(minutes=booking.tenant.hold_minutes)
            booking.save(update_fields=["hold_until"])
        if booking.payment == Booking.Payment.OPEN:
            return "pay"
        _mark_confirmed(booking, now)
    messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=True)
    messages.to_salon(booking, messages.SALON_BOOKED)
    return "confirmed"


def _mark_confirmed(booking, now) -> None:
    booking.status = Booking.Status.CONFIRMED
    booking.confirmed_at = now
    booking.hold_until = None
    booking.save(update_fields=["status", "confirmed_at", "hold_until"])


def payment_received(payment, amount_minor=None, currency=None, now=None) -> bool:
    """Called for a genuine provider callback. Returns True when something changed."""
    now = now or timezone.now()
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.status == Payment.Status.PAID:
            return False
        expected = int((payment.amount * 100).to_integral_value())
        if amount_minor is not None and amount_minor != expected:
            payment.status = Payment.Status.FAILED
            payment.save(update_fields=["status"])
            return False
        if currency and currency.upper() != payment.currency.upper():
            payment.status = Payment.Status.FAILED
            payment.save(update_fields=["status"])
            return False
        payment.status, payment.paid_at = Payment.Status.PAID, now
        payment.save(update_fields=["status", "paid_at"])
        booking = payment.booking
        voucher = payment.voucher
        refund_needed = False
        if booking is not None:
            booking.payment = Booking.Payment.PAID
            booking.save(update_fields=["payment"])
            confirmed = False
            if booking.status == Booking.Status.PENDING:
                taken = availability.conflicts(booking.employee, booking.starts_at, booking.blocked_until, now, booking)
                if taken or booking.starts_at <= now:
                    # Paid too late: the time is gone. The salon refunds (it is told below).
                    _cancel(booking, now, by_salon=False)
                    refund_needed = True
                else:
                    _mark_confirmed(booking, now)
                    confirmed = True
        if voucher is not None:
            from salon import vouchers

            vouchers.activate(voucher, now)
    if booking is not None and confirmed:
        messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=True)
        messages.to_salon(booking, messages.SALON_BOOKED)
    if booking is not None and refund_needed:
        messages.to_customer(booking, messages.BOOKING_CANCELLED, quiet=True)
        messages.to_salon(booking, messages.SALON_REFUND)
    return True


def _cancel(booking, now, by_salon: bool) -> None:
    booking.status = Booking.Status.CANCELLED
    booking.cancelled_at = now
    booking.cancelled_by_salon = by_salon
    booking.hold_until = None
    booking.save(update_fields=["status", "cancelled_at", "cancelled_by_salon", "hold_until"])
    _release_voucher(booking)


def cancel_booking(booking, *, by_salon: bool = False, now=None, notify: bool = True) -> None:
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if booking.status == Booking.Status.CANCELLED:
            return
        if not by_salon and not booking.customer_may_change(now):
            raise BookingError(TOO_LATE)
        was_pending = booking.status == Booking.Status.PENDING
        _cancel(booking, now, by_salon)
    if notify and not (was_pending and not by_salon):
        messages.to_customer(booking, messages.BOOKING_CANCELLED, quiet=True)
    if not by_salon and not was_pending:
        messages.to_salon(booking, messages.SALON_CANCELLED)


def reschedule_booking(booking, start, *, employee=None, by_salon: bool = False, now=None) -> None:
    """Move a booking to another time (and possibly another team member)."""
    now = now or timezone.now()
    tenant = booking.tenant
    with transaction.atomic():
        _lock_tenant(tenant)
        booking.refresh_from_db()
        if not by_salon and not booking.customer_may_change(now):
            raise BookingError(TOO_LATE)
        if booking.status not in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
            raise BookingError(NOT_ALLOWED)
        items = list(booking.items.select_related("service"))
        services = [i.service for i in items]
        if any(s is None for s in services):
            raise BookingError(NOT_ALLOWED)
        duration = sum(i.duration_minutes for i in items)
        busy = duration + sum(s.buffer_minutes for s in services)
        blocked_until = start + timedelta(minutes=busy)
        if by_salon:
            employee = employee or booking.employee
            if availability.conflicts(employee, start, blocked_until, now, booking):
                raise BookingError(SLOT_TAKEN)
        else:
            day = timezone.localtime(start, tenant.zone).date()
            slots = availability.free_slots(tenant, services, day, employee, now, exclude_booking=booking)
            match = next((s for s in slots if s.start == start), None)
            if match is None:
                raise BookingError(SLOT_TAKEN)
            employee = match.employee
        booking.starts_at = start
        booking.ends_at = start + timedelta(minutes=duration)
        booking.blocked_until = blocked_until
        booking.employee = employee
        booking.reminder_sent_at = None
        booking.save(update_fields=["starts_at", "ends_at", "blocked_until", "employee", "reminder_sent_at"])
    if booking.status == Booking.Status.CONFIRMED:
        messages.to_customer(booking, messages.BOOKING_CHANGED, quiet=True)
        messages.to_salon(booking, messages.SALON_CHANGED)


def send_reminders(now=None) -> int:
    """Remind customers of confirmed bookings coming up. Returns how many were sent."""
    now = now or timezone.now()
    sent = 0
    upcoming = Booking.objects.filter(
        status=Booking.Status.CONFIRMED, reminder_sent_at__isnull=True, starts_at__gt=now,
        starts_at__lte=now + timedelta(days=15), tenant__reminder_hours__gt=0, tenant__is_active=True,
    ).select_related("tenant", "customer", "employee")
    for booking in upcoming:
        if booking.starts_at - timedelta(hours=booking.tenant.reminder_hours) > now:
            continue
        # Claim the reminder first, so two runs at once do not both send it.
        claimed = Booking.objects.filter(pk=booking.pk, reminder_sent_at__isnull=True).update(reminder_sent_at=now)
        if claimed and booking.customer.email:
            if messages.to_customer(booking, messages.BOOKING_REMINDER, quiet=True):
                sent += 1
    return sent


def finish_past_bookings(now=None) -> int:
    """Mark confirmed bookings that ended as visited and ask for a review."""
    now = now or timezone.now()
    done = Booking.objects.filter(status=Booking.Status.CONFIRMED, ends_at__lte=now)
    count = 0
    for booking in done.select_related("tenant", "customer", "employee"):
        claimed = Booking.objects.filter(pk=booking.pk, status=Booking.Status.CONFIRMED).update(
            status=Booking.Status.COMPLETED, review_requested_at=now if booking.tenant.ask_for_reviews else None
        )
        if claimed:
            count += 1
            if booking.tenant.ask_for_reviews and booking.customer.email and booking.tenant.is_active:
                messages.to_customer(booking, messages.REVIEW_REQUEST, quiet=True)
    # Unconfirmed bookings are dropped once their time has passed or a day after the hold ran out;
    # this also gives back any gift voucher amount they reserved.
    stale = Booking.objects.filter(status=Booking.Status.PENDING).filter(
        Q(starts_at__lte=now) | Q(hold_until__lte=now - timedelta(days=1))
    )
    for booking in stale:
        with transaction.atomic():
            locked = Booking.objects.select_for_update().get(pk=booking.pk)
            if locked.status == Booking.Status.PENDING:
                _cancel(locked, now, by_salon=False)
    return count
