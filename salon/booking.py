"""The rules of booking. Views, the back office and commands call these; nothing else writes status."""
import logging
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from modules.loader import get_payments
from modules.payments import PaymentProviderError
from salon import availability, loyalty, messages, packages, pricing, vouchers, waitlist
from salon.models import Booking, BookingItem, CardGuarantee, Customer, Payment, PromoCode, Voucher, VoucherUse
from tenants.models import Tenant

log = logging.getLogger(__name__)

MAX_SERVICES = availability.MAX_CHOICES
MAX_OPEN_HOLDS = 3  # unconfirmed or unpaid bookings one email address may hold at a time
# After the email address is proven, an unpaid booking may start a payment for this long.
# Holds are never renewed by just opening a link again, so nobody can keep a time
# blocked without paying.
PAY_WINDOW = timedelta(minutes=30)
CHECKOUT_HOLD = timedelta(minutes=30)
# Per network (see signups.ratelimit.client_key), per salon: times held at once without being
# confirmed or paid, and bookings left unconfirmed or unpaid within a day. Email addresses
# cost nothing, so the per-address limit alone would not stop anyone blocking times.
MAX_NETWORK_HOLDS = 3
MAX_NETWORK_UNFINISHED = 8
NETWORK_WINDOW = timedelta(hours=24)
# Online bookings, confirmed or not, so nobody can fill the calendar with appointments
# they never mean to keep: per booking, per customer and per network (minutes booked).
MAX_ONLINE_MINUTES = 8 * 60
MAX_UPCOMING_PER_CUSTOMER = 4
MAX_UPCOMING_MINUTES_PER_CUSTOMER = 8 * 60
MAX_UPCOMING_MINUTES_PER_NETWORK = 16 * 60
WIDE_NETWORK_FACTOR = 3  # an IPv6 /48 may hold this many times what one /56 may
# Staff have this long after a visit to mark a no-show before it counts as visited and
# the customer is asked for a review.
VISIT_GRACE = timedelta(hours=24)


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
BAD_PACKAGE = "bad_package"
NOT_ALLOWED = "not_allowed"
TOO_MANY = "too_many"
PAY_EXPIRED = "pay_expired"
TOO_OFTEN = "too_often"
LIMIT = "limit"


@dataclass
class CustomerDetails:
    name: str
    email: str
    phone: str = ""
    marketing_ok: bool = False


def _lock_tenant(tenant) -> Tenant:
    """Serialise all booking writes of one tenant (row lock on PostgreSQL; SQLite locks the file)."""
    return Tenant.objects.select_for_update().get(pk=tenant.pk)


def find_customer(tenant, details: CustomerDetails, *, trusted: bool = False, now=None) -> Customer:
    """The customer with this email address, created if new.

    Only ``trusted`` details (entered by the team, or by someone who proved
    the address) change an existing record. Anyone can type any address into
    the booking form, so until the address is proven a new record holds only
    the name and nothing that messages are sent to.
    """
    email = details.email.strip().lower()
    customer = Customer.objects.filter(tenant=tenant, email=email).first() if email else None
    if customer is None:
        customer = Customer.objects.create(
            tenant=tenant, name=details.name, email=email,
            phone=details.phone if trusted else "",
            marketing_ok=details.marketing_ok if trusted else False,
            verified_at=(now or timezone.now()) if trusted else None,
        )
    elif trusted:
        _update_customer(customer, details.name, details.phone, details.marketing_ok, now)
    return customer


def _update_customer(customer, name, phone=None, marketing_ok=False, now=None) -> None:
    """Copy details onto the record and mark the address as proven.

    A phone or news consent come only from the team or a signed-in customer.
    A confirmation link never brings them: whoever presses "confirm" might be
    confirming a booking someone else made with their address.
    """
    changed = []
    if name and (customer.verified_at is None or not customer.name or customer.name == "–"):
        customer.name = name
        changed.append("name")
    if phone and phone != customer.phone:
        customer.phone = phone
        changed.append("phone")
    if marketing_ok and not customer.marketing_ok:
        customer.marketing_ok = True
        changed.append("marketing_ok")
    if customer.verified_at is None:
        customer.verified_at = now or timezone.now()
        changed.append("verified_at")
    if changed:
        customer.save(update_fields=changed)


def _email_proven(booking, now, news: bool = False) -> None:
    """Someone with access to the booking's mailbox pressed "confirm".

    The booking's own details now count for this booking. The customer record
    gets the name only if it had none proven yet, and news by email only if
    they ticked it on the confirmation page themselves.
    """
    booking.email_verified_at = now
    _update_customer(booking.customer, booking.contact_name, None, news, now)


def _promo_still_valid(booking, now, start=None) -> bool:
    promo = booking.promo
    if promo is None:
        return True
    day = timezone.localtime(start or booking.starts_at, booking.tenant.zone).date()
    if not promo.is_active or (promo.valid_from and day < promo.valid_from) or (promo.valid_until and day > promo.valid_until):
        return False
    if promo.max_uses is not None:
        used = promo.bookings.filter(Booking.blocking(now)).exclude(pk=booking.pk).count()
        if used >= promo.max_uses:
            return False  # others used the code up while this hold had lapsed
    return True


def _hold_problem(booking, now) -> str | None:
    """Why a booking whose hold ran out cannot have its time back, if it cannot."""
    services = availability.booked_choices(booking)
    if booking.split:
        if availability.turns_conflict(booking.tenant, availability.booked_turns(booking), now, booking, services=services):
            return SLOT_TAKEN
        return None if _promo_still_valid(booking, now) else BAD_PROMO
    form = availability.booking_shape(booking)
    workers = [booking.employee, *booking.helpers.all()]
    if any(
        availability.conflicts(booking.tenant, member, booking.starts_at, form, now, booking, services=services)
        for member in workers
    ):
        return SLOT_TAKEN  # a team member, or a room or piece of equipment the services need
    if not _promo_still_valid(booking, now):
        return BAD_PROMO
    return None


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


def needs_online_payment(tenant, services=()) -> bool:
    """Paid online in advance: everything at this salon, or these services."""
    required = tenant.require_prepayment or any(s.require_prepayment for s in services)
    return required and get_payments().online


def needs_card_guarantee(tenant) -> bool:
    """Online bookings are secured with a saved card (when nothing is paid in advance)."""
    return (
        tenant.card_guarantee and get_payments().card_setup and not needs_online_payment(tenant)
        and bool(tenant.no_show_fee_percent or tenant.late_cancel_fee_percent)
    )


def _turns_shape(start, services, turns) -> availability.Shape:
    """The booking's own times when team members take turns: from the first preparation to the last clean-up."""
    minutes = lambda moment: int((moment - start).total_seconds() // 60)  # noqa: E731
    return availability.Shape(
        duration=sum(s.duration_minutes for s in services), busy=max(minutes(t.blocked_until) for t in turns),
        prep=-minutes(turns[0].busy_from),
    )


def create_booking(
    tenant, services, start, *, employee=None, details: CustomerDetails = None, customer=None,
    note: str = "", promo_code: str = "", voucher_code: str = "", package_code: str = "", verified: bool = False,
    by_staff: bool = False, client: str = "", client_wide: str = "", use_points: bool = False, now=None,
    members=None,
) -> Booking:
    """Book services for one start time.

    ``members`` (online only): a team member for each service, or None for anyone; they take turns.

    ``verified`` means the customer's email address is known to be theirs (they
    are signed in), so no confirmation email is needed. Bookings by the team
    are confirmed at once and may lie outside the online booking hours, but
    never overlap another booking. ``use_points`` spends loyalty points for
    money off, only for a signed-in customer.
    """
    now = now or timezone.now()
    services = list(services)
    if not services or len(services) > MAX_SERVICES:
        raise BookingError(NOT_ALLOWED)
    if not by_staff and not tenant.booking_enabled:
        raise BookingError(CLOSED)
    duration, busy = availability.total_minutes(services)
    if not by_staff and busy > MAX_ONLINE_MINUTES:
        raise BookingError(LIMIT)
    day = timezone.localtime(start, tenant.zone).date()

    turns = ()
    with transaction.atomic():
        tenant = _lock_tenant(tenant)
        if by_staff:
            if employee is None:
                raise BookingError(NOT_ALLOWED)
            services = pricing.adjusted(services, employee, start, tenant.zone)
            form = availability.shape(services)
            if availability.conflicts(tenant, employee, start, form, now, services=services):
                raise BookingError(SLOT_TAKEN)
            helpers = availability.helpers_for(tenant, services, start, form, employee, now)
            if helpers is None:
                raise BookingError(SLOT_TAKEN)  # not enough team members free for a service that needs several
        else:
            slots = availability.free_slots(tenant, services, day, employee, now, members=members)
            match = next((s for s in slots if s.start == start), None)
            if match is None:
                raise BookingError(SLOT_TAKEN)
            employee, helpers, turns = match.employee, match.helpers, match.turns
            if turns:
                # Each service as its own team member does it, and the price at this time.
                services = pricing.adjusted_turns(services, match.members(), start, tenant.zone)
                form = _turns_shape(start, services, turns)
            else:
                # This team member's length and price, and the price at this time (free_slots used the same length).
                services = pricing.adjusted(services, employee, start, tenant.zone)
                form = availability.shape(services)
            if form.busy > MAX_ONLINE_MINUTES:
                raise BookingError(LIMIT)
        busy = form.busy
        ends_at, blocked_until = start + timedelta(minutes=form.duration), start + timedelta(minutes=form.busy)
        promo = find_promo(tenant, promo_code, day)
        voucher = find_voucher(tenant, voucher_code, day, lock=True)
        try:
            package_pass = packages.find(tenant, package_code, day, lock=True)
        except LookupError:
            raise BookingError(BAD_PACKAGE) from None
        package_amount = Decimal("0")
        if package_pass is not None:
            covered = [s for s in services if package_pass.package.covers(s, s.option)][: package_pass.remaining]
            if not covered:
                raise BookingError(BAD_PACKAGE)  # the package is for another service
            package_amount = sum((s.price for s in covered), Decimal("0"))
        trusted = by_staff or verified
        if customer is None:
            customer = find_customer(tenant, details, trusted=trusted, now=now)
        elif verified and details is not None:
            _update_customer(customer, details.name, details.phone, details.marketing_ok, now)
        if not by_staff:
            _check_limits(tenant, customer, verified, client, client_wide, busy, now)

        total = sum((s.price for s in services), Decimal("0"))
        rest = total - package_amount
        discount = promo.discount(rest) if promo else Decimal("0")
        # Points only for whoever proved the address is theirs: anyone can type an address.
        loyalty_amount = (
            loyalty.reward_for(customer, rest - discount) if use_points and verified and not by_staff else Decimal("0")
        )
        voucher_amount = min(voucher.balance, rest - discount - loyalty_amount) if voucher else Decimal("0")
        confirmed = by_staff or verified
        due = rest - discount - loyalty_amount - voucher_amount
        online = (not by_staff) and needs_online_payment(tenant, services) and due > 0
        # The card step works like a payment step, except that nothing is charged.
        card = (not by_staff) and not online and needs_card_guarantee(tenant) and due > 0
        online = online or card

        booking = Booking.objects.create(
            tenant=tenant, customer=customer, employee=employee, split=bool(turns), starts_at=start, ends_at=ends_at,
            blocked_until=blocked_until, prep_minutes=form.prep, standby=[list(w) for w in form.standby], note=note, total=total, discount=discount,
            voucher_amount=voucher_amount, package_amount=package_amount, loyalty_amount=loyalty_amount, promo=promo,
            source=Booking.Source.STAFF if by_staff else Booking.Source.ONLINE,
            status=Booking.Status.CONFIRMED if confirmed and not online else Booking.Status.PENDING,
            confirmed_at=now if confirmed and not online else None,
            hold_until=None if confirmed and not online else now + timedelta(minutes=tenant.hold_minutes),
            payment=Booking.Payment.OPEN if online else Booking.Payment.AT_SALON,
            card_guarantee=card,
            contact_name=(details.name if details else "") or customer.name,
            contact_phone=(details.phone if details else "") or (customer.phone if customer.verified_at else ""),
            wants_news=bool(details and details.marketing_ok),
            email_verified_at=now if trusted else None,
            client="" if by_staff else client[:32],
            client_wide="" if by_staff else client_wide[:32],
        )
        turn_of = {i: turn for turn in turns for i in turn.indices}
        BookingItem.objects.bulk_create(
            BookingItem(
                booking=booking, service=s, option=s.option, name=s.name, duration_minutes=s.duration_minutes,
                price=s.price, price_is_from=s.price_is_from, position=i,
                **({"employee": turn_of[i].employee, "busy_from": turn_of[i].busy_from,
                    "blocked_until": turn_of[i].blocked_until} if turns else {}),
            )
            for i, s in enumerate(services)
        )
        if helpers:
            booking.helpers.set(helpers)
        if voucher_amount:
            voucher.balance -= voucher_amount
            voucher.save(update_fields=["balance"])
            VoucherUse.objects.create(voucher=voucher, booking=booking, amount=voucher_amount)
        if loyalty_amount:
            loyalty.spend(customer, booking)
        if package_pass is not None:
            items = list(booking.items.select_related("service", "option"))
            packages.use(package_pass, booking, items)

    if booking.status == Booking.Status.CONFIRMED:
        messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=by_staff)
        if not by_staff:
            messages.to_salon(booking, messages.SALON_BOOKED)
    elif not confirmed:
        messages.to_customer(booking, messages.BOOKING_CONFIRM)
    return booking


def _minutes(bookings) -> int:
    return sum(int((end - start).total_seconds() // 60) for start, end in bookings.values_list("starts_at", "blocked_until"))


def _check_limits(tenant, customer, verified, client, client_wide, minutes, now) -> None:
    """Limits on online bookings, checked under the salon's lock."""
    live = Booking.objects.filter(status=Booking.Status.PENDING, hold_until__gt=now)
    own = live.filter(customer=customer)
    upcoming = Booking.objects.filter(
        Q(status=Booking.Status.CONFIRMED) | Q(status=Booking.Status.PENDING, hold_until__gt=now),
        tenant=tenant, source=Booking.Source.ONLINE, starts_at__gt=now,
    )
    own_upcoming = upcoming.filter(customer=customer)
    if verified:
        # Signed in: bookings someone else made with this address do not count against them.
        own = own.filter(email_verified_at__isnull=False)
        own_upcoming = own_upcoming.filter(email_verified_at__isnull=False)
    if own.count() >= MAX_OPEN_HOLDS:
        raise BookingError(TOO_MANY)
    if (
        own_upcoming.count() >= MAX_UPCOMING_PER_CUSTOMER
        or _minutes(own_upcoming) + minutes > MAX_UPCOMING_MINUTES_PER_CUSTOMER
    ):
        raise BookingError(LIMIT)
    for field, key, factor in (("client", client, 1), ("client_wide", client_wide, WIDE_NETWORK_FACTOR)):
        if not key:
            continue
        unfinished = Booking.objects.filter(
            tenant=tenant, created_at__gt=now - NETWORK_WINDOW, confirmed_at__isnull=True, cancelled_by_salon=False,
            **{field: key},
        )
        if (
            unfinished.filter(status=Booking.Status.PENDING, hold_until__gt=now).count() >= MAX_NETWORK_HOLDS * factor
            or unfinished.count() >= MAX_NETWORK_UNFINISHED * factor
        ):
            raise BookingError(TOO_MANY)
        if _minutes(upcoming.filter(**{field: key})) + minutes > MAX_UPCOMING_MINUTES_PER_NETWORK * factor:
            raise BookingError(LIMIT)


def _give_back(booking) -> None:
    """Give back what the booking took from gift vouchers and packages, and record that (uses are never deleted)."""
    from django.utils import translation
    from django.utils.translation import gettext

    with translation.override(booking.tenant.language):
        note = gettext("cancelled")
    packages.release(booking, note)
    if booking.package_amount:
        booking.package_amount = Decimal("0")
        booking.save(update_fields=["package_amount"])
    taken = {}
    for use in booking.voucher_uses.all():
        taken[use.voucher_id] = taken.get(use.voucher_id, Decimal("0")) + use.amount
    for voucher_id, amount in taken.items():
        if amount <= 0:
            continue
        voucher = Voucher.objects.select_for_update().get(pk=voucher_id)
        voucher.balance += amount
        voucher.save(update_fields=["balance"])
        VoucherUse.objects.create(voucher=voucher, booking=booking, amount=-amount, note=note)
    if booking.voucher_amount:
        booking.voucher_amount = Decimal("0")
        booking.save(update_fields=["voucher_amount"])
    loyalty.give_back(booking)


def set_visit_status(booking, status) -> bool:
    """The team marks a visit as having taken place or not; loyalty points follow. False when not possible."""
    visit_states = [Booking.Status.CONFIRMED, Booking.Status.COMPLETED, Booking.Status.NO_SHOW]
    if status not in (Booking.Status.COMPLETED, Booking.Status.NO_SHOW):
        return False
    changed = Booking.objects.filter(pk=booking.pk, status__in=visit_states).update(status=status)
    if changed:
        loyalty.settle(booking)
    return bool(changed)


def start_payment(booking, return_url: str, now=None) -> str:
    """Open an online checkout for what is still due; returns the provider's address.

    Only for a booking whose email address is proven, and only within
    PAY_WINDOW of that: each checkout keeps the time for CHECKOUT_HOLD, so the
    time can be held at most PAY_WINDOW + CHECKOUT_HOLD without paying.
    """
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if booking.status != Booking.Status.PENDING or booking.starts_at <= now:
            raise BookingError(NOT_ALLOWED)
        if booking.payment != Booking.Payment.OPEN or booking.email_verified_at is None:
            raise BookingError(NOT_ALLOWED)
        if now >= booking.email_verified_at + PAY_WINDOW:
            failed = PAY_EXPIRED
        elif booking.hold_until is None or booking.hold_until <= now:
            failed = _hold_problem(booking, now)
        else:
            failed = None
        if failed:
            _cancel(booking, now, by_salon=False)
        else:
            # Keep the time while the customer is at the checkout.
            booking.hold_until = now + CHECKOUT_HOLD
            booking.save(update_fields=["hold_until"])
            if booking.card_guarantee:
                guarantee = CardGuarantee.objects.create(tenant=booking.tenant, booking=booking)
            else:
                payment = Payment.objects.create(
                    tenant=booking.tenant, booking=booking, amount=booking.amount_due, currency=booking.tenant.currency
                )
    if failed:
        raise BookingError(failed)
    if booking.card_guarantee:
        return get_payments().start_card_setup(guarantee, return_url)
    return get_payments().start(payment, return_url)


def may_pay_online(booking, now=None) -> bool:
    """A confirmed booking to be paid at the salon may be paid online beforehand, if the salon offers it."""
    now = now or timezone.now()
    return (
        booking.tenant.offer_online_payment and get_payments().online
        and booking.status == Booking.Status.CONFIRMED and booking.payment == Booking.Payment.AT_SALON
        and booking.starts_at > now and booking.amount_due > 0
    )


def start_advance_payment(booking, return_url: str, now=None) -> str:
    """Open a checkout for a confirmed booking the customer chose to pay online. The time is already theirs."""
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if not may_pay_online(booking, now):
            raise BookingError(NOT_ALLOWED)
        payment = Payment.objects.create(
            tenant=booking.tenant, booking=booking, amount=booking.amount_due, currency=booking.tenant.currency
        )
    return get_payments().start(payment, return_url)


def confirm_booking(booking, now=None, news: bool = False) -> str:
    """The customer proved their email address. Returns confirmed / pay / expired / already / cancelled.

    ``news``: they ticked "news by email" on the confirmation page themselves.
    """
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
        if booking.email_verified_at is not None and booking.payment == Booking.Payment.OPEN:
            # Proven before: only the payment is missing. Opening the link again never
            # renews the hold (start_payment decides whether paying is still possible).
            return "pay"
        if booking.hold_until is None or booking.hold_until <= now:
            # The hold ran out; take the time if it is still free (and the promo code still valid).
            if _hold_problem(booking, now):
                _cancel(booking, now, by_salon=False)
                return "expired"
            booking.hold_until = now + timedelta(minutes=booking.tenant.hold_minutes)
        if booking.email_verified_at is None:
            _email_proven(booking, now, news=news and booking.wants_news)
        booking.save(update_fields=["hold_until", "email_verified_at"])
        if booking.payment == Booking.Payment.OPEN:
            return "pay"
        _mark_confirmed(booking, now)
    messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=True)
    messages.to_salon(booking, messages.SALON_BOOKED)
    return "confirmed"


def confirm_by_salon(booking, now=None) -> None:
    """The team confirms a booking that is waiting (for example after a call)."""
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if booking.status != Booking.Status.PENDING:
            raise BookingError(NOT_ALLOWED)
        problem = _hold_problem(booking, now)
        if problem:
            raise BookingError(problem)
        _mark_confirmed(booking, now)


def _mark_confirmed(booking, now) -> None:
    booking.status = Booking.Status.CONFIRMED
    booking.confirmed_at = now
    booking.hold_until = None
    booking.save(update_fields=["status", "confirmed_at", "hold_until"])


def payment_received(payment, amount_minor=None, currency=None, now=None) -> bool:
    """Called for a genuine provider callback. Returns True when something changed."""
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(payment.tenant)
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
        package_pass = payment.package_pass
        refund_needed = False
        confirmed = False
        voucher_activated = False
        package_activated = False
        if booking is not None:
            booking.refresh_from_db()
            paid_before = booking.payment == Booking.Payment.PAID
            booking.payment = Booking.Payment.PAID
            booking.save(update_fields=["payment"])
            if booking.status == Booking.Status.PENDING:
                if booking.starts_at <= now or _hold_problem(booking, now):
                    # Paid too late: the time is gone. The salon refunds (it is told below).
                    _cancel(booking, now, by_salon=False)
                    refund_needed = True
                else:
                    _mark_confirmed(booking, now)
                    confirmed = True
            elif booking.status != Booking.Status.CONFIRMED or paid_before:
                # An old checkout was finished after the booking had ended or the visit was over
                # (and paid at the salon), or it was paid twice.
                refund_needed = True
        if voucher is not None:
            voucher_activated = vouchers.activate(voucher, now, notify=False)
        if package_pass is not None:
            package_activated = packages.activate(package_pass, now, notify=False)
    # Emails only once the salon's lock is released.
    if voucher_activated:
        vouchers.send_code(voucher)
    if package_activated:
        packages.send_code(package_pass)
    if (voucher is not None and not voucher_activated) or (package_pass is not None and not package_activated):
        # Paid twice, or after the salon voided the order: the money must go back.
        messages.payment_to_refund(payment)
    if booking is not None and confirmed:
        messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=True)
        messages.to_salon(booking, messages.SALON_BOOKED)
    if booking is not None and refund_needed:
        if booking.status == Booking.Status.CANCELLED:
            messages.to_customer(booking, messages.BOOKING_CANCELLED, quiet=True)
        messages.to_salon(booking, messages.SALON_REFUND)
    return True


def card_saved(guarantee, setup_ref: str, now=None) -> bool:
    """The provider reports a saved card (a genuine callback). Confirms the booking if its time is still free."""
    now = now or timezone.now()
    confirmed = cancelled = False
    with transaction.atomic():
        _lock_tenant(guarantee.tenant)
        guarantee = CardGuarantee.objects.select_for_update().get(pk=guarantee.pk)
        if guarantee.status == CardGuarantee.Status.SAVED:
            return False
        guarantee.status, guarantee.setup_ref, guarantee.saved_at = CardGuarantee.Status.SAVED, setup_ref[:200], now
        guarantee.save(update_fields=["status", "setup_ref", "saved_at"])
        booking = Booking.objects.select_related("tenant", "customer", "employee").get(pk=guarantee.booking_id)
        if booking.status == Booking.Status.PENDING and booking.card_guarantee and booking.payment == Booking.Payment.OPEN:
            if booking.starts_at <= now or _hold_problem(booking, now):
                _cancel(booking, now, by_salon=False)  # too late: the time is gone; nothing was charged
                cancelled = True
            else:
                booking.payment = Booking.Payment.AT_SALON
                booking.save(update_fields=["payment"])
                _mark_confirmed(booking, now)
                confirmed = True
    if confirmed:
        messages.to_customer(booking, messages.BOOKING_CONFIRMED, quiet=True)
        messages.to_salon(booking, messages.SALON_BOOKED)
    if cancelled:
        messages.to_customer(booking, messages.BOOKING_CANCELLED, quiet=True)
    return True


def saved_card(booking) -> CardGuarantee | None:
    return booking.cards.filter(status=CardGuarantee.Status.SAVED).order_by("-saved_at").first()


def fee_for(booking) -> Decimal:
    """What the salon's terms allow it to charge for a missed appointment or a late cancellation (0: nothing)."""
    tenant = booking.tenant
    if booking.status == Booking.Status.NO_SHOW:
        percent = tenant.no_show_fee_percent
    elif (
        booking.status == Booking.Status.CANCELLED and not booking.cancelled_by_salon and booking.confirmed_at
        and booking.cancelled_at is not None and booking.cancelled_at >= booking.cancel_deadline
    ):
        percent = tenant.late_cancel_fee_percent
    else:
        return Decimal("0")
    return (booking.amount_due * percent / 100).quantize(Decimal("0.01"))


def charge_fee(booking, now=None) -> str:
    """Charge the fee for a missed appointment or a late cancellation to the saved card.

    Returns charged / declined / already / none. Never charges a booking twice.
    """
    now = now or timezone.now()
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking = Booking.objects.select_related("tenant", "customer").get(pk=booking.pk)
        fee = fee_for(booking)
        card = saved_card(booking)
        if fee <= 0 or card is None or not get_payments().card_setup:
            return "none"
        if booking.payments.filter(is_fee=True, status__in=[Payment.Status.OPEN, Payment.Status.PAID]).exists():
            return "already"
        payment = Payment.objects.create(
            tenant=booking.tenant, booking=booking, amount=fee, currency=booking.tenant.currency, is_fee=True,
        )
    try:
        charged = get_payments().charge_saved_card(payment, card)
    except PaymentProviderError:
        log.warning("Could not charge a fee for booking %s", booking.pk)
        charged = False
    payment.status = Payment.Status.PAID if charged else Payment.Status.FAILED
    payment.paid_at = now if charged else None
    payment.save(update_fields=["status", "paid_at"])
    if charged:
        messages.fee_to_customer(booking, payment)
    return "charged" if charged else "declined"


def _cancel(booking, now, by_salon: bool) -> None:
    booking.status = Booking.Status.CANCELLED
    booking.cancelled_at = now
    booking.cancelled_by_salon = by_salon
    booking.hold_until = None
    booking.save(update_fields=["status", "cancelled_at", "cancelled_by_salon", "hold_until"])
    _give_back(booking)


def _tell_waiting_list(tenant, start, now) -> None:
    """A time was given up: tell whoever waits for that day. Never makes the change itself fail."""
    try:
        waitlist.notify_day(tenant, timezone.localtime(start, tenant.zone).date(), now, limit=waitlist.INLINE_CHECKS)
    except Exception:  # noqa: BLE001 – the booking change is already saved
        log.exception("Could not check the waiting list of tenant %s", tenant.pk)


def cancel_booking(
    booking, *, by_salon: bool = False, now=None, notify: bool = True, asked_by_customer: bool = False,
) -> None:
    """Cancel a booking. ``by_salon``: the team does it, at any time; ``asked_by_customer``: the team
    does it because the customer asked (by phone, say), so it counts as the customer's cancellation."""
    now = now or timezone.now()
    asked_by_customer = asked_by_customer and by_salon
    with transaction.atomic():
        _lock_tenant(booking.tenant)
        booking.refresh_from_db()
        if booking.status == Booking.Status.CANCELLED:
            return
        if booking.status in (Booking.Status.COMPLETED, Booking.Status.NO_SHOW):
            raise BookingError(NOT_ALLOWED)  # history; and gift voucher value spent stays spent
        if not by_salon and not booking.customer_may_change(now):
            raise BookingError(TOO_LATE)
        was_pending = booking.status == Booking.Status.PENDING
        _cancel(booking, now, by_salon and not asked_by_customer)
    _tell_waiting_list(booking.tenant, booking.starts_at, now)
    if notify and not (was_pending and not by_salon):
        messages.to_customer(booking, messages.BOOKING_CANCELLED, quiet=True, sms=by_salon and not asked_by_customer)
    if not by_salon and not was_pending:
        messages.to_salon(booking, messages.SALON_CANCELLED)


def _vouchers_valid_on(booking, day) -> bool:
    """A gift voucher pays only for visits up to its last valid day, also when the visit is moved."""
    net = {}
    for use in booking.voucher_uses.select_related("voucher"):
        net.setdefault(use.voucher, Decimal("0"))
        net[use.voucher] += use.amount
    return all(day <= voucher.valid_until for voucher, amount in net.items() if amount > 0)


def _packages_valid_on(booking, day) -> bool:
    """A package pays only for visits up to its last valid day, also when the visit is moved."""
    sessions = {}
    for use in booking.package_uses.select_related("package_pass"):
        sessions[use.package_pass] = sessions.get(use.package_pass, 0) + use.sessions
    return all(day <= package_pass.valid_until for package_pass, count in sessions.items() if count > 0)


def reschedule_booking(booking, start, *, employee=None, by_salon: bool = False, now=None) -> None:
    """Move a booking to another time (and possibly another team member)."""
    now = now or timezone.now()
    tenant = booking.tenant
    with transaction.atomic():
        _lock_tenant(tenant)
        booking.refresh_from_db()
        if not by_salon and not booking.customer_may_change(now):
            raise BookingError(TOO_LATE)
        if not by_salon and booking.customer_moves >= Booking.MAX_CUSTOMER_MOVES:
            raise BookingError(TOO_OFTEN)
        if booking.status not in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
            raise BookingError(NOT_ALLOWED)
        items = list(booking.items.select_related("service"))
        services = availability.booked_choices(booking)
        if len(services) != len(items):
            raise BookingError(NOT_ALLOWED)  # a service was deleted since
        old_start = booking.starts_at
        form = availability.shape(services)  # the lengths as booked
        turns = ()
        if booking.split:
            # Team members take turns: the same ones, each for their services.
            members = [item.employee for item in items]
            if by_salon:
                turns = availability.turns_at(start, list(zip(members, services)))
                if availability.turns_conflict(tenant, turns, now, booking, services=services):
                    raise BookingError(SLOT_TAKEN)
            else:
                day = timezone.localtime(start, tenant.zone).date()
                slots = availability.free_slots(tenant, services, day, now=now, exclude_booking=booking, members=members)
                match = next((s for s in slots if s.start == start), None)
                if match is None:
                    raise BookingError(SLOT_TAKEN)
                turns = match.turns
            employee, helpers = turns[0].employee, tuple({t.employee.pk: t.employee for t in turns[1:]}.values())
            form = _turns_shape(start, services, turns)
        if by_salon and not turns:
            employee = employee or booking.employee
            if availability.conflicts(tenant, employee, start, form, now, booking, services=services):
                raise BookingError(SLOT_TAKEN)
            helpers = availability.helpers_for(tenant, services, start, form, employee, now, exclude_booking=booking)
            if helpers is None:
                raise BookingError(SLOT_TAKEN)
        elif not by_salon:
            day = timezone.localtime(start, tenant.zone).date()
            if not turns:
                slots = availability.free_slots(tenant, services, day, employee, now, exclude_booking=booking)
                match = next((s for s in slots if s.start == start), None)
                if match is None:
                    raise BookingError(SLOT_TAKEN)
                employee, helpers = match.employee, match.helpers
            if not _promo_still_valid(booking, now, start):
                raise BookingError(BAD_PROMO)
            if not _vouchers_valid_on(booking, day):
                raise BookingError(BAD_VOUCHER)
            if not _packages_valid_on(booking, day):
                raise BookingError(BAD_PACKAGE)
        booking.starts_at = start
        booking.ends_at = start + timedelta(minutes=form.duration)
        booking.blocked_until = start + timedelta(minutes=form.busy)
        booking.prep_minutes = form.prep
        booking.standby = [list(w) for w in form.standby]
        booking.employee = employee
        booking.reminder_sent_at = None
        if not by_salon:
            booking.customer_moves += 1
        booking.save(update_fields=[
            "starts_at", "ends_at", "blocked_until", "prep_minutes", "standby", "employee", "reminder_sent_at",
            "customer_moves",
        ])
        booking.helpers.set(helpers)
        for turn in turns:
            BookingItem.objects.filter(pk__in=[items[i].pk for i in turn.indices]).update(
                busy_from=turn.busy_from, blocked_until=turn.blocked_until,
            )
    _tell_waiting_list(tenant, old_start, now)
    if booking.status == Booking.Status.CONFIRMED:
        messages.to_customer(booking, messages.BOOKING_CHANGED, quiet=True, sms=by_salon)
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
            if messages.to_customer(booking, messages.BOOKING_REMINDER, quiet=True, sms=True):
                sent += 1
    return sent


def finish_past_bookings(now=None) -> int:
    """Mark confirmed bookings as visited a day after they ended, and ask for a review.

    The day in between is for the team to mark anyone who did not turn up, so
    a no-show is never asked for a review of a visit that did not happen.
    """
    now = now or timezone.now()
    done = Booking.objects.filter(status=Booking.Status.CONFIRMED, ends_at__lte=now - VISIT_GRACE)
    count = 0
    for booking in done.select_related("tenant", "customer", "employee"):
        claimed = Booking.objects.filter(pk=booking.pk, status=Booking.Status.CONFIRMED).update(
            status=Booking.Status.COMPLETED, review_requested_at=now if booking.tenant.ask_for_reviews else None
        )
        if claimed:
            count += 1
            loyalty.settle(booking)
            if booking.tenant.ask_for_reviews and booking.customer.email and booking.tenant.is_active:
                messages.to_customer(booking, messages.REVIEW_REQUEST, quiet=True)
    # Unconfirmed bookings are dropped once their time has passed or a day after the hold ran out;
    # this also gives back any gift voucher amount they reserved.
    stale = Booking.objects.filter(status=Booking.Status.PENDING).filter(
        Q(starts_at__lte=now) | Q(hold_until__lte=now - timedelta(days=1))
    )
    for booking in stale.select_related("tenant"):
        with transaction.atomic():
            _lock_tenant(booking.tenant)
            locked = Booking.objects.select_for_update().get(pk=booking.pk)
            if locked.status == Booking.Status.PENDING:
                _cancel(locked, now, by_salon=False)
    return count
