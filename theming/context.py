from django.urls import reverse
from django.utils.safestring import mark_safe

from theming.icons import icons_version
from theming.look_preview import BAND_CSS
from theming.theme import current_theme, own_theme, preview_theme


def theme(request):
    # The organiser area keeps the club's own look; the families' pages wear a plan (Ruling 833),
    # or, in a browser with a preview, its look (Rulings 1004, 1021).
    admin = request.path.startswith(reverse("admin:index"))
    preview = None if admin else getattr(request, "look_preview", None)
    if preview is not None:
        return _wear(request, preview)
    theme = own_theme() if admin else current_theme()
    return {
        "theme": theme,
        "theme_css": theme.page_css,
        "icons_version": icons_version(theme),
    }


def _wear(request, preview):
    """The preview's look, with the band's styles after the page's own (Ruling 1027). The
    versions are the families', so the icons keep their look (Ruling 1022)."""
    theme = preview_theme(preview.look)
    request.look_preview_worn = True  # for the middleware: no cache keeps this page (Ruling 1023)
    return {
        "theme": theme,
        "theme_css": mark_safe(theme.page_css + BAND_CSS),
        "icons_version": icons_version(theme),
        "look_preview": preview,
    }
