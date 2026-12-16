from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.views.decorators.http import require_safe

from theming.models import Appearance, version_of
from theming.theme import current_theme


@require_safe
def favicon_svg(request):
    theme = current_theme()
    name = theme.club_name.strip()
    letter = name[0].upper()[0] if name else "?"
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
    response = HttpResponse(bytes(logo), content_type=logo_type)
    if request.GET.get("v") == str(version_of(updated_at)):
        response["Cache-Control"] = "public, max-age=31536000, immutable"
    else:  # an old or missing version: never keep it for good
        response["Cache-Control"] = "no-cache"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'"
    return response
