"""Organiser views: a printable A4 poster and the QR code for a session."""
import textwrap

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import translation

from signups.links import session_url
from signups.models import Session
from signups.qr import qr_png, qr_svg
from theming.theme import current_theme


def _session_for(request, pk: int) -> Session:
    user = request.user
    if not (user.has_perm("signups.view_session") or user.has_perm("signups.change_session")):
        raise PermissionDenied
    return get_object_or_404(Session, pk=pk)


def poster_view(request, pk: int):
    session = _session_for(request, pk)
    link = session_url(session)
    theme = current_theme()
    context = {
        "session": session,
        "link": link,
        "qr": None if session.is_cancelled else qr_svg(link),
        "description": textwrap.shorten(" ".join(session.description.split()), 300, placeholder="…"),
        "theme": theme,
        # Overrides the context processor's light-and-dark CSS: paper is light.
        "theme_css": theme.css_for_mode("light"),
    }
    # Members read the poster, so it is in the installation's language.
    with translation.override(settings.LANGUAGE_CODE):
        response = render(request, "admin/signups/poster.html", context)
    response["Content-Language"] = settings.LANGUAGE_CODE
    return response


def qr_view(request, pk: int):
    session = _session_for(request, pk)
    response = HttpResponse(qr_png(session_url(session)), content_type="image/png")
    response["Content-Disposition"] = f'attachment; filename="qr-{session.public_id}.png"'
    return response
