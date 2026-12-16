"""Ready-made styles an organiser can pick with one click."""
from django.utils.translation import gettext_lazy as _

PRESETS = [
    {"key": "forest", "label": _("Forest"), "accent": "#1f6f5c",
     "background": "plain", "font": "standard", "corners": "soft", "header": "light"},
    {"key": "lake", "label": _("Lake"), "accent": "#1d5fa8",
     "background": "plain", "font": "standard", "corners": "soft", "header": "colour"},
    {"key": "berry", "label": _("Berry"), "accent": "#a23b72",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "colour"},
    {"key": "sunshine", "label": _("Sunshine"), "accent": "#f2b705",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "light"},
    {"key": "coral", "label": _("Coral"), "accent": "#e4572e",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "light"},
    {"key": "slate", "label": _("Slate"), "accent": "#3d4a5c",
     "background": "plain", "font": "classic", "corners": "square", "header": "colour"},
]
