"""Organiser view: a printable list of who is expected at a session, and at the door the
place to tick the families who arrive (round 46)."""
import unicodedata
from dataclasses import dataclass

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from signups.models import Session, Signup


def name_key(name: str) -> str:
    """Sort key that files "Ärger" under A and "Émile" under E."""
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()


@dataclass(frozen=True)
class Arrivals:
    """How many of the confirmed families, and of their people, have arrived."""

    families: int
    of_families: int
    people: int
    of_people: int

    @property
    def absent(self) -> int:
        """The families without a tick: the no-show step's count (Ruling 694)."""
        return self.of_families - self.families

    def line(self) -> str:
        """The live line, «Da: 5 von 8 Familien · 12 von 19 Personen». Each plural follows
        its own total (Ruling 696); the script only ever shows this finished text."""
        families = ngettext(
            "%(n)d of %(total)d family", "%(n)d of %(total)d families", self.of_families
        ) % {"n": self.families, "total": self.of_families}
        people = ngettext(
            "%(n)d of %(total)d person", "%(n)d of %(total)d people", self.of_people
        ) % {"n": self.people, "total": self.of_people}
        return _("Here: %(families)s · %(people)s") % {"families": families, "people": people}


def arrivals(session: Session) -> Arrivals:
    """Counted in the database, so an answer after a tick includes every other phone's
    ticks too (Ruling 692). People are adults plus children of the families."""
    here = Q(arrived_at__isnull=False)
    people = F("adults") + F("children")
    return Arrivals(**session.signups.filter(status=Signup.Status.CONFIRMED).aggregate(
        families=Count("pk", filter=here),
        of_families=Count("pk"),
        people=Sum(people, filter=here, default=0),
        of_people=Sum(people, default=0),
    ))


def attendance_view(request, pk: int):
    """GET shows the list; POST ticks a family or runs the no-show step (Ruling 691).
    The URL takes GET, HEAD and POST only (admin.py)."""
    user = request.user
    if not (user.has_perm("signups.view_session") or user.has_perm("signups.change_session")):
        raise PermissionDenied
    if request.method == "POST" and not user.has_perm("signups.change_signup"):
        raise PermissionDenied  # before anything is read from the form
    session = get_object_or_404(Session, pk=pk)
    if request.method == "POST":
        return _post(request, session)
    signups = session.signups.all()
    rows = sorted(
        (s for s in signups if s.status == Signup.Status.CONFIRMED),
        key=lambda s: name_key(s.name),
    )
    adults = sum(s.adults for s in rows)
    children = sum(s.children for s in rows)
    # Each answer under its name until it expires; the question once above the table, as it
    # is now, or «Answers» once it is removed (Rulings 1627, 1629).
    expired = session.answers_expired()
    for row in rows:
        row.shown_answer = "" if expired else row.answer
    answered = any(row.shown_answer for row in rows)
    # Without change_signup, or on a called-off session, the page stays the printable
    # list it was (Rulings 672, 699).
    ticking = user.has_perm("signups.change_signup") and not session.is_cancelled
    context = {
        **admin.site.each_context(request),
        "opts": Session._meta,
        # One heading for one thing (Ruling 3127): «Attendance list», then the session.
        "title": _("Attendance list"),
        "subtitle": session.title,
        "session": session,
        "rows": rows,
        "adults": adults,
        "children": children,
        "total": adults + children,
        "answers_question": (session.question or _("Answers")) if answered else "",
        "pending_count": sum(1 for s in signups if s.status == Signup.Status.PENDING),
        "waiting_count": sum(1 for s in signups if s.status == Signup.Status.WAITING),
        "ticking": ticking,
    }
    if ticking:
        counts = arrivals(session)
        context["arrivals"] = counts
        # Not before the start: nobody is marked absent while families still arrive.
        context["no_show_step"] = session.has_started()
        context["no_show_label"] = no_show_label(counts.absent)
    return render(request, "admin/signups/attendance.html", context)


def no_show_label(absent: int) -> str:
    """The no-show step's button. A tick answers with it too, so the count on the button
    never lags behind the live line (Ruling 890)."""
    if not absent:
        return _("Everyone is here – nothing to mark")
    return ngettext(
        "Mark everyone without “Here” as did not turn up (%(n)d family)",
        "Mark everyone without “Here” as did not turn up (%(n)d families)",
        absent,
    ) % {"n": absent}


def _list_url(session: Session) -> str:
    return reverse("admin:signups_session_attendance", args=[session.pk])


def _post(request, session: Session):
    """Only ``signup``, ``arrived`` and ``action`` are read (Ruling 691)."""
    action = request.POST.get("action")
    if action == "no_shows":
        return _no_shows(request, session)
    if action is not None:
        return HttpResponseBadRequest()
    try:
        signup_pk = int(request.POST.get("signup", ""))
    except ValueError:
        return HttpResponseBadRequest()
    arrived = request.POST.get("arrived")
    if arrived not in ("0", "1"):
        return HttpResponseBadRequest()
    if session.is_cancelled:
        raise PermissionDenied
    # One update each, no read first: two phones ticking the same family keep the first
    # time (Ruling 692), and the numbers an organiser edits meanwhile are not written.
    rows = Signup.objects.filter(pk=signup_pk, session=session, status=Signup.Status.CONFIRMED)
    if arrived == "1":
        # A family that arrives late is not a no-show (Ruling 674).
        changed = rows.update(
            arrived_at=Coalesce(F("arrived_at"), Value(timezone.now())), no_show=False
        )
    else:
        changed = rows.update(arrived_at=None)
    if not changed:
        raise Http404
    if request.headers.get("X-Requested-With") == "fetch":
        counts = arrivals(session)
        return JsonResponse({
            "arrived": arrived == "1",
            "families": counts.families,
            "people": counts.people,
            "line": counts.line(),
            "step": no_show_label(counts.absent),
            "absent": counts.absent,
        })
    return redirect(f"{_list_url(session)}#signup-{signup_pk}")


def _no_shows(request, session: Session):
    """Every confirmed family without a tick did not turn up; those with one did
    (Rulings 678, 694, 695). Running it again after a late tick gives the same result."""
    if session.is_cancelled:
        raise PermissionDenied
    if not session.has_started():
        return HttpResponseBadRequest()  # families may still be arriving
    confirmed = session.signups.filter(status=Signup.Status.CONFIRMED)
    with transaction.atomic():
        marked = confirmed.filter(no_show=False, arrived_at__isnull=True).update(no_show=True)
        cleared = confirmed.filter(no_show=True, arrived_at__isnull=False).update(no_show=False)
    if marked or cleared:
        messages.success(request, ngettext(
            "%(n)d family marked as did not turn up.",
            "%(n)d families marked as did not turn up.",
            marked,
        ) % {"n": marked})
    else:
        messages.info(request, _(
            "Nothing changed: everyone without “Here” is already marked as did not turn up."
        ))
    return redirect(_list_url(session))
