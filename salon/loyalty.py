"""Loyalty points: earned with visits, used for money off online or at the counter.

Every change is a new LoyaltyEntry; the balance is their sum. Changes for one
customer happen with the customer's row locked, so two at once never spend the
same points twice.
"""
from decimal import ROUND_DOWN, Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import translation
from django.utils.translation import gettext

from salon.models import Booking, Customer, LoyaltyEntry

Kind = LoyaltyEntry.Kind


def balance(customer) -> int:
    if customer is None or customer.pk is None:
        return 0
    return LoyaltyEntry.objects.filter(customer=customer).aggregate(total=Sum("points"))["total"] or 0


def can_redeem(customer) -> bool:
    """The customer has enough points for a reward."""
    tenant = customer.tenant
    return tenant.loyalty_enabled and balance(customer) >= tenant.loyalty_reward_points


def points_for(booking) -> int:
    """Points for a visit: for what was paid for it, not for what packages, promo codes or points covered."""
    tenant = booking.tenant
    spent = booking.total - booking.package_amount - booking.discount - booking.loyalty_amount
    if spent <= 0:
        return 0
    return int((spent * tenant.loyalty_points_per_chf).to_integral_value(rounding=ROUND_DOWN))


def _note(booking) -> str:
    with translation.override(booking.tenant.language):
        return f"{booking.starts_at:%d.%m.%Y} · {booking.service_names()}"[:200]


def _lock(customer):
    return Customer.objects.select_for_update().get(pk=customer.pk)


def settle(booking) -> int:
    """Make the points earned with a booking match its state: a visit earns, anything else earns nothing.

    Safe to call any number of times. Returns the change in points.
    """
    tenant = booking.tenant
    if not tenant.loyalty_enabled or booking.customer_id is None:
        return 0
    with transaction.atomic():
        _lock(booking.customer)
        booking = Booking.objects.select_related("tenant").get(pk=booking.pk)
        target = points_for(booking) if booking.status == Booking.Status.COMPLETED else 0
        earned = LoyaltyEntry.objects.filter(
            booking=booking, kind__in=[Kind.EARNED, Kind.TAKEN_BACK]
        ).aggregate(total=Sum("points"))["total"] or 0
        change = target - earned
        if change:
            LoyaltyEntry.objects.create(
                tenant=tenant, customer_id=booking.customer_id, booking=booking, points=change,
                kind=Kind.EARNED if change > 0 else Kind.TAKEN_BACK, note=_note(booking),
            )
    return change


def reward_for(customer, rest: Decimal) -> Decimal:
    """Money off a booking being made, if the customer has enough points. Locks the customer; call inside a transaction."""
    tenant = customer.tenant
    if not tenant.loyalty_enabled or rest <= 0:
        return Decimal("0")
    _lock(customer)
    if balance(customer) < tenant.loyalty_reward_points:
        return Decimal("0")
    return min(tenant.loyalty_reward_amount, rest)


def spend(customer, booking) -> None:
    """Take the points for the reward ``reward_for`` gave, in the same transaction."""
    LoyaltyEntry.objects.create(
        tenant=booking.tenant, customer=customer, booking=booking, points=-booking.tenant.loyalty_reward_points,
        kind=Kind.REDEEMED, note=_note(booking),
    )


def redeem_at_counter(customer, note: str = "") -> bool:
    """The team gives the reward at the counter. False when there are not enough points."""
    tenant = customer.tenant
    with transaction.atomic():
        _lock(customer)
        if not tenant.loyalty_enabled or balance(customer) < tenant.loyalty_reward_points:
            return False
        with translation.override(tenant.language):
            note = note or gettext("at the salon")
        LoyaltyEntry.objects.create(
            tenant=tenant, customer=customer, points=-tenant.loyalty_reward_points, kind=Kind.REDEEMED, note=note[:200],
        )
    return True


def adjust(customer, points: int, note: str) -> None:
    """A correction by the team (never takes the balance below zero)."""
    with transaction.atomic():
        _lock(customer)
        points = max(points, -balance(customer))
        if points:
            LoyaltyEntry.objects.create(
                tenant=customer.tenant, customer=customer, points=points, kind=Kind.ADJUSTED, note=note[:200],
            )


def give_back(booking) -> None:
    """A cancelled booking: the points used for it come back (once)."""
    with transaction.atomic():
        used = LoyaltyEntry.objects.filter(
            booking=booking, kind__in=[Kind.REDEEMED, Kind.RETURNED]
        ).aggregate(total=Sum("points"))["total"] or 0
        if used < 0:
            _lock(booking.customer)
            with translation.override(booking.tenant.language):
                note = gettext("cancelled")
            LoyaltyEntry.objects.create(
                tenant=booking.tenant, customer_id=booking.customer_id, booking=booking, points=-used,
                kind=Kind.RETURNED, note=note,
            )
        if booking.loyalty_amount:
            booking.loyalty_amount = Decimal("0")
            booking.save(update_fields=["loyalty_amount"])
