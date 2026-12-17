"""Template tags for the organiser start page."""
from django import template
from django.conf import settings
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from signups.daywords import at_the_door
from signups.links import club_calendar_links
from signups.models import Session
from signups.organiser import fill_percent, places_left, room, with_numbers
from theming.history import LOOK
from theming.models import Appearance, EarlierLook
from theming.palette import normalize_hex

register = template.Library()


@register.simple_tag
def coming_up(user, limit=5):
    """The next sessions with their headcount, or None without view or change permission.

    One query: the numbers are the sessions list's own (`with_numbers`, Ruling 744),
    summed in the database, so they match Session.places_left().
    """
    # Change includes view, as everywhere in the organiser area.
    if not (user.has_perm("signups.view_session") or user.has_perm("signups.change_session")):
        return None
    now = timezone.now()
    sessions = with_numbers(
        Session.objects.filter(cancelled_at__isnull=True, ends_at__gte=now)
    ).order_by("starts_at", "pk")[:limit]  # sliced after the annotation (Ruling 775)
    for session in sessions:
        session.percent = fill_percent(session)
        session.at_the_door = at_the_door(session, now)  # Ruling 693
        session.room, session.left = room(session, now), places_left(session)  # Ruling 4505
    return list(sessions)


@register.simple_tag
def club_calendar_feed():
    """The address of the public club calendar, for organisers to share."""
    return club_calendar_links().feed


def _same_look(name, value) -> bool:
    """Whether ``value`` is the model field's default (colours compared as normalised hex)."""
    default = Appearance._meta.get_field(name).default
    if name == "accent":
        try:
            return normalize_hex(value) == normalize_hex(default)
        except ValueError:
            return False
    return value == default


@register.simple_tag
def first_steps(user, request):
    """The organiser's setup checklist, or None when it is not for this user, was hidden,
    or every step is done. Costs at most three queries: the appearance comes from the cache,
    and the admin log is read only when nothing cheaper decided the look step."""
    if not user.has_perms(["theming.change_appearance", "signups.add_session"]):
        return None
    if request.session.get("first_steps_hidden"):
        return None
    appearance = Appearance.load()
    kinds = set(Session.objects.values_list("is_example", flat=True).distinct())
    named = bool(appearance.club_name.strip()) or settings.CLUB_NAME != settings.DEFAULT_CLUB_NAME
    look_done = (
        bool(appearance.logo_type)
        # The optional second colour alone does not make a look (Ruling 288, §8.7), nor
        # the heading font (Ruling 319, §8.11).
        or any(not _same_look(name, getattr(appearance, name)) for name in LOOK
               if name not in ("second_colour", "heading_font"))
        or EarlierLook.objects.exists()
        or bool(appearance.cover_width and not appearance.cover_is_sample)
        or LogEntry.objects.filter(
            content_type=ContentType.objects.get_for_model(Appearance),
            action_flag__in=[ADDITION, CHANGE],
        ).exists()
    )
    steps = [
        {"key": "name", "title": _("Give the club its name"), "done": named,
         "url": reverse("admin:theming_appearance_changelist"), "link": _("Appearance")},
        {"key": "look", "title": _("Make it look like your club"),
         "done": look_done,
         "url": reverse("admin:theming_appearance_changelist"), "link": _("Appearance")},
        {"key": "session", "title": _("Add your first session"), "done": False in kinds,
         "url": reverse("admin:signups_session_add"), "link": _("Add session")},
    ]
    if True in kinds and user.has_perm("signups.delete_session"):
        steps.append({"key": "examples", "title": _("Remove the examples"), "done": False,
                      "url": reverse("admin:signups_session_remove_examples"),
                      "link": _("Remove examples")})
    done = sum(step["done"] for step in steps)
    if done == len(steps):
        return None
    return {"steps": steps, "done": done, "total": len(steps)}
