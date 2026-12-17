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
# The packed formats' header sizes; both hold the file's length at byte 8 and the size it unpacks
# to (totalSfntSize) at byte 16.
HEADER_SIZES = {"font/woff": 44, "font/woff2": 48}
# A WOFF2 table directory entry's flags (Ruling 5061a): the low six bits are the table's place in
# the format's list of known tags, 63 for a tag of its own in the four bytes that follow; the top
# two its transformation. glyf and loca (places 10 and 11) are transformed unless it is 3, every
# other table unless it is 0, and a transformed table's transformLength follows its origLength.
WOFF2_OWN_TAG = 63
WOFF2_GLYF_LOCA = {10, 11}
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
    Ruling 5025) and a WOFF2 file's table directory (Ruling 5061a); FreeType; and last the letters
    (Rulings 5026, 5061c). Django's FileField has already refused an empty file."""
    if upload.size > MAX_FONT_BYTES:
        raise Refused("too_large")
    data = upload.read(MAX_FONT_BYTES + 1)
    if len(data) > MAX_FONT_BYTES:
        raise Refused("too_large")
    kind = font_type(data)
    if kind is None or not header_fits(data, kind):
        raise Refused("not_a_font")
    if kind == "font/woff2":
        check_woff2_tables(data)
    font = open_font(data)
    if font is None:
        raise Refused("not_a_font")
    missing = missing_letters(font, data)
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
    ``totalSfntSize``; the rule holds for it all the same, and ``check_woff2_tables`` measures it
    by its table directory. TrueType and OpenType files are not packed."""
    size = HEADER_SIZES.get(kind)
    if size is None:
        return True
    if len(data) < size:
        return False
    length, = struct.unpack_from(">I", data, 8)
    unpacked, = struct.unpack_from(">I", data, 16)
    return length == len(data) and unpacked <= MAX_UNPACKED_BYTES


def check_woff2_tables(data: bytes) -> None:
    """Refuses a WOFF2 file by its table directory before FreeType sees it (Ruling 5061a): FreeType
    ignores the size the header states and unpacks what the tables say, so an 872-byte file that
    says 4 MB unpacked to 29 MB. "too_large" when the font it unpacks to is over 4 MB or over what
    its header states (a header that overstates is harmless), or when the stream FreeType unpacks
    first is over 4 MB (Ruling 5062a); "not_a_font" for a damaged directory or a collection."""
    sizes = woff2_sizes(data)
    if sizes is None:
        raise Refused("not_a_font")
    unpacked, stream = sizes
    stated, = struct.unpack_from(">I", data, 16)
    if unpacked > MAX_UNPACKED_BYTES or unpacked > stated or stream > MAX_UNPACKED_BYTES:
        raise Refused("too_large")


def woff2_sizes(data: bytes) -> tuple[int, int] | None:
    """(the font, the stream) a WOFF2 file unpacks to by its table directory, which follows the
    48-byte header (Ruling 5061a): the font is 12 + 16 × tables + each table's origLength padded to
    4; the Brotli stream holds each table's transformLength if it is transformed, else its
    origLength (Ruling 5062a). None for a directory cut short or with a bad number, and for a
    collection, whose directory measures no single font (Ruling 5062b)."""
    if data[4:8] == b"ttcf":
        return None
    tables, = struct.unpack_from(">H", data, 12)
    position, unpacked, stream = 48, 12 + 16 * tables, 0
    for _table in range(tables):
        if position >= len(data):
            return None
        flags = data[position]
        place, version = flags & 0x3F, flags >> 6
        position += 1
        if place == WOFF2_OWN_TAG:
            tag = data[position:position + 4]
            if len(tag) < 4:
                return None
            position += 4
            glyf_or_loca = tag in (b"glyf", b"loca")
        else:
            glyf_or_loca = place in WOFF2_GLYF_LOCA
        transformed = version != (3 if glyf_or_loca else 0)
        original = _base128(data, position)
        if original is None:
            return None
        length, position = original
        packed = length
        if transformed:
            found = _base128(data, position)
            if found is None:
                return None
            packed, position = found
        unpacked += length + (-length) % 4
        stream += packed
    return unpacked, stream


def _base128(data: bytes, position: int) -> tuple[int, int] | None:
    """(number, position after it) of a WOFF2 UIntBase128 at ``position``: seven bits a byte, the
    high bit set on all but the last. None when it is cut short, starts with a zero byte (0x80),
    runs past 32 bits or over five bytes."""
    number = 0
    for count in range(5):
        if position >= len(data):
            return None
        byte = data[position]
        position += 1
        if (count == 0 and byte == 0x80) or number & 0xFE000000:
            return None
        number = (number << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return number, position
    return None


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
