"""Ready-made styles an organiser can pick with one click, and the feels beside them.

Each style is a whole look (Ruling 329): the old six set no second colour and the same font
for headings; the last three pair two colours and two fonts. A feel sets the five shapes no style
sets but the corners, and nothing else (Rulings 4907, 4908)."""
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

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

# The five fields a feel sets, in the form's order (Ruling 4907): no new field, only their values.
FEEL_FIELDS = ("corners", "card_style", "buttons", "edge", "pattern")
# Ruling 4908 with the builder check's values (4927): bold buttons only with bold cards (Ruling 3939).
FEELS = [
    # Translators: a feel in the Appearance editor («Feel»): square corners, outlined cards, filled
    # buttons, a straight edge of the header and no pattern.
    {"key": "calm", "label": pgettext_lazy("feel", "Calm"), "corners": "square", "card_style": "outline",
     "buttons": "filled", "edge": "straight", "pattern": "none"},
    # Translators: a feel in the Appearance editor («Feel»): soft corners, cards with a soft shadow,
    # filled buttons, a curved edge of the header and a pattern of dots.
    {"key": "friendly", "label": pgettext_lazy("feel", "Friendly"), "corners": "soft", "card_style": "soft",
     "buttons": "filled", "edge": "curve", "pattern": "dots"},
    # Translators: a feel in the Appearance editor («Feel»): round corners, bold cards, bold buttons, a
    # wavy edge of the header and a pattern of confetti.
    {"key": "playful", "label": pgettext_lazy("feel", "Playful"), "corners": "round", "card_style": "bold",
     "buttons": "bold", "edge": "wave", "pattern": "confetti"},
    # Translators: a feel in the Appearance editor («Feel»): square corners, bold cards, bold buttons, a
    # slanted edge of the header and no pattern, as on a sports team's site.
    {"key": "sporty", "label": pgettext_lazy("feel", "Sporty"), "corners": "square", "card_style": "bold",
     "buttons": "bold", "edge": "slant", "pattern": "none"},
]


def feel_of(look: dict):
    """The feel whose five values ``look`` has, or None."""
    return next((feel for feel in FEELS if all(look.get(name) == feel[name] for name in FEEL_FIELDS)), None)
