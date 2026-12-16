"""Organiser view: a printable list of who is expected at a session."""
import unicodedata

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from signups.models import Session, Signup


def name_key(name: str) -> str:
    """Sort key that files "Ärger" under A and "Émile" under E."""
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()


def attendance_view(request, pk: int):
    user = request.user
    if not (user.has_perm("signups.view_session") or user.has_perm("signups.change_session")):
        raise PermissionDenied
    session = get_object_or_404(Session, pk=pk)
    signups = session.signups.all()
    rows = sorted(
        (s for s in signups if s.status == Signup.Status.CONFIRMED),
        key=lambda s: name_key(s.name),
    )
    adults = sum(s.adults for s in rows)
    children = sum(s.children for s in rows)
    context = {
        **admin.site.each_context(request),
        "title": session.title,
        "session": session,
        "rows": rows,
        "adults": adults,
        "children": children,
        "total": adults + children,
        "pending_count": sum(1 for s in signups if s.status == Signup.Status.PENDING),
        "waiting_count": sum(1 for s in signups if s.status == Signup.Status.WAITING),
    }
    return render(request, "admin/signups/attendance.html", context)
