"""When can a set of services be booked? Pure reads; booking.py does the writing."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django.db.models import Prefetch, Q
from django.utils import timezone

from salon import pricing
from salon.models import (
    Absence, Booking, BookingItem, Bundle, BundleOption, Closure, Employee, OpeningHours, Resource, Service, WorkingHours,
)

Interval = tuple[datetime, datetime]


@dataclass(frozen=True)
class Turn:
    """One team member's turn when team members take turns, one service after the other."""

    employee: Employee
    indices: tuple  # which of the chosen services (positions)
    busy_from: datetime  # from the preparation
    blocked_until: datetime  # to the clean-up


@dataclass(frozen=True)
class Slot:
    start: datetime
    employee: Employee
    #: Further team members the services need at the same time; or, when they take turns, the others.
    helpers: tuple = ()
    #: When team members take turns: each one's turn (Turn), in order. Empty when one does it all.
    turns: tuple = ()

    def members(self) -> list:
        """The team member for each chosen service."""
        found = {}
        for turn in self.turns:
            found.update({i: turn.employee for i in turn.indices})
        return [found[i] for i in sorted(found)]


@dataclass(frozen=True)
class Shape:
    """How a booking takes its team members, in minutes from the customer's start."""

    duration: int  # the customer is there
    busy: int  # until the clean-up is done
    prep: int = 0  # preparation before the start
    standby: tuple = ()  # ((from, to), ...): free within the services
    workers: int = 1  # team members needed at once

    def parts(self, start: datetime, standby_free: bool) -> list[Interval]:
        """The times the team members are taken; standby times are left out if the salon books others then."""
        parts = [(start - timedelta(minutes=self.prep), start + timedelta(minutes=self.busy))]
        if standby_free and self.standby:
            parts = _subtract(parts, [(start + timedelta(minutes=a), start + timedelta(minutes=b)) for a, b in self.standby])
        return parts


def shape(services) -> Shape:
    """The shape of a booking of these services, one after the other; clean-up comes at the end."""
    offset, standby = 0, []
    for service in services:
        minutes = service.standby_minutes or 0
        if minutes:
            begin = offset + min(service.standby_after_minutes, service.duration_minutes)
            end = min(begin + minutes, offset + service.duration_minutes)
            if begin < end:
                standby.append((begin, end))
        offset += service.duration_minutes
    duration, busy = total_minutes(services)
    return Shape(
        duration=duration, busy=busy, prep=sum(s.preparation_minutes for s in services), standby=tuple(standby),
        workers=max((s.workers_needed for s in services), default=1),
    )


def booking_shape(booking) -> Shape:
    """The shape of an existing booking, as it was booked."""
    minutes = lambda moment: int((moment - booking.starts_at).total_seconds() // 60)  # noqa: E731
    return Shape(
        duration=minutes(booking.ends_at), busy=minutes(booking.blocked_until), prep=booking.prep_minutes,
        standby=tuple(tuple(w) for w in booking.standby or ()), workers=1 + booking.helpers.count(),
    )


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


def choice_keys(values) -> list[tuple]:
    """("12", "12.34" or "b5") → (service id, variant id or None) or ("b", bundle option id).

    At most MAX_CHOICES, no repeats.
    """
    out = []
    for value in values:
        value = str(value)
        if value[:1] == "b":
            option_id = _number(value[1:])
            key = ("b", option_id) if option_id is not None else None
        else:
            service, dot, option = value.partition(".")
            service_id = _number(service)
            option_id = _number(option) if dot else None
            key = None if service_id is None or (dot and option_id is None) else (service_id, option_id)
        if key is not None and key not in out:
            out.append(key)
    return out[:MAX_CHOICES]


def keys_of(services) -> list[str]:
    """The choice keys of chosen services, each once (the services of a bundle share one)."""
    return list(dict.fromkeys(s.choice_key for s in services))


def bundle_options(tenant):
    return (
        BundleOption.objects.filter(bundle__tenant=tenant, bundle__is_active=True)
        .select_related("bundle").prefetch_related("parts")
    )


def bundle_choices(option, found: dict) -> list:
    """A bundle option as the services it books, with its price shared out; [] if one of them is not offered."""
    choices = []
    for part in option.parts.all():
        service = found.get(part.service_id)
        if service is None:
            return []
        variants = {o.pk: o for o in service.options.all()}
        if part.service_option_id is not None and part.service_option_id not in variants:
            return []
        if part.service_option_id is None and variants:
            return []
        choices.append(service.with_option(variants.get(part.service_option_id)))
    if not choices:
        return []
    for choice, share in zip(choices, pricing.shares(option.price, [c.price for c in choices])):
        choice.bundle_option = option
        choice.part_name = choice.name
        choice.name = f"{choice.name} ({option})"
        choice.price = share
        choice.price_is_from = False
    return choices


@dataclass(frozen=True)
class BundleChoice:
    option: BundleOption
    parts: list
    minutes: int

    @property
    def names(self) -> list[str]:
        return [p.part_name for p in self.parts]


def offered_bundles(tenant) -> list[Bundle]:
    """The bundles that can be booked online, each with ``offered``: its options as BundleChoice."""
    options = list(bundle_options(tenant))
    ids = {p.service_id for o in options for p in o.parts.all()}
    found = {s.pk: s for s in bookable_services(tenant).filter(pk__in=ids)} if ids else {}
    bundles: dict[int, Bundle] = {}
    for option in options:
        parts = bundle_choices(option, found)
        if not parts:
            continue
        bundle = bundles.setdefault(option.bundle_id, option.bundle)
        if not hasattr(bundle, "offered"):
            bundle.offered = []
        bundle.offered.append(BundleChoice(option, parts, total_minutes(parts)[0]))
    return list(bundles.values())


def chosen(tenant, values) -> list:
    """The bookable services named by choice keys, each with its variant. A service that has variants needs one.

    A bundle option stands for its services; all of them together stay within MAX_CHOICES.
    """
    keys = choice_keys(values)
    bundle_ids = [k[1] for k in keys if k[0] == "b"]
    options = {o.pk: o for o in bundle_options(tenant).filter(pk__in=bundle_ids)} if bundle_ids else {}
    service_ids = {k[0] for k in keys if k[0] != "b"} | {p.service_id for o in options.values() for p in o.parts.all()}
    found = {s.pk: s for s in bookable_services(tenant).filter(pk__in=service_ids)}
    result = []
    for first, second in keys:
        if first == "b":
            option = options.get(second)
            add = bundle_choices(option, found) if option is not None else []
        else:
            service = found.get(first)
            variants = {o.pk: o for o in service.options.all()} if service is not None else {}
            if service is None:
                add = []
            elif second is None and not variants:
                add = [service]
            elif second in variants:
                add = [service.with_option(variants[second])]
            else:
                add = []
        if add and len(result) + len(add) <= MAX_CHOICES:
            result.extend(add)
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


def _taken(tenant, employee, begin: datetime, end: datetime, now=None, exclude_booking=None) -> list[Interval]:
    """Times between begin and end when the team member is away or taken by a booking (also as a helper,
    or for their turn in a booking where team members take turns)."""
    helping = Booking.helpers.through.objects.filter(employee=employee).values("booking_id")
    bookings = Booking.objects.filter(
        Booking.blocking(now), Q(employee=employee) | Q(pk__in=helping), split=False,
        busy_from__lt=end, blocked_until__gt=begin,
    )
    turns = BookingItem.objects.filter(
        employee=employee, booking__in=Booking.objects.filter(Booking.blocking(now), split=True),
        busy_from__lt=end, blocked_until__gt=begin,
    )
    if exclude_booking is not None:
        bookings = bookings.exclude(pk=exclude_booking.pk)
        turns = turns.exclude(booking_id=exclude_booking.pk)
    absences = Absence.objects.filter(employee=employee, starts_at__lt=end, ends_at__gt=begin)
    taken = [(a.starts_at, a.ends_at) for a in absences]
    for booking in bookings:
        taken.extend(booking.busy_parts(tenant.consider_standby))
    taken.extend(set(turns.values_list("busy_from", "blocked_until")))
    return sorted(taken)


def _inside(parts: list[Interval], windows: list[Interval]) -> bool:
    return all(any(w_start <= p_start and p_end <= w_end for w_start, w_end in windows) for p_start, p_end in parts)


def _overlaps(parts: list[Interval], taken: list[Interval]) -> bool:
    return any(p_start < t_end and t_start < p_end for p_start, p_end in parts for t_start, t_end in taken)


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
    return _subtract(windows, _taken(tenant, employee, day_start, day_end, now, exclude_booking))


def bookable_range(tenant, now=None) -> tuple[datetime, date]:
    """Earliest start allowed and the last day that may be booked."""
    now = now or timezone.now()
    earliest = now + timedelta(minutes=tenant.min_notice_minutes)
    last_day = timezone.localtime(now, tenant.zone).date() + timedelta(days=tenant.max_advance_days)
    return earliest, last_day


def _shortest_booking(tenant) -> int:
    """Minutes a team member needs for the shortest service bookable online."""
    lengths = []
    for service in bookable_services(tenant):
        extra = service.buffer_minutes + service.preparation_minutes
        options = list(service.options.all())
        lengths += [o.duration_minutes + extra for o in options] or [service.duration_minutes + extra]
    return min(lengths, default=0)


def _short_gap(parts: list[Interval], windows: list[Interval], minutes: int) -> bool:
    """Would the booking leave a free stretch before or after it too short for any service?"""
    shortest = timedelta(minutes=minutes)
    first, last = parts[0][0], parts[-1][1]
    for w_start, w_end in windows:
        if w_start <= first < w_end and timedelta(0) < first - w_start < shortest:
            return True
        if w_start < last <= w_end and timedelta(0) < w_end - last < shortest:
            return True
    return False


def _starts(windows: list[Interval], form: Shape, step: timedelta, midnight: datetime, flexible: bool) -> list[datetime]:
    """Start times to try: the salon's grid, counted from midnight; with flexible start times also the
    times that begin right when a team member is free and that end right when they are taken again."""
    first = windows[0][0] + timedelta(minutes=form.prep)
    offset = (first - midnight) % step
    start = first if not offset else first + (step - offset)
    starts = []
    while start < windows[-1][1]:
        starts.append(start)
        start += step
    if flexible:
        for w_start, w_end in windows:
            starts += [w_start + timedelta(minutes=form.prep), w_end - timedelta(minutes=form.busy)]
    return sorted(set(starts))


def _helpers(team, main, parts: list[Interval], count: int, windows_of) -> tuple | None:
    """The first further team members free for all these times, or None if there are not enough."""
    if count <= 0:
        return ()
    chosen = []
    for other in team:
        if other.pk != main.pk and _inside(parts, windows_of(other)):
            chosen.append(other)
            if len(chosen) == count:
                return tuple(chosen)
    return None


def turns_at(start: datetime, parts) -> list[Turn]:
    """parts: (team member, service as they do it) in order. Services one after the other with the same
    team member make one turn, with the preparation before it and the clean-up after it."""
    turns, offset, i = [], 0, 0
    while i < len(parts):
        member, j = parts[i][0], i
        while j < len(parts) and parts[j][0].pk == member.pk:
            j += 1
        form = shape([p[1] for p in parts[i:j]])
        begin = start + timedelta(minutes=offset)
        turns.append(Turn(member, tuple(range(i, j)), begin - timedelta(minutes=form.prep), begin + timedelta(minutes=form.busy)))
        offset += form.duration
        i = j
    return turns


MAX_TRIES = 150  # steps tried when sharing out the services for one start time


def _share_out(start, pools, own, windows_of, offsets=None) -> list[Turn] | None:
    """Team members for each service, one after the other, each free for their turn; the one who did the
    service before is tried first, so that the fewest hand-overs come first. None if there is no way.

    ``offsets``: when each service starts (minutes after ``start``), if that does not depend on who does
    the services before it; then a service nobody is free for rules out the start time at once.
    """
    free_for: dict = {}

    def core_free(i, offset, member) -> bool:
        """Is the team member at work and free from the preparation to the end of the service (and its
        clean-up, for the last one)? Needed whoever does the services around it."""
        key = (i, offset, member.pk)
        if key not in free_for:
            service = own[(i, member.pk)]
            begin = start + timedelta(minutes=offset)
            end = begin + timedelta(minutes=service.duration_minutes + (service.buffer_minutes if i == len(pools) - 1 else 0))
            free_for[key] = _inside([(begin - timedelta(minutes=service.preparation_minutes), end)], windows_of(member))
        return free_for[key]

    if offsets is not None and not all(any(core_free(i, offsets[i], m) for m in pool) for i, pool in enumerate(pools)):
        return None
    tries = 0

    def walk(i, offset, runs):
        """runs: (team member, services, positions, customer start, (busy from, busy until)) so far."""
        nonlocal tries
        if i == len(pools):
            return runs
        tries += 1
        if tries > MAX_TRIES:
            return None
        before = runs[-1][0].pk if runs else None
        for member in sorted(pools[i], key=lambda m: m.pk != before):
            if not core_free(i, offset, member):
                continue
            service = own[(i, member.pk)]
            if member.pk == before:  # the same team member goes on: one turn, clean-up at the end
                _m, services, positions, begin, _busy = runs[-1]
                services, positions, rest = services + [service], positions + (i,), runs[:-1]
            else:
                services, positions, begin, rest = [service], (i,), start + timedelta(minutes=offset), runs
            form = shape(services)
            busy = (begin - timedelta(minutes=form.prep), begin + timedelta(minutes=form.busy))
            if not _inside([busy], windows_of(member)):
                continue
            if any(r[0].pk == member.pk and r[4][0] < busy[1] and busy[0] < r[4][1] for r in rest):
                continue  # their own turn earlier in the same booking is still being cleaned up
            found = walk(i + 1, offset + service.duration_minutes, rest + [(member, services, positions, begin, busy)])
            if found is not None:
                return found
        return None

    runs = walk(0, 0, [])
    if runs is None:
        return None
    return [Turn(r[0], r[2], r[4][0], r[4][1]) for r in runs]


def _turn_slots(tenant, services, day, members, now, exclude_booking, online, opening, earliest) -> list[Slot]:
    """Start times when team members take turns: each service with its own team member (members gives one
    per service, or None for anyone who offers it). Services that need several team members at once
    cannot be shared out like this."""
    if len(members) != len(services) or any(s.workers_needed > 1 for s in services):
        return []
    pools = []
    for service, wanted in zip(services, members):
        pool = [m for m in candidates(tenant, [service], online=online) if wanted is None or m.pk == wanted.pk]
        if not pool:
            return []
        pools.append(pool)
    free: dict[int, list[Interval]] = {}

    def windows_of(member):
        if member.pk not in free:
            free[member.pk] = employee_windows(tenant, member, day, opening, now, exclude_booking)
        return free[member.pk]

    pools = [[m for m in pool if windows_of(m)] for pool in pools]  # at work and not fully booked that day
    if not all(pools):
        return []
    everyone = {m.pk: m for pool in pools for m in pool}
    settings = pricing.member_settings(services, list(everyone.values()))
    own = {
        (i, m.pk): pricing.for_member([service], m, settings[m.pk])[0]
        for i, service in enumerate(services) for m in pools[i]
    }
    lengths = [{own[(i, m.pk)].duration_minutes for m in pool} for i, pool in enumerate(pools)]
    offsets = None
    if all(len(found) == 1 for found in lengths):  # nobody takes longer or shorter: each service has its time
        offsets = [sum(next(iter(found)) for found in lengths[:i]) for i in range(len(lengths))]
    shortest = timedelta(minutes=sum(min(found) for found in lengths))

    resources = needed_resources(services)
    busy = resource_bookings(resources, opening[0][0], opening[-1][1], now, exclude_booking) if resources else {}
    step = timedelta(minutes=tenant.slot_minutes)
    midnight = _at(day, time(0, 0), tenant.zone)
    found = []
    for start in _starts(opening, Shape(duration=0, busy=0), step, midnight, False):
        if start < earliest:
            continue
        if start + shortest > opening[-1][1]:
            break  # too late in the day for the services even at their quickest
        turns = _share_out(start, pools, own, windows_of, offsets)
        if turns is None:
            continue
        if resources and not resources_free(resources, busy, start, max(t.blocked_until for t in turns)):
            continue
        lead = turns[0].employee
        others = tuple({t.employee.pk: t.employee for t in turns if t.employee.pk != lead.pk}.values())
        found.append(Slot(start.astimezone(tenant.zone), lead, others, tuple(turns)))
    return found


def free_slots(
    tenant, services, day: date, employee=None, now=None, exclude_booking=None, online=True, members=None,
) -> list[Slot]:
    """Start times on one day, each with the team member who would do it (and any further ones needed).

    With ``members`` (one per service, None for anyone), team members take turns. They also do when
    nobody offers all the services and no one was asked for.
    """
    services = list(services)
    if not services:
        return []
    now = now or timezone.now()
    earliest, last_day = bookable_range(tenant, now)
    if day > last_day or day < timezone.localtime(now, tenant.zone).date():
        return []
    if online and not all(s.offered_on(day) for s in services):
        return []  # a service is bookable online only on some weekdays
    opening = opening_windows(tenant, day)
    if not opening:
        return []
    if members is not None:
        return _turn_slots(tenant, services, day, list(members), now, exclude_booking, online, opening, earliest)
    team = list(candidates(tenant, services, online=online))
    if not team and employee is None and len(services) > 1:
        return _turn_slots(tenant, services, day, [None] * len(services), now, exclude_booking, online, opening, earliest)
    leads = [m for m in team if employee is None or m.pk == employee.pk]
    if not leads:
        return []
    free: dict[int, list[Interval]] = {}

    def windows_of(member):
        if member.pk not in free:
            free[member.pk] = employee_windows(tenant, member, day, opening, now, exclude_booking)
        return free[member.pk]

    settings = pricing.member_settings(services, team)
    resources = needed_resources(services)
    busy = resource_bookings(resources, opening[0][0], opening[-1][1], now, exclude_booking) if resources else {}
    step = timedelta(minutes=tenant.slot_minutes)
    midnight = _at(day, time(0, 0), tenant.zone)
    shortest = _shortest_booking(tenant) if tenant.gap_filter == "no_short_gaps" else 0
    found: dict[datetime, Slot] = {}
    for member in leads:
        # Each team member's own length for these services (salon.pricing).
        form = shape(pricing.for_member(services, member, settings[member.pk]))
        windows = windows_of(member)
        if not windows:
            continue
        for start in _starts(windows, form, step, midnight, tenant.flexible_slots):
            if start < earliest or start in found:
                continue
            parts = form.parts(start, tenant.consider_standby)
            if not _inside(parts, windows) or (shortest and _short_gap(parts, windows, shortest)):
                continue
            if resources and not resources_free(resources, busy, start, start + timedelta(minutes=form.busy)):
                continue
            helpers = _helpers(team, member, parts, form.workers - 1, windows_of)
            if helpers is not None:
                found[start] = Slot(start.astimezone(tenant.zone), member, helpers)
    return [found[start] for start in sorted(found)]


def days_with_slots(
    tenant, services, start_day: date, days: int, employee=None, now=None, members=None,
) -> list[tuple[date, int]]:
    """For a stretch of days: (day, number of free start times)."""
    return [
        (day, len(free_slots(tenant, services, day, employee, now, members=members)))
        for day in (start_day + timedelta(days=i) for i in range(days))
    ]


def conflicts(tenant, employee, start: datetime, form: Shape, now=None, exclude_booking=None, services=()) -> bool:
    """Would this booking overlap another booking or an absence of the team member, or a room or
    piece of equipment the services need that is in use?"""
    parts = form.parts(start, tenant.consider_standby)
    if _overlaps(parts, _taken(tenant, employee, parts[0][0], parts[-1][1], now, exclude_booking)):
        return True
    resources = needed_resources(services)
    end = start + timedelta(minutes=form.busy)
    busy = resource_bookings(resources, start, end, now, exclude_booking)
    return not resources_free(resources, busy, start, end)


def turns_conflict(tenant, turns, now=None, exclude_booking=None, services=()) -> bool:
    """Would one of these turns overlap another booking or an absence of its team member, or a room or
    piece of equipment the services need that is in use?"""
    for turn in turns:
        part = [(turn.busy_from, turn.blocked_until)]
        if _overlaps(part, _taken(tenant, turn.employee, turn.busy_from, turn.blocked_until, now, exclude_booking)):
            return True
    resources = needed_resources(services)
    if not resources or not turns:
        return False
    start, end = min(t.busy_from for t in turns), max(t.blocked_until for t in turns)
    return not resources_free(resources, resource_bookings(resources, start, end, now, exclude_booking), start, end)


def booked_turns(booking) -> list[Turn]:
    """The turns of a booking where team members take turns, as booked."""
    turns: list[Turn] = []
    for i, item in enumerate(booking.items.select_related("employee")):
        if item.employee is None or item.busy_from is None:
            continue
        last = turns[-1] if turns else None
        if last is not None and last.employee.pk == item.employee.pk and last.busy_from == item.busy_from:
            turns[-1] = Turn(last.employee, last.indices + (i,), last.busy_from, last.blocked_until)
        else:
            turns.append(Turn(item.employee, (i,), item.busy_from, item.blocked_until))
    return turns


def helpers_for(tenant, services, start: datetime, form: Shape, main, now=None, exclude_booking=None) -> tuple | None:
    """Further team members for a booking the team enters: free then, preferably at work then."""
    count = form.workers - 1
    if count <= 0:
        return ()
    parts = form.parts(start, tenant.consider_standby)
    day = timezone.localtime(start, tenant.zone).date()
    opening = opening_windows(tenant, day)
    others = [m for m in candidates(tenant, services, online=False) if m.pk != main.pk]
    free = [m for m in others if not _overlaps(parts, _taken(tenant, m, parts[0][0], parts[-1][1], now, exclude_booking))]
    at_work = [m for m in free if _inside(parts, employee_windows(tenant, m, day, opening, now, exclude_booking))]
    chosen = (at_work + [m for m in free if m not in at_work])[:count]
    return tuple(chosen) if len(chosen) == count else None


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
