"""What a service costs and how long it takes with a given team member at a given time.

* A team member may take a different time or price for a service (MemberService).
* A service may cost more or less at certain times (PriceRule), counted from the
  start of the booking.

Both give adjusted copies of the chosen services; the services themselves never change.
"""
import copy
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from salon.models import MemberService, PriceRule


def member_settings(services, members) -> dict[int, dict]:
    """{team member id: {(service id, variant id or None): setting}} for these services, in one query."""
    services = [s for s in services if s.pk]
    found: dict[int, dict] = {m.pk: {} for m in members}
    if not services or not found:
        return found
    rows = MemberService.objects.filter(employee_id__in=list(found), service_id__in=[s.pk for s in services])
    for row in rows:
        found[row.employee_id][(row.service_id, row.option_id)] = row
    return found


def for_member(services, member, settings=None) -> list:
    """The services as this team member does them (length and price). Booked services keep their length."""
    if member is None:
        return list(services)
    if settings is None:
        settings = member_settings(services, [member]).get(member.pk, {})
    result = []
    for service in services:
        option_id = service.option.pk if service.option is not None else None
        row = settings.get((service.pk, option_id)) or settings.get((service.pk, None))
        if row is None or service.as_booked:
            result.append(service)
            continue
        choice = copy.copy(service)
        choice.adjusted = True
        if row.duration_minutes:
            choice.duration_minutes = row.duration_minutes
        if row.price is not None and service.bundle_option is None:  # a bundle keeps its own price
            choice.price = row.price
            choice.price_is_from = False
        result.append(choice)
    return result


def _round(amount: Decimal) -> Decimal:
    """To five centimes, as prices are paid in Switzerland."""
    return (amount * 20).quantize(Decimal("1"), rounding=ROUND_HALF_UP) / 20


def at_time(services, start, zone) -> list:
    """The services' prices for a booking starting at ``start`` (the first matching rule of each service)."""
    services = list(services)
    ids = [s.pk for s in services if s.pk]
    if not ids:
        return services
    local = timezone.localtime(start, zone)
    rules: dict[int, list[PriceRule]] = {}
    for rule in PriceRule.objects.filter(service_id__in=ids):
        rules.setdefault(rule.service_id, []).append(rule)
    result = []
    for service in services:
        rule = next((r for r in rules.get(service.pk, []) if r.applies(local.weekday(), local.time())), None)
        if rule is None or service.as_booked or service.bundle_option is not None:
            result.append(service)
            continue
        choice = copy.copy(service)
        choice.adjusted = True
        choice.price = max(_round(service.price * (100 + rule.percent) / 100), Decimal("0"))
        result.append(choice)
    return result


def shares(amount: Decimal, weights) -> list[Decimal]:
    """``amount`` shared out by ``weights`` (equally if they are all 0), in five centimes; the shares add up to it."""
    weights = [max(Decimal(w), Decimal("0")) for w in weights]
    if not any(weights):
        weights = [Decimal("1")] * len(weights)
    whole, running, done, out = sum(weights), Decimal("0"), Decimal("0"), []
    for i, weight in enumerate(weights):
        running += weight
        upto = amount if i == len(weights) - 1 else min(_round(amount * running / whole), amount)
        out.append(upto - done)
        done = upto
    return out


def adjusted(services, member, start, zone) -> list:
    """The services as booked with this team member at this time."""
    return at_time(for_member(services, member), start, zone)


def adjusted_turns(services, members, start, zone) -> list:
    """The services as booked when team members take turns: each as its own team member does it."""
    return [at_time(for_member([service], member), start, zone)[0] for service, member in zip(services, members)]


def total(services) -> Decimal:
    return sum((s.price for s in services), Decimal("0"))
