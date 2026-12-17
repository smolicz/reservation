"""The club's self-hosted fonts for the pictures the server draws (the share picture,
the home-screen icons): which file holds which characters, loaded at a weight (§8.3)."""
import string
import unicodedata
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from theming.theme import FONT_FACES, FONT_SUBSETS

FONT_DIR = Path(__file__).resolve().parent / "static" / "theming" / "fonts"
# "Standard" is each device's own letters, which the server does not have.
STANDARD_STEM = FONT_FACES["modern"][1]
# A private-use character: no file here has it, so it draws the file's missing-glyph box.
NO_GLYPH = "\ue000"
GLYPH_PROBE_SIZE = 64
# The letters a club's own heading font must draw (Ruling 5026). Anything else it lacks, «» or a
# dash, the browser draws in the next family of the heading stack, the text font.
REQUIRED_LETTERS = string.ascii_uppercase + string.ascii_lowercase + "ÄÖÜäöü" + string.digits
# An unassigned code point, so no font maps it: it draws an uploaded file's missing glyph. Not
# NO_GLYPH, which icon fonts map (Ruling 5026).
UNASSIGNED = "\u0378"


def stem_for(font_key: str) -> str:
    """The file stem of a font choice; Figtree for standard and for unknown keys."""
    face = FONT_FACES.get(font_key)
    return face[1] if face else STANDARD_STEM


def _parse_ranges(ranges: str) -> tuple[tuple[int, int], ...]:
    parts = []
    for part in ranges.split(","):
        low, _dash, high = part.strip().removeprefix("U+").partition("-")
        parts.append((int(low, 16), int(high or low, 16)))
    return tuple(parts)


SUBSET_RANGES = tuple((subset, _parse_ranges(ranges)) for subset, ranges in FONT_SUBSETS)


def subset_of(char: str) -> str | None:
    """The subset file whose range holds the character (latin first); None if neither has it."""
    code = ord(char)
    for subset, ranges in SUBSET_RANGES:
        if any(low <= code <= high for low, high in ranges):
            return subset
    return None


def font_runs(text: str) -> list[tuple[str, str]]:
    """``[(subset, run), ...]``: each character goes to the file whose range holds it;
    a combining mark stays with the character before it. Expects clean text."""
    runs: list[tuple[str, str]] = []
    for char in text:
        if runs and unicodedata.category(char) == "Mn":
            subset = runs[-1][0]
        else:
            subset = subset_of(char) or SUBSET_RANGES[0][0]
        if runs and runs[-1][0] == subset:
            runs[-1] = (subset, runs[-1][1] + char)
        else:
            runs.append((subset, char))
    return runs


# The FreeTypeFont objects cached below are shared across threads. That is safe today
# because Pillow's FreeType calls hold the GIL, so two threads never use one face at once.
# Callers that draw on free-threaded Python (no GIL) must lock around their drawing, as the
# link card does with its one lock around its draw.
@lru_cache(maxsize=256)
def load(stem: str, subset: str, size: int, weight: int) -> ImageFont.FreeTypeFont:
    """One subset file at one size and weight. The files are variable fonts whose
    default is their lightest weight, so the weight is always set."""
    font = ImageFont.truetype(str(FONT_DIR / f"{stem}-{subset}-wght-normal.woff2"), size)
    font.set_variation_by_axes([weight])
    return font


def ink_mask(font: ImageFont.FreeTypeFont, text: str) -> Image.Image | None:
    """The text as an "L" mask cut to its ink (the drawn pixels, not the line box);
    None if it draws nothing."""
    left, top, right, bottom = font.getbbox(text)
    margin = 2
    mask = Image.new("L", (right - left + 2 * margin, bottom - top + 2 * margin), 0)
    ImageDraw.Draw(mask).text((margin - left, margin - top), text, font=font, fill=255)
    box = mask.getbbox()
    return mask.crop(box) if box else None


def _same(first: Image.Image | None, second: Image.Image | None) -> bool:
    if first is None or second is None:
        return first is second
    return first.size == second.size and first.tobytes() == second.tobytes()


@lru_cache(maxsize=4096)
def has_glyph(stem: str, char: str) -> bool:
    """Whether the file for this character draws it (Ruling 162). The ranges are wider
    than the files: inside them, "‐", "‼" or "Ƈ" would draw the missing-glyph box."""
    subset = subset_of(char)
    if subset is None:
        return False
    font = load(stem, subset, GLYPH_PROBE_SIZE, 400)
    try:
        drawn = ink_mask(font, char)
    except RuntimeError:  # the layout engine refuses a few characters (U+2029 in one file)
        return False
    return not _same(drawn, ink_mask(font, NO_GLYPH))


def _ink_or_none(font: ImageFont.FreeTypeFont, char: str) -> Image.Image | None:
    """``ink_mask``, or None for a character the file cannot draw at all."""
    try:
        return ink_mask(font, char)
    except (OSError, RuntimeError, ValueError):  # a broken glyph, or one the layout engine refuses
        return None


def missing_letters(font: ImageFont.FreeTypeFont) -> list[str]:
    """The required letters an uploaded font does not draw, in REQUIRED_LETTERS' order (Ruling
    5026): those it draws as its missing glyph, and those it draws as nothing at all. Takes a font
    FreeType opened from the upload, not a stem: ``load`` sets a weight, which a static file
    refuses."""
    missing_glyph = _ink_or_none(font, UNASSIGNED)
    missing = []
    for char in REQUIRED_LETTERS:
        drawn = _ink_or_none(font, char)
        if drawn is None or _same(drawn, missing_glyph):
            missing.append(char)
    return missing
