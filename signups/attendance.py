"""Organiser view: a printable list of who is expected at a session."""
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from signups.models import Session, Signup


def attendance_view(request, pk: int):
    user = request.user
    if not (user.has_perm("signups.view_session") or user.has_perm("signups.change_session")):
        raise PermissionDenied
    session = get_object_or_404(Session, pk=pk)
    signups = session.signups.all()
    rows = sorted(
        (s for s in signups if s.status == Signup.Status.CONFIRMED),
        key=lambda s: s.name.casefold(),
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
    }
    return render(request, "admin/signups/attendance.html", context)
