"""Ready-made styles an organiser can pick with one click.

Each style is a whole look (Ruling 329): the old six set no second colour and the same font
for headings; the last three pair two colours and two fonts."""
from django.utils.translation import gettext_lazy as _

PRESETS = [
    {"key": "forest", "label": _("Forest"), "accent": "#1f6f5c", "second_colour": "",
     "background": "plain", "font": "standard", "heading_font": "same", "corners": "soft",
     "header": "light"},
    {"key": "lake", "label": _("Lake"), "accent": "#1d5fa8", "second_colour": "",
     "background": "plain", "font": "modern", "heading_font": "same", "corners": "soft",
     "header": "colour"},
    {"key": "berry", "label": _("Berry"), "accent": "#a23b72", "second_colour": "",
     "background": "tinted", "font": "rounded", "heading_font": "same", "corners": "round",
     "header": "colour"},
    {"key": "sunshine", "label": _("Sunshine"), "accent": "#f2b705", "second_colour": "",
     "background": "tinted", "font": "rounded", "heading_font": "same", "corners": "round",
     "header": "light"},
    {"key": "coral", "label": _("Coral"), "accent": "#e4572e", "second_colour": "",
     "background": "tinted", "font": "rounded", "heading_font": "same", "corners": "round",
     "header": "light"},
    {"key": "slate", "label": _("Slate"), "accent": "#3d4a5c", "second_colour": "",
     "background": "plain", "font": "classic", "heading_font": "same", "corners": "square",
     "header": "colour"},
    {"key": "alpine", "label": _("Alpine"), "accent": "#1f4e8c", "second_colour": "#d52b1e",
     "background": "plain", "font": "modern", "heading_font": "classic", "corners": "soft",
     "header": "colour"},
    {"key": "meadow", "label": _("Meadow"), "accent": "#2e7d32", "second_colour": "#f4a300",
     "background": "tinted", "font": "standard", "heading_font": "rounded", "corners": "round",
     "header": "light"},
    {"key": "harbour", "label": _("Harbour"), "accent": "#0e6f7c", "second_colour": "#e4572e",
     "background": "plain", "font": "classic", "heading_font": "modern", "corners": "square",
     "header": "colour"},
]
