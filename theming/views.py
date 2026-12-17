import json
import unicodedata
from datetime import datetime

from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from theming.icons import ICONS, icons_version, render_icon
from theming.look_preview import (
    COOKIE, NotAPreview, PreviewEnded, forget, keep_from_caches, read_token, wear,
)
from theming.models import Appearance, version_of
from theming.theme import current_theme

# The manifest's icons, with what launchers may do with them (Ruling 129).
ICON_CACHE_SECONDS = 24 * 60 * 60
MANIFEST_ICONS = (("icon-192", "any"), ("icon-512", "any"), ("maskable-512", "maskable"))


def first_letter(name: str) -> str:
    """The club name's first letter or digit, as one upper-case character.

    Skips quotes, emoji and flags (a lone half of a flag is no glyph);
    "ß" becomes "S"."""
    for char in name:
        if is_letter_or_digit(char):
            return next((c for c in char.upper() if is_letter_or_digit(c)), char)
    return "?"


def is_letter_or_digit(char: str) -> bool:
    # Modifier letters such as the apostrophe in "ʼN" are not shown on their own.
    return char.isalnum() and unicodedata.category(char) != "Lm"


@require_safe
def favicon_svg(request):
    theme = current_theme()
    letter = first_letter(theme.club_name)
    response = render(
        request,
        "theming/favicon.svg",
        {"letter": letter, "fill": theme.light.accent, "ink": theme.light.on_accent},
        content_type="image/svg+xml",
    )
    response["Cache-Control"] = "public, max-age=3600"
    return response


@require_safe
def favicon_ico(request):
    return HttpResponseRedirect(current_theme().icon_url)


def _saved_logo() -> tuple[bytes, str, datetime] | None:
    """(bytes, type, updated_at) of the logo, straight from the database: the cached
    appearance has no logo bytes. None without a logo."""
    row = Appearance.objects.filter(pk=1).values_list("logo", "logo_type", "updated_at").first()
    if row is None or not row[0] or not row[1]:
        return None
    logo, logo_type, updated_at = row
    return bytes(logo), logo_type, updated_at


@require_safe
def brand_logo(request):
    saved = _saved_logo()
    if saved is None:
        raise Http404
    return _image_response(request, *saved)


def _saved_heading_font() -> tuple[bytes, str, datetime] | None:
    """(bytes, type, updated_at) of the club's own heading font, straight from the database, as
    the logo's (Ruling 5023). None without bytes or type."""
    row = Appearance.objects.filter(pk=1).values_list(
        "heading_font_file", "heading_font_type", "updated_at"
    ).first()
    if row is None or not row[0] or not row[1]:
        return None
    data, font_type, updated_at = row
    return bytes(data), font_type, updated_at


@require_safe
def brand_heading_font(request):
    """The club's own font for the headings, as uploaded, with its type, nosniff and nothing it may
    load or run (Rulings 5004, 5023, 5038). Served whether or not it is chosen: the editor's sample
    shows it. The same file in every language, kept for good only under the current version."""
    saved = _saved_heading_font()
    if saved is None:
        raise Http404
    response = _image_response(request, *saved)
    response.drop_vary = True
    return response


@require_safe
def brand_cover(request, size):
    # Only this size's bytes are read; a zero width means "no cover".
    row = Appearance.objects.filter(pk=1).values_list(
        f"cover_{size}", "cover_width", "updated_at"
    ).first()
    if row is None or not row[0] or not row[1]:
        raise Http404
    data, _width, updated_at = row
    return _image_response(request, bytes(data), "image/jpeg", updated_at)


@require_safe
def app_icon(request, name):
    """A home-screen icon, drawn from the saved appearance once per version (Rulings 130,
    214): the bytes are kept in the cache, and browsers keep them for a year under the
    version. A request with another version still gets the current picture."""
    if name not in ICONS:
        raise Http404
    theme = current_theme()
    token = icons_version(theme)
    key = f"app-icon:{name}:{token}"
    png = cache.get(key)
    if png is None:
        saved = _saved_logo() if theme.logo_url else None  # no query without a logo
        logo = saved[0] if saved else None
        png = render_icon(theme, logo, name)
        cache.set(key, png, ICON_CACHE_SECONDS)
    response = HttpResponse(png, content_type="image/png")
    _cache_headers(response, request, token)
    _picture_headers(response)
    response.drop_vary = True  # the same picture in every language
    return response


@require_safe
def manifest(request):
    """The web app manifest (Ruling 129). The site's language, not the visitor's, so every
    visitor gets the same file. An always-dark club's colours are the dark ones (Ruling 541)."""
    theme = current_theme()
    token = icons_version(theme)
    dark = theme.mode == "dark"
    data = {
        "id": "/",
        "name": theme.club_name,
        "start_url": "/",
        "scope": "/",
        "display": "minimal-ui",
        "lang": settings.LANGUAGE_CODE,
        "dir": "ltr",
        "theme_color": theme.theme_color_dark if dark else theme.theme_color_light,  # as the pages' bar (Ruling 4033)
        "background_color": (theme.dark if dark else theme.light).bg,
        "icons": [
            {
                "src": f"{reverse('app_icon', kwargs={'name': name})}?v={token}",
                "sizes": "{0}x{0}".format(ICONS[name][0]),
                "type": "image/png",
                "purpose": purpose,
            }
            for name, purpose in MANIFEST_ICONS
        ],
    }
    response = HttpResponse(
        json.dumps(data, ensure_ascii=False), content_type="application/manifest+json"
    )
    # A stable URL, always checked again: it is tiny, and installed apps re-read it.
    response["Cache-Control"] = "no-cache"
    response.drop_vary = True  # the same file in every language
    return response


def _cache_headers(response, request, version) -> None:
    """Kept for good only under the current version; any other (an old one, or none)
    is checked again every time."""
    if request.GET.get("v") == str(version):
        response["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        response["Cache-Control"] = "no-cache"


def _picture_headers(response) -> None:
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'"


def _image_response(request, data, content_type, updated_at):
    response = HttpResponse(data, content_type=content_type)
    _cache_headers(response, request, version_of(updated_at))
    _picture_headers(response)
    return response


def _home() -> HttpResponseRedirect:
    """A 303 to the home page: the only place a preview's addresses lead (Rulings 1003, 1008)."""
    response = HttpResponseRedirect(reverse("home"))
    response.status_code = 303
    return response


@require_safe
def look_end_view(request):
    """«End preview» (Ruling 1008): a GET, since it only takes away this browser's own preview
    and changes nothing on the site."""
    response = _home()
    forget(response)
    return response


@require_safe
def look_preview_view(request, token):
    """A preview link (Ruling 1003). A good one sets the cookie and goes home, never anywhere
    else; one whose hours are over says so (410); anything else is not found. No login and no
    limit: nothing is written (Ruling 1030)."""
    try:
        preview = read_token(token)
    except NotAPreview:
        raise Http404 from None
    except PreviewEnded:
        return _ended(request)
    response = _home()
    wear(response, request, token, preview.until)
    return response


def _ended(request):
    """The 410 page, in the saved look whatever the cookie holds; it removes an old cookie and
    no cache keeps it (Rulings 1003, 1030)."""
    request.look_preview = None
    response = render(request, "theming/look_ended.html", status=410)
    if COOKIE in request.COOKIES:
        forget(response)
    keep_from_caches(response)
    return response
