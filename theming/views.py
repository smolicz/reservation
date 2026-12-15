from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.views.decorators.http import require_safe

from theming.models import Appearance
from theming.theme import current_theme


@require_safe
def favicon_svg(request):
    theme = current_theme()
    name = theme.club_name.strip()
    letter = name[0].upper() if name else "?"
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
    appearance = Appearance.load()
    if not appearance.logo:
        raise Http404
    response = HttpResponse(bytes(appearance.logo), content_type=appearance.logo_type)
    response["Cache-Control"] = "public, max-age=31536000, immutable"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'"
    return response
