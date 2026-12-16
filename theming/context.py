from theming.icons import icons_version
from theming.theme import current_theme


def theme(request):
    theme = current_theme()
    return {
        "theme": theme,
        "theme_css": theme.css_for_mode("light", only=True, text=True) if theme.mode == "light" else theme.css,
        "icons_version": icons_version(theme),
    }
