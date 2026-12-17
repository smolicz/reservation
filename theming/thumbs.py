"""The small picture of a look on the editor's style buttons (round 69, Rulings 2502, 2504,
2521-2530, 2561, 2562): its colours from the look's palette, as custom properties, and its
shapes as classes from tables. No stored string reaches either: an unknown value is its field's
default."""
from functools import cache
from types import MappingProxyType

from theming.models import Appearance, normalise_heading
from theming.palette import BLACK, WHITE, build_palettes, button_tint, normalize_hex
from theming.presets import PRESETS
from theming.theme import DEFAULT_ACCENT, FONT_STACKS, edge_of, header_of, second_colour_of

# The corners scaled to the picture; an unknown value is soft.
RADII = {"square": "2px", "soft": "4px", "round": "8px"}
# The letters «Aa» is drawn in: the four fonts that come with the site. Standard is the
# picture's own, the system font.
FONTS = {"rounded": "thumb-rounded", "classic": "thumb-classic", "modern": "thumb-modern",
         "legible": "thumb-legible"}
# Soft cards are the picture's own.
CARDS = {"outline": "thumb-outline", "bold": "thumb-bold"}
EDGES = {"curve": "thumb-curve", "slant": "thumb-slant", "wave": "thumb-wave"}
# The bar, the picture's button, in its style (Rulings 3933, 3950f): its fill, its line and its
# offset shadow, drawn by one rule; filled is the picture's own.
BUTTONS = ("tinted", "outlined", "bold")


def look_thumb(values: dict) -> dict:
    """The picture of ``values``: a look's fields as a button's row holds them, or a ready-made
    style's seven, drawn with the defaults for the rest (soft cards, a straight edge, filled
    buttons, the light palette). ``vars`` is the ``style`` attribute, each property a ``#rrggbb``
    from the palette or a length from RADII; ``classes`` names the letters, the light header, the
    edge, the cards, the buttons, the glow and the dark palette; ``second`` whether there is a
    second colour's dot."""
    try:
        accent = normalize_hex(values.get("accent"))
    except ValueError:
        accent = DEFAULT_ACCENT  # as theme_from does
    second = second_colour_of(values.get("second_colour"))
    background = values.get("background")
    glow = background == Appearance.Background.GLOW
    # The band and its edge as the pages decide them (Rulings 1702, 4022), so a button's
    # picture and the page cannot disagree.
    shown = Appearance(header=values.get("header"), second_colour=second, edge=values.get("edge", "straight"))
    header = header_of(shown)
    light, dark = build_palettes(accent, tinted=background == Appearance.Background.TINTED,
                                 coloured_header=header != "light", second=second or None, glow=glow,
                                 second_header=header == "second")
    always_dark = values.get("dark_mode") == Appearance.DarkMode.ON
    palette = dark if always_dark else light
    # The heading letters, resolved as theme_from resolves them.
    font = values.get("font")
    heading = normalise_heading(font, values.get("heading_font"))
    letters = heading if heading in FONT_STACKS else font
    edge = edge_of(shown)
    colours = [("bg", palette.bg)]
    if glow:  # the page colour where no glow passes
        colours += [("glow-a", palette.glow_a or palette.bg), ("glow-b", palette.glow_b or palette.bg)]
    colours += [("band", palette.header), ("line", palette.edge), ("card", palette.card),
                ("text", palette.text), ("accent", palette.accent)]
    buttons = values.get("buttons")
    if buttons == Appearance.ButtonStyle.TINTED:  # the pages' own tint (Ruling 3930)
        paper = background == Appearance.Background.PAPER
        # On paper from the page's palette, whose link (the tint's fallback) is stepped for the
        # grain; the picture's other colours stay plain (Ruling 3954c).
        pages = build_palettes(accent, coloured_header=header != "light", second=second or None,
                               paper=True, second_header=header == "second")[1 if always_dark else 0] if paper else palette
        tint, _hover, _ink = button_tint(pages, WHITE if always_dark else BLACK, paper)
        colours.append(("fill", tint))
    elif buttons == Appearance.ButtonStyle.OUTLINED:  # the card through it, a line as the pages'
        colours += [("fill", palette.card), ("ring", palette.edge)]
    elif buttons == Appearance.ButtonStyle.BOLD:  # a line in the text colour, a shadow as the pages'
        colours += [("fill", palette.accent), ("ring", palette.text), ("drop", palette.edge)]
    if second:
        colours.append(("second", palette.second))
    colours.append(("radius", RADII.get(values.get("corners"), RADII["soft"])))
    classes = [
        FONTS.get(letters),
        "thumb-light" if header == "light" else None,
        EDGES.get(edge),
        CARDS.get(values.get("card_style")),
        "thumb-button" if buttons in BUTTONS else None,
        "thumb-glow" if glow else None,
        "thumb-dark" if always_dark else None,  # the dark pages' lines and shadows (Ruling 2562)
    ]
    return {
        "vars": ";".join(f"--thumb-{name}:{value}" for name, value in colours),
        "classes": " ".join(name for name in classes if name),
        "second": bool(second),
    }


@cache
def preset_thumbs() -> tuple:
    """The ready-made styles' pictures in PRESETS' order, drawn once per process and read only
    (Ruling 2561): they hold no words, so one drawing serves every language, and the styles'
    names stay lazy in PRESETS."""
    return tuple(MappingProxyType(look_thumb(preset)) for preset in PRESETS)
