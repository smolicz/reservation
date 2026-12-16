import unicodedata

from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.views.decorators.http import require_safe

from theming.models import Appearance, version_of
from theming.theme import current_theme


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


@require_safe
def brand_logo(request):
    # Straight from the database: the cached appearance has no logo bytes.
    row = Appearance.objects.filter(pk=1).values_list("logo", "logo_type", "updated_at").first()
    if row is None or not row[0] or not row[1]:
        raise Http404
    logo, logo_type, updated_at = row
    return _image_response(request, bytes(logo), logo_type, updated_at)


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


def _image_response(request, data, content_type, updated_at):
    response = HttpResponse(data, content_type=content_type)
    if request.GET.get("v") == str(version_of(updated_at)):
        response["Cache-Control"] = "public, max-age=31536000, immutable"
    else:  # an old or missing version: never keep it for good
        response["Cache-Control"] = "no-cache"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'"
    return response
