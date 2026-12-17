"""Organiser views: a printable A4 poster and the QR code for a session."""
import textwrap

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import translation
from django.utils.text import Truncator

from signups.links import session_url
from signups.models import Session, SessionPicture
from signups.pictures import picture_url
from signups.qr import QUIET_ZONE, qr_modules, qr_png, qr_svg
from theming.theme import current_theme

DESCRIPTION_CHARS = 300


def may_see_sessions(user) -> bool:
    """View or change permission: change includes view, as everywhere in the organiser area."""
    return user.has_perm("signups.view_session") or user.has_perm("signups.change_session")


def _session_for(request, pk: int) -> Session:
    if not may_see_sessions(request.user):
        raise PermissionDenied
    return get_object_or_404(Session, pk=pk)


def short_description(text: str) -> str:
    """The first 300 characters, cut at a word."""
    text = " ".join(text.split())
    short = textwrap.shorten(text, DESCRIPTION_CHARS, placeholder="…")
    if short == "…":  # one word longer than the limit: cut inside it
        short = Truncator(text).chars(DESCRIPTION_CHARS)
    return short


def poster_view(request, pk: int):
    session = _session_for(request, pk)
    link = session_url(session)
    # The link breaks only before the session's code, never inside a part.
    head, marker, tail = link.rpartition("/s/")
    theme = current_theme()
    context = {
        "session": session,
        "link": link,
        "link_head": head + marker,
        "link_tail": tail,
        "qr": None,
        # A called-off session's description no longer applies (Ruling 2902).
        "description": "" if session.is_cancelled else short_description(session.description),
        "theme": theme,
        # Overrides the context processor's light-and-dark CSS: paper is light.
        "theme_css": theme.css_for_mode("light"),
    }
    if not session.is_cancelled:
        modules = qr_modules(link)
        context["qr"] = qr_svg(link)
        # Whole symbol / visible code, so CSS can size the code without the quiet zone.
        context["qr_ratio"] = f"{(modules + 2 * QUIET_ZONE) / modules:.4f}"
        # Metadata only: the bytes are fetched by the browser from the picture URL.
        picture = SessionPicture.objects.defer("large", "small").filter(session=session).first()
        if picture:
            context["has_picture"] = True
            if request.GET.get("picture") != "0":
                context["picture"] = picture
                context["picture_url"] = picture_url(session.public_id, "large", picture.updated_at)
                context["picture_position"] = SessionPicture.position_of(picture.focus)
    # The toolbar is the organiser's and is not printed: the page's language (Ruling 2903).
    context["toolbar_lang"] = translation.get_language()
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
