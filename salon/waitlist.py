"""The waiting list: people who would like a time on a fully booked day are told when one frees up."""
from datetime import timedelta

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from salon import availability, messages
from salon.models import WaitlistEntry
from signups import ratelimit

MAX_PER_ADDRESS = 5  # days waited for at once, per email address and salon
MAX_PER_NETWORK = 10  # attempts to join per network and salon in a day
INLINE_CHECKS = 10  # combinations checked while a customer waits (the jobs check the rest)


class WaitlistError(Exception):
    """The entry cannot be added (day not bookable, or too many entries)."""


def can_wait_for(tenant, day, now=None) -> bool:
    """Only days the salon is open and that may be booked online."""
    now = now or timezone.now()
    today = timezone.localtime(now, tenant.zone).date()
    _earliest, last_day = availability.bookable_range(tenant, now)
    return (
        tenant.booking_enabled and tenant.waitlist_enabled and today <= day <= last_day
        and bool(availability.opening_windows(tenant, day))
    )


def fits_the_day(tenant, services, day) -> bool:
    """The services fit into one opening window of the day at all (otherwise no time can ever free up)."""
    if not all(s.offered_on(day) for s in services):
        return False
    form = availability.shape(services)
    if len(availability.candidates(tenant, services)) < form.workers:
        return False  # not enough team members for a service that needs several
    needed = (form.prep + form.busy) * 60
    return any((end - start).total_seconds() >= needed for start, end in availability.opening_windows(tenant, day))


def join(tenant, services, day, *, employee=None, name: str, email: str, phone: str = "", client: str = "", now=None):
    """Add someone to the waiting list and ask them to confirm their address. Returns the entry.

    Every attempt from a network counts, whether or not the address is on the list
    already, and every refusal looks the same to the caller: nothing here tells
    anyone whether an address waits for something.
    """
    now = now or timezone.now()
    email = email.strip().lower()
    if not services or not can_wait_for(tenant, day, now) or not fits_the_day(tenant, services, day):
        raise WaitlistError("day")
    if client and not ratelimit.allow_key(f"waitlist-net:{tenant.pk}:{client}", limit=MAX_PER_NETWORK, window=86400):
        raise WaitlistError("network")
    keys = ",".join(s.choice_key for s in services)
    today = timezone.localtime(now, tenant.zone).date()
    with transaction.atomic():
        waiting = WaitlistEntry.objects.select_for_update().filter(tenant=tenant, day__gte=today)
        mailbox = ratelimit.mailbox(email)
        same_address = [e for e in waiting if ratelimit.mailbox(e.email) == mailbox]
        entry = next(
            (e for e in same_address if e.day == day and e.services == keys and e.employee_id == (employee.pk if employee else None)),
            None,
        )
        if entry is None:
            if len(same_address) >= MAX_PER_ADDRESS:
                raise WaitlistError("address")
            entry = WaitlistEntry.objects.create(
                tenant=tenant, name=name, email=email, phone=phone, day=day, services=keys,
                service_names=", ".join(s.name for s in services)[:600], employee=employee, client=client[:32],
            )
    # The email goes out once the database is free again.
    if entry.confirmed_at is None:
        _ask_to_confirm(entry)
    return entry


def entry_url(entry) -> str:
    return entry.tenant.absolute(reverse("salon:waitlist_entry", args=[entry.token]))


def _ask_to_confirm(entry) -> None:
    messages.send(messages.Recipient(entry.email), messages.WAITLIST_CONFIRM, entry.tenant, entry=entry, url=entry_url(entry))


def confirm(entry, now=None) -> None:
    """The address is confirmed: from now on the entry is told about free times."""
    now = now or timezone.now()
    if entry.confirmed_at is None:
        entry.confirmed_at = now
        entry.save(update_fields=["confirmed_at"])
        if _has_time(entry.tenant, entry, entry.day, now):
            _tell(entry, now)


def _book_url(entry) -> str:
    return entry.tenant.absolute(reverse("salon:book")) + "?" + entry.book_query


def _tell(entry, now) -> bool:
    # Mark first, so that two runs never send the same news twice.
    if not WaitlistEntry.objects.filter(pk=entry.pk, notified_at__isnull=True).update(notified_at=now):
        return False
    messages.send(
        messages.Recipient(entry.email), messages.WAITLIST_FREE, entry.tenant, quiet=True, entry=entry,
        book_url=_book_url(entry), url=entry_url(entry),
    )
    return True


def notify_day(tenant, day, now=None, limit: int | None = None) -> int:
    """Tell everyone waiting for this day whose services now fit somewhere. Each entry is told once.

    ``limit``: at most this many combinations of services and team member are
    checked (oldest entries first); the regular jobs check every entry.
    """
    now = now or timezone.now()
    told = 0
    free = {}  # (services, team member) -> whether a time is free
    entries = WaitlistEntry.objects.filter(
        tenant=tenant, day=day, confirmed_at__isnull=False, notified_at__isnull=True,
    ).order_by("created_at")
    for entry in entries:
        key = (entry.services, entry.employee_id)
        if key not in free:
            if limit is not None and len(free) >= limit:
                break
            free[key] = _has_time(tenant, entry, day, now)
        if free[key] and _tell(entry, now):
            told += 1
    return told


def _has_time(tenant, entry, day, now) -> bool:
    keys = entry.services.split(",")
    services = availability.chosen(tenant, keys)
    if not services or len(services) != len(keys):
        return False  # a service is no longer offered online
    employee = None
    if entry.employee_id is not None:
        employee = next((m for m in availability.candidates(tenant, services) if m.pk == entry.employee_id), None)
        if employee is None:
            return False  # no longer works here, or no longer offers these services online
    return bool(availability.free_slots(tenant, services, day, employee, now))


def notify_all(now=None) -> int:
    """For the jobs: check every day someone is waiting for."""
    now = now or timezone.now()
    told = 0
    pairs = (
        WaitlistEntry.objects.filter(confirmed_at__isnull=False, notified_at__isnull=True, day__gte=now.date() - timedelta(days=1))
        .values_list("tenant", "day").distinct()
    )
    from tenants.models import Tenant

    tenants = {t.pk: t for t in Tenant.objects.filter(pk__in={p[0] for p in pairs})}
    for tenant_id, day in pairs:
        tenant = tenants.get(tenant_id)
        if tenant is not None and tenant.is_active and day >= timezone.localtime(now, tenant.zone).date():
            told += notify_day(tenant, day, now)
    return told


def forget_past(now=None) -> int:
    """Delete entries for days that are over."""
    now = now or timezone.now()
    deleted, _ = WaitlistEntry.objects.filter(day__lt=now.date() - timedelta(days=1)).delete()
    return deleted
