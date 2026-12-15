from theming.theme import current_theme


def theme(request):
    theme = current_theme()
    return {"theme": theme, "theme_css": theme.css}
