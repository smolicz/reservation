"""Template tags for the organiser start page."""
from django import template
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from signups.links import club_calendar_links
from signups.models import Session, Signup

register = template.Library()


@register.simple_tag
def coming_up(user, limit=5):
    """The next sessions with their headcount, or None without view or change permission.

    One query: the confirmed headcount is summed in the database, as on the
    member home page, so it matches Session.places_left().
    """
    # Change includes view, as everywhere in the organiser area.
    if not (user.has_perm("signups.view_session") or user.has_perm("signups.change_session")):
        return None
    sessions = (
        Session.objects.filter(cancelled_at__isnull=True, ends_at__gte=timezone.now())
        .annotate(
            taken=Coalesce(
                Sum(
                    F("signups__adults") + F("signups__children"),
                    filter=Q(signups__status=Signup.Status.CONFIRMED),
                ),
                0,
            ),
            pending=Count("signups", filter=Q(signups__status=Signup.Status.PENDING)),
            waiting=Count("signups", filter=Q(signups__status=Signup.Status.WAITING)),
        )
        .order_by("starts_at", "pk")[:limit]
    )
    for session in sessions:
        session.percent = (
            min(100, session.taken * 100 // session.max_people) if session.max_people else 0
        )
    return list(sessions)


@register.simple_tag
def club_calendar_feed():
    """The address of the public club calendar, for organisers to share."""
    return club_calendar_links().feed
