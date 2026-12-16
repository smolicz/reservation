from theming.icons import icons_version
from theming.theme import current_theme


def theme(request):
    theme = current_theme()
    # Always light or always dark: one palette, and "only" keeps browsers from darkening or
    # lightening the page on their own (Rulings 529, 539).
    return {
        "theme": theme,
        "theme_css": theme.css if theme.mode == "auto" else theme.css_for_mode(theme.mode, only=True, text=True),
        "icons_version": icons_version(theme),
    }
