"""When can a set of services be booked? Pure reads; booking.py does the writing."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django.db.models import Prefetch
from django.utils import timezone

from salon import pricing
from salon.models import Absence, Booking, Closure, Employee, OpeningHours, Resource, Service, WorkingHours

Interval = tuple[datetime, datetime]


@dataclass(frozen=True)
class Slot:
    start: datetime
    employee: Employee


def bookable_services(tenant):
    return (
        Service.objects.filter(tenant=tenant, is_active=True, online_bookable=True)
        .select_related("category").prefetch_related("options")
    )


MAX_CHOICES = 6  # services in one booking (salon.booking.MAX_SERVICES)


def _number(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number < 2**62 else None


def choice_keys(values) -> list[tuple[int, int | None]]:
    """("12" or "12.34") → (service id, variant id or None); at most MAX_CHOICES, no repeats."""
    out = []
    for value in values:
        service, dot, option = str(value).partition(".")
        service_id = _number(service)
        option_id = _number(option) if dot else None
        if service_id is None or (dot and option_id is None):
            continue
        if (service_id, option_id) not in out:
            out.append((service_id, option_id))
    return out[:MAX_CHOICES]


def chosen(tenant, values) -> list:
    """The bookable services named by choice keys, each with its variant. A service that has variants needs one."""
    keys = choice_keys(values)
    found = {s.pk: s for s in bookable_services(tenant).filter(pk__in=[k[0] for k in keys])}
    result = []
    for service_id, option_id in keys:
        service = found.get(service_id)
        if service is None:
            continue
        options = {o.pk: o for o in service.options.all()}
        if option_id is None and not options:
            result.append(service)
        elif option_id in options:
            result.append(service.with_option(options[option_id]))
    return result


def needed_resources(services) -> list[Resource]:
    """The rooms and equipment a set of services needs, each once."""
    ids = {pk for s in services if s.pk for pk in s.resources.values_list("pk", flat=True)}
    return list(Resource.objects.filter(pk__in=ids))


def resource_bookings(resources, start: datetime, end: datetime, now=None, exclude_booking=None) -> dict[int, list[Interval]]:
    """For each resource: the times other bookings use it between start and end.

    A booking uses the rooms and equipment of its services for its whole time.
    """
    busy = {}
    for resource in resources:
        qs = Booking.objects.filter(
            Booking.blocking(now), items__service__resources=resource, starts_at__lt=end, blocked_until__gt=start,
        ).distinct()
        if exclude_booking is not None:
            qs = qs.exclude(pk=exclude_booking.pk)
        busy[resource.pk] = list(qs.values_list("starts_at", "blocked_until"))
    return busy


def resources_free(resources, busy: dict[int, list[Interval]], start: datetime, end: datetime) -> bool:
    return all(
        sum(1 for b_start, b_end in busy.get(r.pk, []) if b_start < end and b_end > start) < r.capacity
        for r in resources
    )


def total_minutes(services) -> tuple[int, int]:
    """(minutes the customer is there, minutes the team member is busy)."""
    duration = sum(s.duration_minutes for s in services)
    return duration, duration + sum(s.buffer_minutes for s in services)


def candidates(tenant, services, online=True):
    """Active team members who offer every one of the services."""
    qs = Employee.objects.filter(tenant=tenant, is_active=True)
    if online:
        qs = qs.filter(bookable_online=True)
    for service in services:
        qs = qs.filter(services=service)
    return qs.distinct().prefetch_related(
        Prefetch("working_hours", queryset=WorkingHours.objects.order_by("weekday", "start"))
    )


def _at(day: date, t: time, zone) -> datetime:
    return datetime.combine(day, t, tzinfo=zone)


def _subtract(windows: list[Interval], busy: list[Interval]) -> list[Interval]:
    for b_start, b_end in busy:
        result = []
        for w_start, w_end in windows:
            if b_end <= w_start or b_start >= w_end:
                result.append((w_start, w_end))
                continue
            if b_start > w_start:
                result.append((w_start, b_start))
            if b_end < w_end:
                result.append((b_end, w_end))
        windows = result
    return windows


def _intersect(a: list[Interval], b: list[Interval]) -> list[Interval]:
    out = []
    for a_start, a_end in a:
        for b_start, b_end in b:
            start, end = max(a_start, b_start), min(a_end, b_end)
            if start < end:
                out.append((start, end))
    return sorted(out)


def is_closed(tenant, day: date) -> Closure | None:
    return Closure.objects.filter(tenant=tenant, start_date__lte=day, end_date__gte=day).first()


def opening_windows(tenant, day: date) -> list[Interval]:
    if is_closed(tenant, day):
        return []
    zone = tenant.zone
    return [
        (_at(day, h.opens, zone), _at(day, h.closes, zone))
        for h in OpeningHours.objects.filter(tenant=tenant, weekday=day.weekday())
    ]


def employee_windows(tenant, employee, day: date, opening=None, now=None, exclude_booking=None) -> list[Interval]:
    """Times on this day when the team member is at work and not yet booked."""
    opening = opening_windows(tenant, day) if opening is None else opening
    if not opening:
        return []
    zone = tenant.zone
    hours = [h for h in employee.working_hours.all() if h.weekday == day.weekday()]
    has_own_hours = bool(employee.working_hours.all())
    if has_own_hours:
        windows = _intersect(opening, [(_at(day, h.start, zone), _at(day, h.end, zone)) for h in hours])
    else:
        windows = list(opening)
    if not windows:
        return []
    day_start, day_end = windows[0][0], windows[-1][1]
    absences = Absence.objects.filter(employee=employee, starts_at__lt=day_end, ends_at__gt=day_start)
    bookings = Booking.objects.filter(
        Booking.blocking(now), employee=employee, starts_at__lt=day_end, blocked_until__gt=day_start
    )
    if exclude_booking is not None:
        bookings = bookings.exclude(pk=exclude_booking.pk)
    busy = [(a.starts_at, a.ends_at) for a in absences] + [(b.starts_at, b.blocked_until) for b in bookings]
    return _subtract(windows, sorted(busy))


def bookable_range(tenant, now=None) -> tuple[datetime, date]:
    """Earliest start allowed and the last day that may be booked."""
    now = now or timezone.now()
    earliest = now + timedelta(minutes=tenant.min_notice_minutes)
    last_day = timezone.localtime(now, tenant.zone).date() + timedelta(days=tenant.max_advance_days)
    return earliest, last_day


def free_slots(tenant, services, day: date, employee=None, now=None, exclude_booking=None, online=True) -> list[Slot]:
    """Start times on one day, each with the team member who would do it."""
    services = list(services)
    if not services:
        return []
    now = now or timezone.now()
    earliest, last_day = bookable_range(tenant, now)
    if day > last_day or day < timezone.localtime(now, tenant.zone).date():
        return []
    if online and not all(s.offered_on(day) for s in services):
        return []  # a service is bookable online only on some weekdays
    step = timedelta(minutes=tenant.slot_minutes)
    team = candidates(tenant, services, online=online)
    if employee is not None:
        team = team.filter(pk=employee.pk)
    opening = opening_windows(tenant, day)
    if not opening:
        return []
    team = list(team)
    settings = pricing.member_settings(services, team)
    resources = needed_resources(services)
    busy = resource_bookings(resources, opening[0][0], opening[-1][1], now, exclude_booking) if resources else {}
    found: dict[datetime, Employee] = {}
    for member in team:
        # Each team member's own length for these services (salon.pricing).
        _duration, busy_minutes = total_minutes(pricing.for_member(services, member, settings[member.pk]))
        length = timedelta(minutes=busy_minutes)
        for w_start, w_end in employee_windows(tenant, member, day, opening, now, exclude_booking):
            # Align to the salon's time grid, counted from midnight.
            midnight = _at(day, time(0, 0), tenant.zone)
            offset = (w_start - midnight) % step
            start = (w_start if not offset else w_start + (step - offset)).astimezone(tenant.zone)
            while start + length <= w_end:
                if start >= earliest and start not in found and resources_free(resources, busy, start, start + length):
                    found[start] = member
                start += step
    return [Slot(start, found[start]) for start in sorted(found)]


def days_with_slots(tenant, services, start_day: date, days: int, employee=None, now=None) -> list[tuple[date, int]]:
    """For a stretch of days: (day, number of free start times)."""
    return [
        (day, len(free_slots(tenant, services, day, employee, now)))
        for day in (start_day + timedelta(days=i) for i in range(days))
    ]


def fits(tenant, services, start: datetime, employee, now=None, exclude_booking=None, online=True) -> bool:
    """True when this exact start is free for this team member."""
    day = timezone.localtime(start, tenant.zone).date()
    return any(
        slot.start == start and slot.employee.pk == employee.pk
        for slot in free_slots(tenant, services, day, employee, now, exclude_booking, online)
    )


def conflicts(employee, start: datetime, blocked_until: datetime, now=None, exclude_booking=None, services=()) -> bool:
    """Would this time overlap another booking or an absence of the team member, or a room or
    piece of equipment the services need that is in use?"""
    qs = Booking.objects.filter(
        Booking.blocking(now), employee=employee, starts_at__lt=blocked_until, blocked_until__gt=start
    )
    if exclude_booking is not None:
        qs = qs.exclude(pk=exclude_booking.pk)
    absent = Absence.objects.filter(employee=employee, starts_at__lt=blocked_until, ends_at__gt=start)
    if qs.exists() or absent.exists():
        return True
    resources = needed_resources(services)
    busy = resource_bookings(resources, start, blocked_until, now, exclude_booking)
    return not resources_free(resources, busy, start, blocked_until)


def booked_choices(booking) -> list:
    """The services of a booking as they were booked (variant, length), for finding another time."""
    choices = []
    for item in booking.items.select_related("service", "option"):
        if item.service is None:
            continue
        choice = item.service.with_option(item.option)
        choice.duration_minutes = item.duration_minutes
        choice.as_booked = True
        choices.append(choice)
    return choices
