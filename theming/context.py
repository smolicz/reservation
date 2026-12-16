from django.urls import reverse

from theming.icons import icons_version
from theming.theme import current_theme, own_theme


def theme(request):
    # The organiser area keeps the club's own look; the families' pages wear a plan (Ruling 833).
    admin = request.path.startswith(reverse("admin:index"))
    theme = own_theme() if admin else current_theme()
    return {
        "theme": theme,
        "theme_css": theme.page_css,
        "icons_version": icons_version(theme),
    }
