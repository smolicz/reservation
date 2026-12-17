"""Round 86, the look on one sheet (Rulings 4101-4149, builder check 4121-4139).

docs/superpowers/specs/2026-12-17-the-look-on-one-sheet-design.md
"""
import pytest

from theming.models import Appearance
from theming.palette import BLACK, WHITE, button_tint
from theming.theme import DEFAULT_ACCENT, Theme, theme_from

pytestmark = pytest.mark.django_db


# ---- task 1: the theme keeps the chosen colour and names the buttons' colours (4123, 4142) ----

def test_the_theme_keeps_the_club_colour_as_chosen():
    assert Theme.__dataclass_fields__["accent_colour"].default == DEFAULT_ACCENT
    assert theme_from(Appearance()).accent_colour == "#1f6f5c"
    # Normalised as the pages read it: lower case, six digits.
    assert theme_from(Appearance(accent="#F2C400")).accent_colour == "#f2c400"
    assert theme_from(Appearance(accent="#abc")).accent_colour == "#aabbcc"
    # A row written outside save(): the default, as the palettes take it.
    assert theme_from(Appearance(accent="green")).accent_colour == DEFAULT_ACCENT


def test_the_chosen_colour_is_not_the_drawn_one():
    # Yellow: the button keeps it (ink on it), the link is made darker (4123).
    theme = theme_from(Appearance(accent="#f2c400"))
    assert theme.accent_colour == theme.light.accent == "#f2c400"
    assert theme.light.link != "#f2c400"


@pytest.mark.parametrize("background", ["plain", "glow", "paper"])
@pytest.mark.parametrize("buttons", ["filled", "tinted", "outlined", "bold"])
def test_the_buttons_colours_are_public(buttons, background):
    """Ruling 4142: round 84 left the tint, its hover and the words in a CSS string; the theme
    names them, and the string is written from them."""
    theme = theme_from(Appearance(accent="#e4572e", buttons=buttons, background=background))
    for palette, towards in ((theme.light, BLACK), (theme.dark, WHITE)):
        found = theme.button_colours(palette)
        if buttons in ("filled", "bold"):
            assert found is None
            assert theme._button_props(palette) == ""
        else:
            assert found == button_tint(palette, towards, background == "paper")
            tint, hover, ink = found
            assert theme._button_props(palette) == f"--btn-tint:{tint};--btn-hover:{hover};--btn-ink:{ink};"
