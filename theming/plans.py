"""A saved style planned for a stretch of days (round 51, Rulings 808-841).

The plans of today and later are cached as one list, for as long as the appearance is, and
an empty list is cached too: most clubs have no plan, and the home page asks once per
session row. Today's plan is picked from the list by date, so the switch is exact at the
club's midnight and costs no query once the list is cached (Ruling 831)."""
import copy
from datetime import date, timedelta

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

from theming.models import CACHE_SECONDS, LOOK, Appearance, PlannedLook, SavedStyle

PLANS_KEY = "theming.plans"


def _plans() -> list[PlannedLook]:
    """The plans whose last day is today or later, first day first. The cached list can hold
    a plan that has ended since: ``plan_for`` decides by date, so that is harmless."""
    plans = cache.get(PLANS_KEY)
    if plans is None:
        plans = list(PlannedLook.objects.filter(ends_on__gte=timezone.localdate()))
        cache.set(PLANS_KEY, plans, CACHE_SECONDS)
    return plans


def plan_for(day, plans=None) -> PlannedLook | None:
    """The plan worn on ``day``, if any: the first in order whose days include it, from
    ``plans`` (in their order) or else the cached list."""
    return next((plan for plan in (_plans() if plans is None else plans)
                 if plan.starts_on <= day <= plan.ends_on), None)


def planned(appearance: Appearance) -> Appearance:
    """``appearance`` as the families see it today: itself without a plan, else a copy with
    the plan's look and its stamp for the versions (Rulings 810, 832). Only the look changes:
    the name, the logo, the notice and the rest stay the club's own. ``appearance`` itself is
    never changed, so the cached row stays the club's own look."""
    plan = plan_for(timezone.localdate())
    if plan is None:
        return appearance
    worn = copy.copy(appearance)  # shallow is enough: the look's fields are strings
    for name in LOOK:
        setattr(worn, name, getattr(plan, name))
    worn.plan_stamp = (plan.id, plan.planned_at)
    return worn


def make_plan(style: SavedStyle, starts_on, ends_on) -> PlannedLook:
    """Plan ``style`` from ``starts_on`` to ``ends_on``: a copy of its name and look, the
    heading font as stored (Ruling 839)."""
    return PlannedLook.objects.create(
        name=style.name, starts_on=starts_on, ends_on=ends_on,
        **{name: getattr(style, name) for name in LOOK},
    )


def forget_plans() -> None:
    cache.delete(PLANS_KEY)


def forget_plans_once_committed(**kwargs) -> None:
    """After a plan is saved or removed: a read inside the same transaction cannot put the
    old list back, since the key goes only once the change is visible to every request."""
    transaction.on_commit(forget_plans)


def days_of(plan: PlannedLook) -> str:
    """A plan's days as the editor names them (Ruling 836): one day in DATE_FORMAT, else the
    first and the last day, each in DATE_FORMAT, joined by a dash. The same in every language,
    with no shortened forms to get wrong."""
    first = date_format(plan.starts_on, "DATE_FORMAT")
    if plan.starts_on == plan.ends_on:
        return first
    return f"{first} – {date_format(plan.ends_on, 'DATE_FORMAT')}"


def plan_label(plan: PlannedLook, today) -> str:
    """A plan as its tick box names it: its name and days, and today's marked as running
    (Ruling 836)."""
    label = _("%(name)s, %(days)s") % {"name": plan.name, "days": days_of(plan)}
    if plan.starts_on <= today <= plan.ends_on:
        running = _("running now")  # outside the f-string, where makemessages finds it
        label = f"{label} ({running})"
    return label


def next_free_day(plans, plan: PlannedLook) -> date:
    """The first day after ``plan`` that none of ``plans`` covers: adjacent plans run on, so
    the club's own look comes back only after the last of them (Ruling 837)."""
    day = plan.ends_on
    # A plan written before Ruling 970 may run to the last date there is: it stops there.
    while day < date.max:
        day += timedelta(days=1)
        covering = plan_for(day, plans)
        if covering is None:
            return day
        day = covering.ends_on
    return date.max


def running_plan_notice() -> str:
    """The editor's notice while a plan runs (Ruling 837), "" without one. Read fresh from the
    database, as the editor reads the saved look: it tells what was saved last."""
    today = timezone.localdate()
    plans = list(PlannedLook.objects.filter(ends_on__gte=today))
    running = plan_for(today, plans)
    if running is None:
        return ""
    return _(
        "Until %(date)s the site, with its icons and pictures, shows the style “%(name)s”. "
        "Changes to the look apply from %(next)s, everything else at once."
    ) % {
        "date": date_format(running.ends_on, "DATE_FORMAT"),
        "name": running.name,
        "next": date_format(next_free_day(plans, running), "DATE_FORMAT"),
    }
