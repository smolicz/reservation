from theming.icons import icons_version
from theming.theme import current_theme


def theme(request):
    theme = current_theme()
    return {
        "theme": theme,
        "theme_css": theme.css if theme.dark_mode else theme.css_for_mode("light", only=True, text=True),
        "icons_version": icons_version(theme),
    }
