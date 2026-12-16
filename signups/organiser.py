"""The numbers an organiser sees for each session: «Demnächst» and the sessions list (Ruling 744)."""
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import Coalesce

from signups.models import Signup


def with_numbers(queryset):
    """The sessions with their confirmed headcount and parts, and the open sign-ups, counted
    in the same query: `taken`, `adults`, `children`, `pending` and `waiting`.

    Summed in the database as on the member home page, so `taken` matches
    Session.places_left() and `adults`/`children` Session.headcount()."""
    confirmed = Q(signups__status=Signup.Status.CONFIRMED)
    return queryset.annotate(
        taken=Coalesce(Sum(F("signups__adults") + F("signups__children"), filter=confirmed), 0),
        adults=Coalesce(Sum("signups__adults", filter=confirmed), 0),
        children=Coalesce(Sum("signups__children", filter=confirmed), 0),
        pending=Count("signups", filter=Q(signups__status=Signup.Status.PENDING)),
        waiting=Count("signups", filter=Q(signups__status=Signup.Status.WAITING)),
    )


def fill_percent(session) -> int:
    """How full the fill bar is: 0 to 100, and 0 without a limit."""
    if not session.max_people:
        return 0
    return min(100, session.taken * 100 // session.max_people)
