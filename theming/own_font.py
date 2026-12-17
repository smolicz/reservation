"""The club's own font for the headings (round 95): what counts as a font file. Checked once, when
the organiser uploads it, never while a page is served (Rulings 5024-5027, 5032)."""
import io
import struct
import unicodedata
from pathlib import PurePath

from PIL import ImageFont

from theming.fonts import GLYPH_PROBE_SIZE, missing_letters

# The file is preloaded on every members' page: the bundled latin files are 20-52 KB (Ruling 5024).
MAX_FONT_BYTES = 400 * 1024
# The most a WOFF or WOFF2 file may say it unpacks to (Ruling 5025).
MAX_UNPACKED_BYTES = 4 * 1024 * 1024
# A file's first four bytes and the type it is served as (Rulings 5004, 5024). Both TrueType
# signatures are font/ttf; a collection (ttcf) is none of these.
SIGNATURES = {
    b"wOF2": "font/woff2",
    b"wOFF": "font/woff",
    b"\x00\x01\x00\x00": "font/ttf",
    b"true": "font/ttf",
    b"OTTO": "font/otf",
}
TYPES = frozenset(SIGNATURES.values())
# The packed formats' header sizes; both hold the file's length at byte 8 and the size it unpacks
# to (totalSfntSize) at byte 16.
HEADER_SIZES = {"font/woff": 44, "font/woff2": 48}
NAME_LENGTH = 100


class Refused(Exception):
    """Why an upload is no font for the headings: ``code`` is "too_large", "not_a_font" or
    "missing_letters", with the ``missing`` letters for the last."""

    def __init__(self, code: str, missing: list[str] | None = None):
        super().__init__(code)
        self.code, self.missing = code, missing or []


def read_upload(upload) -> tuple[bytes, str, str]:
    """(bytes, type, name) of an uploaded font file, checked in Ruling 5024's order, the first
    failure the one raised as ``Refused``: its size (the upload's, then what is read, never more
    than the cap and one byte); its first four bytes; a WOFF or WOFF2 header (the inflation guard,
    Ruling 5025); FreeType; and last the letters (Ruling 5026). Django's FileField has already
    refused an empty file."""
    if upload.size > MAX_FONT_BYTES:
        raise Refused("too_large")
    data = upload.read(MAX_FONT_BYTES + 1)
    if len(data) > MAX_FONT_BYTES:
        raise Refused("too_large")
    kind = font_type(data)
    if kind is None or not header_fits(data, kind):
        raise Refused("not_a_font")
    font = open_font(data)
    if font is None:
        raise Refused("not_a_font")
    missing = missing_letters(font)
    if missing:
        raise Refused("missing_letters", missing)
    return data, kind, font_name(font, upload.name)


def font_type(data: bytes) -> str | None:
    """The type of a font file by its first four bytes, or None for anything else."""
    return SIGNATURES.get(data[:4])


def header_fits(data: bytes, kind: str) -> bool:
    """Whether a WOFF or WOFF2 file's header is the file's and promises at most 4 MB unpacked
    (Ruling 5025): its ``length`` the file's size and its ``totalSfntSize`` at most 4 MB. FreeType
    does not limit how far a WOFF file's zlib tables inflate (a 311 KB file to 100 MB), but it
    refuses tables that unpack to more than ``totalSfntSize``: checked before FreeType sees the
    file, this caps what one upload can make a worker allocate. FreeType ignores a WOFF2 file's
    ``totalSfntSize``; the rule holds for it all the same. TrueType and OpenType files are not
    packed."""
    size = HEADER_SIZES.get(kind)
    if size is None:
        return True
    if len(data) < size:
        return False
    length, = struct.unpack_from(">I", data, 8)
    unpacked, = struct.unpack_from(">I", data, 16)
    return length == len(data) and unpacked <= MAX_UNPACKED_BYTES


def open_font(data: bytes) -> ImageFont.FreeTypeFont | None:
    """The file as FreeType reads it, or None when FreeType refuses it (Ruling 5024)."""
    try:
        return ImageFont.truetype(io.BytesIO(data), GLYPH_PROBE_SIZE)
    except (OSError, ValueError):
        return None


def clean_name(text: str) -> str:
    """A name to show (Ruling 5027): no character of a category C (controls, bidi and other
    format characters), runs of white space one space, at most 100 characters."""
    kept = "".join(char for char in text if not unicodedata.category(char).startswith("C"))
    return " ".join(kept.split())[:NAME_LENGTH].rstrip()


def font_name(font: ImageFont.FreeTypeFont, file_name: str) -> str:
    """The family name FreeType reports, cleaned (Ruling 5027). FreeType gives it in ASCII, each
    other character as «?» (Ruling 5060b): such a name, or none, gives way to the upload's file
    name without its extension, cleaned the same way, if that leaves a name. For the editor and the
    sheet only, autoescaped there, never for CSS: the pages always name the family "Club headings"."""
    family = clean_name(font.getname()[0] or "")
    stem = clean_name(PurePath(file_name or "").stem)
    if not family or ("?" in family and stem):
        return stem
    return family
