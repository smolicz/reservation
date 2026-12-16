"""The club's self-hosted fonts for the pictures the server draws (the share picture,
the home-screen icons): which file holds which characters, loaded at a weight (§8.3)."""
import unicodedata
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

from theming.theme import FONT_FACES, FONT_SUBSETS

FONT_DIR = Path(__file__).resolve().parent / "static" / "theming" / "fonts"
# "Standard" is each device's own letters, which the server does not have.
STANDARD_STEM = FONT_FACES["modern"][1]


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


@lru_cache(maxsize=256)
def load(stem: str, subset: str, size: int, weight: int) -> ImageFont.FreeTypeFont:
    """One subset file at one size and weight. The files are variable fonts whose
    default is their lightest weight, so the weight is always set."""
    font = ImageFont.truetype(str(FONT_DIR / f"{stem}-{subset}-wght-normal.woff2"), size)
    font.set_variation_by_axes([weight])
    return font
