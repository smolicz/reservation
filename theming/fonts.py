"""The club's self-hosted fonts for the pictures the server draws (the share picture,
the home-screen icons): which file holds which characters, loaded at a weight (§8.3)."""
import ctypes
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
# An unassigned code point: an uploaded file's missing glyph where FreeType's own functions are not
# to be had (Ruling 5062d). Not NO_GLYPH, which icon fonts map (Ruling 5026); and a font may map
# this one too (Ruling 5061c).
UNASSIGNED = "\u0378"
# FT_LOAD_NO_SCALE: a glyph's outline in the font's units, neither scaled nor hinted.
FT_LOAD_NO_SCALE = 1
FT_GLYPH_FORMAT_OUTLINE = int.from_bytes(b"outl", "big")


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


def missing_letters(font: ImageFont.FreeTypeFont, data: bytes) -> list[str]:
    """The required letters an uploaded font lacks, in REQUIRED_LETTERS' order (Rulings 5026,
    5061c): a letter is there only when the font's character map gives it a glyph other than glyph
    0, that glyph's outline is not glyph 0's (Ruling 5062c), and FreeType draws it as something.
    Where FreeType's own functions are not to be had, a letter that draws as U+0378 draws counts as
    missing, as before (Ruling 5062d). Takes the font FreeType opened from the upload and its bytes,
    not a stem: ``load`` sets a weight, which a static file refuses."""
    glyphs = read_glyphs(data, REQUIRED_LETTERS)
    stand_in = _ink_or_none(font, UNASSIGNED) if glyphs is None else None
    missing = []
    for char in REQUIRED_LETTERS:
        drawn = _ink_or_none(font, char)
        if glyphs is None:
            gone = _same(drawn, stand_in)
        else:
            glyph_zero, letters = glyphs
            number, outline = letters[char]
            gone = not number or (outline is not None and outline == glyph_zero)
        if gone or drawn is None:
            missing.append(char)
    return missing


# FreeType's records as its public headers lay them out (freetype.h, ftimage.h), each up to the
# last field read here: a face's glyph slot and the slot's outline (Ruling 5062c).
class _Vector(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _Bitmap(ctypes.Structure):
    _fields_ = [("rows", ctypes.c_uint), ("width", ctypes.c_uint), ("pitch", ctypes.c_int),
                ("buffer", ctypes.c_void_p), ("num_grays", ctypes.c_ushort), ("pixel_mode", ctypes.c_ubyte),
                ("palette_mode", ctypes.c_ubyte), ("palette", ctypes.c_void_p)]


class _Outline(ctypes.Structure):
    _fields_ = [("n_contours", ctypes.c_ushort), ("n_points", ctypes.c_ushort),
                ("points", ctypes.POINTER(_Vector)), ("tags", ctypes.POINTER(ctypes.c_ubyte)),
                ("contours", ctypes.POINTER(ctypes.c_ushort)), ("flags", ctypes.c_int)]


class _GlyphSlot(ctypes.Structure):
    _fields_ = [("library", ctypes.c_void_p), ("face", ctypes.c_void_p), ("next", ctypes.c_void_p),
                ("glyph_index", ctypes.c_uint), ("generic", ctypes.c_void_p * 2), ("metrics", ctypes.c_long * 8),
                ("linearHoriAdvance", ctypes.c_long), ("linearVertAdvance", ctypes.c_long),
                ("advance", _Vector), ("format", ctypes.c_int), ("bitmap", _Bitmap),
                ("bitmap_left", ctypes.c_int), ("bitmap_top", ctypes.c_int), ("outline", _Outline)]


class _Face(ctypes.Structure):
    _fields_ = [("num_faces", ctypes.c_long), ("face_index", ctypes.c_long), ("face_flags", ctypes.c_long),
                ("style_flags", ctypes.c_long), ("num_glyphs", ctypes.c_long), ("family_name", ctypes.c_char_p),
                ("style_name", ctypes.c_char_p), ("num_fixed_sizes", ctypes.c_int),
                ("available_sizes", ctypes.c_void_p), ("num_charmaps", ctypes.c_int),
                ("charmaps", ctypes.c_void_p), ("generic", ctypes.c_void_p * 2), ("bbox", ctypes.c_long * 4),
                ("units_per_EM", ctypes.c_ushort), ("ascender", ctypes.c_short), ("descender", ctypes.c_short),
                ("height", ctypes.c_short), ("max_advance_width", ctypes.c_short),
                ("max_advance_height", ctypes.c_short), ("underline_position", ctypes.c_short),
                ("underline_thickness", ctypes.c_short), ("glyph", ctypes.POINTER(_GlyphSlot))]


@lru_cache(maxsize=1)
def _freetype() -> ctypes.CDLL | None:
    """The FreeType that Pillow draws with, its functions found through Pillow's own module, which
    links it (Ruling 5062c): Pillow names no glyph numbers and draws no glyph by its number. None
    where they are not to be had, as in a Pillow built with FreeType inside its module."""
    try:
        from PIL import _imagingft

        library = ctypes.CDLL(_imagingft.__file__)
        face = ctypes.POINTER(_Face)
        library.FT_Init_FreeType.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
        library.FT_New_Memory_Face.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_long,
                                               ctypes.POINTER(face)]
        library.FT_Get_Char_Index.argtypes = [face, ctypes.c_ulong]
        library.FT_Get_Char_Index.restype = ctypes.c_uint
        library.FT_Load_Glyph.argtypes = [face, ctypes.c_uint, ctypes.c_int32]
        library.FT_Done_FreeType.argtypes = [ctypes.c_void_p]
    except (ImportError, OSError, AttributeError):
        return None
    return library


Outline = tuple[tuple[tuple[int, int], ...], bytes, tuple[int, ...]]


def read_glyphs(data: bytes, chars: str) -> tuple[Outline | None, dict[str, tuple[int, Outline | None]]] | None:
    """Glyph 0's outline, and each character's glyph number in the font file's character map (0
    when the map leaves it out) with that glyph's outline, as FreeType reads them (Ruling 5061c).
    The map is the one FreeType chooses on opening the file, Unicode's, as for Pillow's drawing.
    None without FreeType's functions or when it cannot open the file."""
    freetype = _freetype()
    if freetype is None:
        return None
    library, face = ctypes.c_void_p(), ctypes.POINTER(_Face)()
    if freetype.FT_Init_FreeType(ctypes.byref(library)):
        return None
    try:
        if freetype.FT_New_Memory_Face(library, data, len(data), 0, ctypes.byref(face)):
            return None
        letters = {}
        for char in chars:
            number = freetype.FT_Get_Char_Index(face, ord(char))
            letters[char] = (number, _outline(freetype, face, number) if number else None)
        return _outline(freetype, face, 0), letters
    finally:
        freetype.FT_Done_FreeType(library)  # and the face with it


def _outline(freetype: ctypes.CDLL, face, number: int) -> Outline | None:
    """A glyph as drawn, directly by its number: its points in the font's units, whether each is
    on the curve or a control point of which kind, and where each contour ends (Ruling 5062c).
    None for a glyph that is no outline (a picture) or one FreeType cannot load, and when the slot
    it was loaded into is not the face's: the records' layout would not be FreeType's."""
    if freetype.FT_Load_Glyph(face, number, FT_LOAD_NO_SCALE):
        return None
    slot = face.contents.glyph.contents
    if slot.face != ctypes.addressof(face.contents) or slot.format != FT_GLYPH_FORMAT_OUTLINE:
        return None
    outline = slot.outline
    if not outline.n_points:
        return (), b"", ()
    points = tuple((point.x, point.y) for point in outline.points[:outline.n_points])
    tags = bytes(tag & 0x03 for tag in outline.tags[:outline.n_points])  # FT_CURVE_TAG: the kind of point
    return points, tags, tuple(outline.contours[:outline.n_contours])
