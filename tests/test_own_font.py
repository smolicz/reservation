"""Round 95, a font of your own: the organiser uploads one font file for the headings (Rulings
5001-5012; the builder check's 5021-5039 bind over them, the main session's 5040-5043 over both).

docs/superpowers/specs/2026-12-17-a-font-of-your-own-design.md
"""
import io
import re
import string

import pytest
from PIL import ImageFont

from tests.fontfile import make_ttf, woff

pytestmark = pytest.mark.django_db
# The letters every uploaded font must draw (Ruling 5026), and a few more the files carry.
REQUIRED = string.ascii_uppercase + string.ascii_lowercase + "ÄÖÜäöü" + string.digits
ALL = REQUIRED + " «»–—’?!&ÉéÈèÀàÇç"


# --- the fixtures (Ruling 5039) ---------------------------------------------------------------

@pytest.mark.parametrize("signature", [b"\x00\x01\x00\x00", b"true"])
def test_a_generated_truetype_file_and_its_woff_open_in_freetype(signature):
    ttf = make_ttf(ALL, family="Probe Sans", signature=signature)
    assert ttf[:4] == signature
    for data in (ttf, woff(ttf)):
        font = ImageFont.truetype(io.BytesIO(data), 64)
        assert font.getname() == ("Probe Sans", "Regular")
        assert font.getbbox("Ä")[2] > 0
    assert woff(ttf)[:4] == b"wOFF" and len(woff(ttf)) < len(ttf)


def test_a_wide_font_draws_wider():
    narrow = ImageFont.truetype(io.BytesIO(make_ttf(ALL)), 100)
    wide = ImageFont.truetype(io.BytesIO(make_ttf(ALL, advance=1400)), 100)
    assert (narrow.getlength("Aa"), wide.getlength("Aa")) == (120, 280)


# --- stored like the logo (Rulings 5022, 5004) ------------------------------------------------

import importlib  # noqa: E402
import struct  # noqa: E402
from pathlib import Path  # noqa: E402

from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402
from django.db import models  # noqa: E402
from django.utils import translation  # noqa: E402

from tests.fontfile import with_header  # noqa: E402
from theming import own_font  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402
from theming.models import BLOB_FIELDS, Appearance  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "theming/static/theming/fonts"
WOFF2 = (FONTS / "figtree-latin-wght-normal.woff2").read_bytes()
TTF = make_ttf(ALL, family="Probe Sans")
WIDE = make_ttf(ALL, advance=1400, family="Probe Wide")
NO_UMLAUTS = make_ttf(ALL.translate({ord(char): None for char in "ÄÖÜäöü"}))
FONT_FIELDS = ("heading_font_file", "heading_font_type", "heading_font_name")
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
TOO_LARGE = "The font can be at most 400 KB. A WOFF2 file of the same font is usually much smaller."
NOT_A_FONT = "Please choose a font file: WOFF2, WOFF, TTF or OTF."


def test_three_fields_follow_the_logos_height_and_none_is_editable():
    names = [field.name for field in Appearance._meta.concrete_fields]
    start = names.index("logo_height") + 1
    assert names[start:start + 4] == [*FONT_FIELDS, "cover_large"]
    data, kind, name = (Appearance._meta.get_field(field) for field in FONT_FIELDS)
    assert isinstance(data, models.BinaryField) and data.null and not data.editable
    assert isinstance(kind, models.CharField) and (kind.max_length, kind.blank, kind.editable) == (20, True, False)
    assert isinstance(name, models.CharField) and (name.max_length, name.blank, name.editable) == (100, True, False)
    appearance = Appearance.load()
    assert (appearance.heading_font_type, appearance.heading_font_name) == ("", "")


def test_own_is_the_last_heading_font():
    assert Appearance.HeadingFont.values == ["same", *Appearance.Font.values, "own"]
    assert Appearance.HeadingFont.OWN == "own"
    with translation.override("en"):
        assert Appearance.HeadingFont.OWN.label == "Your own font"
    field = Appearance._meta.get_field("heading_font")
    assert len("own") <= field.max_length and field.choices[-1][0] == "own"


def test_the_font_bytes_are_a_blob_no_page_reads():
    assert BLOB_FIELDS == ("logo", "cover_large", "cover_small", "heading_font_file")
    appearance = Appearance.load()
    appearance.heading_font_file, appearance.heading_font_type = TTF, "font/ttf"
    appearance.save()
    cached = Appearance.load()
    assert "heading_font_file" in cached.get_deferred_fields()
    assert "heading_font_file" not in cached.__dict__  # the cache never holds the bytes
    assert cached.heading_font_type == "font/ttf"


def test_saving_the_cached_appearance_keeps_the_file():
    appearance = Appearance.load()
    appearance.heading_font_file, appearance.heading_font_type = TTF, "font/ttf"
    appearance.save()
    cached = Appearance.load()
    cached.club_name = "Sonnenberg"
    cached.save()
    assert bytes(Appearance.objects.get().heading_font_file) == TTF


def test_the_migration_adds_the_three_fields_and_offers_own():
    migration = importlib.import_module("theming.migrations.0036_heading_font_file").Migration
    assert migration.dependencies == [("theming", "0035_heading_style")]
    operations = [(type(op).__name__, op.model_name, op.name) for op in migration.operations]
    assert operations == [("AlterField", "appearance", "heading_font"),
                          *(("AddField", "appearance", name) for name in FONT_FIELDS)]
    altered = migration.operations[0].field
    assert [value for value, _label in altered.choices] == Appearance.HeadingFont.values
    field = Appearance._meta.get_field("heading_font")
    with translation.override("en"):
        assert (altered.verbose_name, altered.help_text) == (str(field.verbose_name), str(field.help_text))


# --- what counts as a font file (Rulings 5024-5027) --------------------------------------------

def font_upload(data, name="club.ttf"):
    return SimpleUploadedFile(name, data, content_type="application/octet-stream")


def checked(data, name="club.ttf"):
    """The upload field's cleaned value, or its errors."""
    form = AppearanceForm(files={"heading_font_upload": font_upload(data, name)})
    form.is_valid()
    if "heading_font_upload" in form.errors:
        return form.errors["heading_font_upload"]
    return form.cleaned_data["heading_font_upload"]


@pytest.fixture
def no_freetype(monkeypatch):
    """FreeType must not see the file: a check before it refuses it."""
    def refuse(*args, **kwargs):
        raise AssertionError("FreeType was asked to open the file")

    monkeypatch.setattr(own_font.ImageFont, "truetype", refuse)


@pytest.mark.parametrize("data, kind", [
    (WOFF2, "font/woff2"),
    (woff(TTF), "font/woff"),
    (TTF, "font/ttf"),
    (make_ttf(ALL, family="Probe Sans", signature=b"true"), "font/ttf"),
], ids=["woff2", "woff", "ttf", "ttf-true"])
def test_each_format_is_accepted_with_its_type_and_name(data, kind):
    stored, stored_kind, name = checked(data)
    assert (stored, stored_kind) == (data, kind)
    assert name == ("Figtree Light" if kind == "font/woff2" else "Probe Sans")  # a variable font's default (5027)


def test_otf_is_known_by_its_signature(monkeypatch):
    real = ImageFont.truetype
    opened = []
    monkeypatch.setattr(own_font.ImageFont, "truetype",
                        lambda file, size: opened.append(file.read()) or real(io.BytesIO(TTF), size))
    otf = b"OTTO" + TTF[4:]
    assert checked(otf, "club.otf") == (otf, "font/otf", "Probe Sans")
    assert opened == [otf]


def test_an_empty_file_is_refused_by_django():
    with translation.override("en"):
        assert checked(b"") == ["The submitted file is empty."]


def test_the_cap_is_400_kb():
    assert own_font.MAX_FONT_BYTES == 400 * 1024
    with translation.override("en"):
        assert checked(TTF + bytes(400 * 1024 + 1 - len(TTF))) == [TOO_LARGE]
    stored, kind, _name = checked(TTF + bytes(400 * 1024 - len(TTF)))  # a TrueType file may end in padding
    assert (len(stored), kind) == (400 * 1024, "font/ttf")


def test_only_the_cap_and_one_byte_are_read(no_freetype):
    """A file whose size says less than it holds is still read only to the cap and one byte."""
    sizes = []

    class Counted(io.BytesIO):
        def read(self, size=-1):
            sizes.append(size)
            return super().read(size)

    upload = font_upload(b"")
    upload.file, upload.size = Counted(b"wOF2" + bytes(500 * 1024)), 1000
    form = AppearanceForm(files={"heading_font_upload": upload})
    with translation.override("en"):
        assert form.errors["heading_font_upload"] == [TOO_LARGE]
    assert sizes == [400 * 1024 + 1]


def test_the_size_is_checked_before_the_signature(no_freetype):
    with translation.override("en"):
        assert checked(b"<svg onload=alert(1)>" + bytes(400 * 1024)) == [TOO_LARGE]


def png():
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(buffer, "PNG")
    return buffer.getvalue()


@pytest.mark.parametrize("data", [
    png(),
    b"ttcf" + TTF[4:],  # a collection
    b"<svg onload=alert(1)>",
    b"wOF",
    b"\x00\x01\x00",
], ids=["png", "collection", "svg", "short-woff", "short-ttf"])
def test_anything_else_is_not_a_font_and_freetype_never_sees_it(no_freetype, data):
    with translation.override("en"):
        assert checked(data, "club.woff2") == [NOT_A_FONT]


@pytest.mark.parametrize("data", [
    WOFF2[:len(WOFF2) // 2],  # its header's length is no longer the file's
    with_header(woff(TTF), length=len(woff(TTF)) + 4),
    with_header(WOFF2, length=len(WOFF2) - 1),
    woff(TTF)[:43],  # shorter than a WOFF header
    WOFF2[:47],
], ids=["woff2-cut", "woff-longer", "woff2-shorter", "woff-header-cut", "woff2-header-cut"])
def test_a_woff_header_that_lies_about_the_length_is_refused_before_freetype(no_freetype, data):
    with translation.override("en"):
        assert checked(data, "club.woff") == [NOT_A_FONT]


def test_the_inflation_guard_refuses_more_than_4_mb_unpacked_before_freetype(no_freetype):
    """Ruling 5025: FreeType does not limit how far a WOFF file's zlib tables inflate. Here one
    extra table of 5 MB of zeros packs into a few kilobytes, and the header says so honestly."""
    bomb = woff(TTF, extra={b"ZZZZ": bytes(5 * 1024 * 1024)})
    assert len(bomb) < 20 * 1024
    assert struct.unpack(">I", bomb[16:20])[0] > 4 * 1024 * 1024
    with translation.override("en"):
        assert checked(bomb, "club.woff") == [NOT_A_FONT]


def test_without_the_guard_freetype_would_take_that_file():
    bomb = woff(TTF, extra={b"ZZZZ": bytes(5 * 1024 * 1024)})
    assert ImageFont.truetype(io.BytesIO(bomb), 64).getname() == ("Probe Sans", "Regular")


def test_the_guard_lets_4_mb_through():
    fits = woff(TTF, extra={b"ZZZZ": bytes(4 * 1024 * 1024 - 12 - 16 * 11 - 8 * 1024)})
    assert struct.unpack(">I", fits[16:20])[0] <= 4 * 1024 * 1024
    assert checked(fits, "club.woff")[1] == "font/woff"


def test_the_same_rule_holds_for_woff2(no_freetype):
    """FreeType ignores a WOFF2 file's totalSfntSize (it caps its own output); the header rule
    applies all the same."""
    with translation.override("en"):
        assert checked(with_header(WOFF2, total_sfnt=4 * 1024 * 1024 + 1), "club.woff2") == [NOT_A_FONT]


# --- a WOFF2 file is measured by its table directory (Ruling 5061a) ------------------------------

# Made with the review's script (node's Brotli) from TTF and one more table of 29 MB of zeros: 884
# bytes whose header says 4,000,000. FreeType ignores that number and unpacks the whole file.
WOFF2_BOMB = (ROOT / "tests/fixtures/woff2-says-4-mb-unpacks-29.woff2").read_bytes()


def base128(value: int) -> bytes:
    """A number as WOFF2's UIntBase128: seven bits a byte, the high bit set on all but the last."""
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.insert(0, 0x80 | (value & 0x7F))
        value >>= 7
    return bytes(out)


def woff2_file(directory: bytes, tables: int, stream: bytes = b"", stated: int = 1024,
               flavor: bytes = b"\x00\x01\x00\x00") -> bytes:
    """A WOFF2 file of a 48-byte header (its length the file's), the given table directory and
    stream: enough for the checks before FreeType."""
    length = 48 + len(directory) + len(stream)
    header = struct.pack(">4s4sIHHIIHHIIIII", b"wOF2", flavor, length, tables, 0, stated, len(stream), 1, 0,
                         0, 0, 0, 0, 0)
    return header + directory + stream


def stated_size(data: bytes) -> int:
    return struct.unpack(">I", data[16:20])[0]


def test_the_bomb_says_4_mb_and_freetype_would_take_it():
    assert len(WOFF2_BOMB) < 1024 and stated_size(WOFF2_BOMB) == 4_000_000
    assert ImageFont.truetype(io.BytesIO(WOFF2_BOMB), 64).getname() == ("Probe Sans", "Regular")


def test_a_woff2_file_that_unpacks_to_more_than_4_mb_is_too_big_before_freetype(no_freetype):
    """Ruling 5061a: 12 + 16 × 11 tables + each table's origLength padded to 4; and the stream as
    FreeType unpacks it, the same tables unpadded."""
    padded = len(TTF) - 12 - 16 * 10  # TTF's ten tables, each padded to 4
    assert own_font.woff2_sizes(WOFF2_BOMB) == (12 + 16 * 11 + padded + 29 * 1024 * 1024, 30_413_650)
    with translation.override("en"):
        assert checked(WOFF2_BOMB, "club.woff2") == [TOO_LARGE]


@pytest.mark.parametrize("path", sorted(FONTS.glob("*.woff2")), ids=lambda path: path.stem)
def test_the_bundled_files_unpack_to_what_their_headers_say(path):
    """Their glyf and loca are transformed, so each of those has a transformLength too."""
    data = path.read_bytes()
    unpacked, stream = own_font.woff2_sizes(data)
    assert unpacked == stated_size(data) and stream < unpacked


def test_a_header_that_understates_is_too_big_before_freetype(no_freetype):
    with translation.override("en"):
        assert checked(with_header(WOFF2, total_sfnt=stated_size(WOFF2) - 1), "club.woff2") == [TOO_LARGE]


def test_a_header_that_overstates_is_harmless():
    assert checked(with_header(WOFF2, total_sfnt=stated_size(WOFF2) + 4096), "club.woff2")[1] == "font/woff2"


@pytest.mark.parametrize("directory", [
    b"\x00" + base128(5 * 1024 * 1024),  # one table of 5 MB
    b"\x0a" + base128(1000) + base128(5 * 1024 * 1024),  # a transformed glyf: 1,000 bytes from 5 MB packed
    b"\x00" + b"\x8f\xff\xff\xff\x7f",  # the largest number five bytes hold, 4 GB
], ids=["table", "transformed", "five-bytes"])
def test_a_directory_that_promises_more_than_4_mb_is_too_big_before_freetype(no_freetype, directory):
    """FreeType unpacks the stream first, each table's transformLength or else its origLength
    (Ruling 5062a)."""
    with translation.override("en"):
        assert checked(woff2_file(directory, 1, stated=4 * 1024 * 1024), "club.woff2") == [TOO_LARGE]


@pytest.mark.parametrize("directory, tables", [
    (b"\x00" + base128(1000), 2),  # cut short: a table missing
    (b"\x00", 1),  # cut short: its origLength missing
    (b"\x00\x85", 1),  # cut short inside its origLength
    (b"\x0a" + base128(1000), 1),  # a transformed glyf without its transformLength
    (b"\x3fzz", 1),  # a tag of its own cut short
    (b"\x00\x80\x01", 1),  # a leading zero byte
    (b"\x00" + b"\x81" * 5 + b"\x01", 1),  # over five bytes
    (b"\x00\x90\x80\x80\x80\x00", 1),  # past 32 bits
], ids=["table-missing", "length-missing", "length-cut", "transform-missing", "tag-cut", "leading-zero",
        "six-bytes", "past-32-bits"])
def test_a_damaged_directory_is_not_a_font_before_freetype(no_freetype, directory, tables):
    with translation.override("en"):
        assert checked(woff2_file(directory, tables), "club.woff2") == [NOT_A_FONT]


def test_a_woff2_collection_is_not_a_font_before_freetype(no_freetype):
    """Its directory measures no single font (Ruling 5062b), and collections are refused (5024)."""
    with translation.override("en"):
        assert checked(woff2_file(b"\x00" + base128(1000), 1, bytes(64), flavor=b"ttcf"), "club.woff2") == [NOT_A_FONT]


def directory_end(data: bytes) -> int:
    """Where a WOFF2 file's table directory ends: tables, a tag of its own, origLength and, for a
    transformed table, transformLength."""
    position = 48
    for _table in range(struct.unpack(">H", data[12:14])[0]):
        flags = data[position]
        position += 1 + (4 if flags & 0x3F == 0x3F else 0)
        glyf_or_loca = flags & 0x3F in (10, 11)
        transformed = (flags >> 6) != (3 if glyf_or_loca else 0)
        for _number in range(2 if transformed else 1):
            while data[position] & 0x80:
                position += 1
            position += 1
    return position


def mended(data: bytes) -> bytes:
    """A WOFF or WOFF2 file's header with its length the file's again, so the header's check lets it on."""
    return with_header(data, length=len(data)) if data[:4] in (b"wOFF", b"wOF2") else data


@pytest.mark.parametrize("data", [WOFF2, WOFF2_BOMB], ids=["figtree", "bomb"])
def test_every_cut_inside_a_woff2_directory_is_not_a_font_before_freetype(no_freetype, data):
    end = directory_end(data)
    assert end - 48 > 30
    with translation.override("en"):
        for cut in range(49, end):
            assert checked(mended(data[:cut]), "club.woff2") == [NOT_A_FONT], cut


def damaged_files():
    """(name, bytes): a TrueType, a WOFF and two WOFF2 files cut short or with bytes changed (after
    the signature, the length mended), the same seed every time; and every byte of each WOFF2
    file's table directory set to each of five values."""
    from random import Random

    random = Random(5061)
    bases = {"ttf": TTF, "woff": woff(TTF), "woff2": WOFF2, "bomb": WOFF2_BOMB}
    for name, base in bases.items():
        for index in range(60):
            if index % 3 == 0:
                yield name, mended(base[:random.randint(5, len(base) - 1)])
                continue
            changed = bytearray(base)
            for _change in range(random.randint(1, 12)):
                changed[random.randint(4, len(changed) - 1)] = random.randint(0, 255)
            yield name, mended(bytes(changed))
    for name in ("woff2", "bomb"):
        base = bases[name]
        for position in range(48, directory_end(base)):
            for value in (0x00, 0x3F, 0x7F, 0x80, 0xFF):
                changed = bytearray(base)
                changed[position] = value
                yield name, bytes(changed)


def test_a_damaged_file_is_refused_never_an_error():
    """Only Refused, never another exception (the review swept 1,200 such files), and nothing made
    from the bomb is taken: any directory FreeType would follow unpacks its 29 MB."""
    outcomes = {}
    for name, data in damaged_files():
        try:
            own_font.read_upload(font_upload(data))
            outcome = "taken"
        except own_font.Refused as refused:
            outcome = refused.code
        outcomes.setdefault(name, set()).add(outcome)
    assert outcomes["bomb"] <= {"not_a_font", "too_large"}
    assert {"not_a_font", "too_large"} <= outcomes["woff2"] and outcomes.keys() == {"ttf", "woff", "woff2", "bomb"}


@pytest.mark.parametrize("data", [
    WOFF2[:200] + bytes(len(WOFF2) - 200),  # its tables zeroed, the header as it was
    b"OTTO" + bytes(2000),
    b"\x00\x01\x00\x00" + bytes(2000),
    b"true" + TTF[4:40],
], ids=["woff2-zeroed", "otf-zeros", "ttf-zeros", "ttf-cut"])
def test_a_file_freetype_refuses_is_not_a_font(data):
    with translation.override("en"):
        assert checked(data) == [NOT_A_FONT]


def test_the_letters_are_checked_last(monkeypatch):
    monkeypatch.setattr(own_font, "missing_letters", lambda *args: pytest.fail("the letters were checked"))
    with translation.override("en"):
        assert checked(b"OTTO" + bytes(2000)) == [NOT_A_FONT]


def test_a_font_without_umlauts_names_them():
    with translation.override("en"):
        assert checked(NO_UMLAUTS) == ["This font is missing these characters: Ä Ö Ü ä ö ü"]


def test_at_most_ten_missing_characters_are_named():
    digits_only = make_ttf(string.digits + "«»")
    with translation.override("en"):
        assert checked(digits_only) == ["This font is missing these characters: A B C D E F G H I J …"]


def test_a_font_that_maps_the_private_use_area_is_still_checked():
    """Icon fonts map U+E000, which the bundled files' probe uses for the missing glyph (5026)."""
    icons = make_ttf(string.digits + "\ue000\ue001")
    with translation.override("en"):
        [message] = checked(icons)
    assert message.startswith("This font is missing these characters: A B C")


def test_the_draft_letters_are_not_required():
    """«», dashes, the apostrophe and the French letters fall back per character (Ruling 5026)."""
    assert checked(make_ttf(REQUIRED))[1] == "font/ttf"


def lacks(data: bytes) -> list[str]:
    """The required letters the font file lacks, as the upload's check finds them."""
    from theming.fonts import missing_letters

    return missing_letters(ImageFont.truetype(io.BytesIO(data), 64), data)


@pytest.mark.parametrize("stem", ["figtree", "literata", "nunito", "atkinson-hyperlegible-next"])
def test_the_bundled_latin_files_have_every_letter(stem):
    assert lacks((FONTS / f"{stem}-latin-wght-normal.woff2").read_bytes()) == []


def test_the_latin_ext_files_lack_the_letters():
    missing = lacks((FONTS / "figtree-latin-ext-wght-normal.woff2").read_bytes())
    assert {"B", "z", "ä", "0"} <= set(missing)


# --- the letters check asks the font's own map (Ruling 5061c) --------------------------------------

from theming import fonts  # noqa: E402


def test_a_font_that_maps_u0378_is_still_checked():
    """The check compared each letter's drawing with U+0378's; this font maps U+0378 to a box of
    its own, and every letter drew the missing glyph, unlike that box."""
    with translation.override("en"):
        assert checked(make_ttf(string.digits + "\u0378")) == [
            "This font is missing these characters: A B C D E F G H I J …"]


def test_a_letter_mapped_to_a_copy_of_the_missing_glyph_is_missing():
    """Mapped, each to a glyph of its own, but drawn as glyph 0 is. FreeType's auto-hinter draws
    such a copy at 64 px a pixel wider than glyph 0, so it is the outlines that are compared."""
    copies = make_ttf(ALL + "\u0378", notdef_like="ÄÖÜäöü")
    with translation.override("en"):
        assert checked(copies) == ["This font is missing these characters: Ä Ö Ü ä ö ü"]


def test_glyph_0_is_drawn_directly_not_through_a_code_point():
    """A copy of the missing glyph is refused whatever code points the font maps besides: glyph 0
    is read by its number, never through a code point a font might map (Ruling 5062c)."""
    unassigned = "\u0378\u0379\u0380\u0381\u0382\u0383\u038b\u038d\u03a2"
    assert lacks(make_ttf(REQUIRED + unassigned, notdef_like="Äz")) == ["z", "Ä"]


def test_the_map_and_the_outlines_are_freetypes():
    """Glyph 1 onwards in the characters' order, 0 for a character the map leaves out; each outline
    in the font's units as make_ttf draws it: glyph 0 two boxes, every other glyph one, a little
    taller than the one before."""
    glyph_zero, glyphs = fonts.read_glyphs(make_ttf("0A\u0378", notdef_like="\u0378"), "0AB\u0378")
    box = lambda x0, y0, x1, y1: ((x0, y0), (x0, y1), (x1, y1), (x1, y0))  # noqa: E731
    assert glyph_zero == (box(50, 0, 550, 700) + box(100, 50, 500, 650), bytes([1] * 8), (3, 7))
    assert glyphs == {"0": (1, (box(50, 0, 550, 300), bytes([1] * 4), (3,))),
                      "A": (2, (box(50, 0, 550, 310), bytes([1] * 4), (3,))),
                      "B": (0, None), "\u0378": (3, glyph_zero)}


def test_the_bundled_files_map_every_letter_to_a_glyph_of_its_own():
    """A variable TrueType font with transformed tables: the map is read through WOFF2."""
    glyph_zero, glyphs = fonts.read_glyphs(WOFF2, REQUIRED + "\u0378")
    assert glyphs["\u0378"] == (0, None) and all(glyphs[char][0] and glyphs[char][1] for char in REQUIRED)
    assert len({glyphs[char][1] for char in REQUIRED}) == len(REQUIRED) and glyph_zero not in {
        glyphs[char][1] for char in REQUIRED}


def test_without_freetypes_functions_the_drawing_alone_decides(monkeypatch):
    """Ruling 5062d: where Pillow's FreeType is not to be had (built into Pillow's module), the
    check is the one before, against U+0378's drawing."""
    monkeypatch.setattr(fonts, "_freetype", lambda: None)
    assert fonts.read_glyphs(TTF, "A") is None
    assert lacks(NO_UMLAUTS) == list("ÄÖÜäöü") and lacks(TTF) == []


def test_freetype_is_found_through_pillows_module():
    assert fonts._freetype() is not None


@pytest.mark.parametrize("family, name", [
    ("Club\x7f Sans", "Club Sans"),  # the one control character FreeType passes on
    ("  Two   Words ", "Two Words"),
    ("x" * 120, "x" * 100),
])
def test_the_name_is_freetypes_family_cleaned(family, name):
    assert checked(make_ttf(ALL, family=family))[2] == name


def test_freetype_gives_other_characters_as_question_marks():
    """Ruling 5060b: FreeType reports the family name in ASCII."""
    font = ImageFont.truetype(io.BytesIO(make_ttf(ALL, family="Grünberg\u202e Sans")), 64)
    assert font.getname()[0] == "Gr?nberg? Sans"


@pytest.mark.parametrize("family, file_name, name", [
    ("Grünberg Sans", "GruenbergSans-Regular.ttf", "GruenbergSans-Regular"),
    ("Club\u202e Sans", "Vereins\u202eschrift.ttf", "Vereinsschrift"),  # the file name cleaned too
    ("Grünberg Sans", "\u202e.ttf", "Gr?nberg Sans"),  # no better name
    ("Is it?", "club.ttf", "club"),
    ("", "Vereinsschrift.ttf", "Vereinsschrift"),  # no family name at all
])
def test_a_name_freetype_could_not_give_is_the_file_name(family, file_name, name):
    assert checked(make_ttf(ALL, family=family), file_name)[2] == name


def test_the_name_cleaning_alone():
    assert own_font.clean_name("A\x00B\tC\u2066D") == "ABCD"
    assert own_font.clean_name("") == ""


# --- the form keeps the file (Rulings 5022, 5028) ----------------------------------------------

from tests.test_appearance_admin import form_data  # noqa: E402


def save_form(**changes):
    files = {"heading_font_upload": changes.pop("upload")} if "upload" in changes else {}
    form = AppearanceForm(form_data(**changes), files, instance=Appearance.load())
    assert form.is_valid(), form.errors
    return form.save()


def test_the_form_stores_the_file_its_type_and_name():
    save_form(upload=font_upload(woff(TTF), "club.woff"))
    row = Appearance.objects.values_list(*FONT_FIELDS).get()
    assert (bytes(row[0]), row[1], row[2]) == (woff(TTF), "font/woff", "Probe Sans")


def test_the_remove_tick_clears_all_three():
    save_form(upload=font_upload(TTF))
    save_form(remove_heading_font="on")
    assert Appearance.objects.values_list(*FONT_FIELDS).get() == (None, "", "")


def test_a_new_file_wins_over_the_remove_tick():
    save_form(upload=font_upload(TTF))
    save_form(upload=font_upload(WIDE), remove_heading_font="on")
    row = Appearance.objects.values_list(*FONT_FIELDS).get()
    assert (bytes(row[0]), row[2]) == (WIDE, "Probe Wide")


def test_a_save_without_an_upload_keeps_the_file():
    save_form(upload=font_upload(TTF))
    save_form(club_name="Sonnenberg")
    assert bytes(Appearance.objects.get().heading_font_file) == TTF


# --- the editor's Letters (Ruling 5028) --------------------------------------------------------

from tests.test_appearance_admin import CHANGE_URL, staff_client  # noqa: E402


def store_font(data=TTF, kind="font/ttf", name="Probe Sans", **values):
    appearance = Appearance.load()
    appearance.heading_font_file, appearance.heading_font_type, appearance.heading_font_name = data, kind, name
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


def letters(response):
    with translation.override("en"):
        return next(list(options["fields"]) for name, options in response.context["adminform"].fieldsets
                    if str(name) == "Letters")


def test_an_editor_without_a_font_gets_the_upload_after_the_font_for_headings(admin_client):
    Appearance.load()
    response = admin_client.get(CHANGE_URL, **EN)
    assert letters(response) == ["font", "heading_font", "heading_font_upload", "heading_style", "text_size"]
    html = response.content.decode()
    field = re.search(r'<input type="file" name="heading_font_upload"[^>]*>', html).group(0)
    assert 'accept=".woff2,.woff,.ttf,.otf"' in field
    assert 'aria-describedby="id_heading_font_upload_helptext"' in field
    assert ('For the headings only. WOFF2, WOFF, TTF or OTF, at most 400 KB. Upload only a font whose licence '
            'allows its use on a website.') in html
    assert '<label for="id_heading_font_upload">Your own font:</label>' in html
    assert 'name="remove_heading_font"' not in html and "Current font" not in html


def test_an_editor_with_a_font_sees_it_and_can_remove_it(admin_client):
    store_font()
    response = admin_client.get(CHANGE_URL, **EN)
    assert letters(response) == ["font", "heading_font", "current_heading_font", "heading_font_upload",
                                 "remove_heading_font", "heading_style", "text_size"]
    html = response.content.decode()
    assert re.search(r'<input type="checkbox" name="remove_heading_font" id="id_remove_heading_font">\s*'
                     r'<label class="vCheckboxLabel" for="id_remove_heading_font">Remove your own font</label>', html)
    assert re.search(r'<label>Current font:</label>\s*<div class="readonly"><span class="heading-font-name">'
                     r'Probe Sans</span>', html)


@pytest.mark.parametrize("stored", [False, True])
def test_a_viewer_sees_the_current_font_only(client, stored):
    if stored:
        store_font()
    else:
        Appearance.load()
    response = staff_client(client, "view_appearance").get(CHANGE_URL, **EN)
    assert letters(response) == ["font", "heading_font", *(["current_heading_font"] if stored else []),
                                 "heading_style", "text_size"]
    html = response.content.decode()
    assert 'name="heading_font_upload"' not in html and 'name="remove_heading_font"' not in html


def test_the_editor_saves_an_uploaded_font(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(heading_font_upload=font_upload(woff(TTF), "club.woff")))
    assert response.status_code == 302
    row = Appearance.objects.values_list(*FONT_FIELDS).get()
    assert (bytes(row[0]), row[1], row[2]) == (woff(TTF), "font/woff", "Probe Sans")


def test_the_editor_says_what_is_wrong_beside_the_field(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(heading_font_upload=font_upload(NO_UMLAUTS)), **EN)
    assert response.status_code == 200
    html = response.content.decode()
    error = re.search(r'<ul class="errorlist" id="id_heading_font_upload_error"><li>([^<]*)</li></ul>', html)
    assert error.group(1) == "This font is missing these characters: Ä Ö Ü ä ö ü"
    assert Appearance.objects.values_list(*FONT_FIELDS).get() == (None, "", "")


def test_a_view_only_organiser_cannot_upload(client):
    Appearance.load()
    response = staff_client(client, "view_appearance").post(
        CHANGE_URL, form_data(heading_font_upload=font_upload(TTF)))
    assert response.status_code == 403
    assert Appearance.objects.values_list(*FONT_FIELDS).get() == (None, "", "")


def test_the_editor_and_the_pages_read_no_font_bytes(admin_client, client):
    """Ruling 5022: with the font in BLOB_FIELDS, the editor's row, its tips and the cached
    appearance leave the bytes in the database."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    from tests.test_cover import selected_blobs

    store_font(heading_font="own")
    with CaptureQueriesContext(connection) as queries:
        assert admin_client.get(CHANGE_URL, **EN).status_code == 200
        assert client.get("/", **EN).status_code == 200
    assert selected_blobs(queries) == set()


# --- served like the logo (Rulings 5023, 5038) -------------------------------------------------

from theming.models import version_of  # noqa: E402

URL = "/brand/heading-font"
IMMUTABLE = "public, max-age=31536000, immutable"


def test_the_address_is_named():
    from django.urls import reverse

    assert reverse("brand_heading_font") == URL


@pytest.mark.parametrize("data, kind", [(WOFF2, "font/woff2"), (woff(TTF), "font/woff"), (TTF, "font/ttf"),
                                        (b"OTTO" + TTF[4:], "font/otf")], ids=["woff2", "woff", "ttf", "otf"])
def test_the_file_is_served_as_uploaded_with_its_type(client, data, kind):
    store_font(data, kind)
    response = client.get(URL, **EN)
    assert response.status_code == 200
    assert response.content == data
    assert response["Content-Type"] == kind
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Security-Policy"] == "default-src 'none'"


def test_kept_for_good_only_under_the_current_version(client):
    appearance = store_font()
    version = version_of(Appearance.objects.get().updated_at)
    assert appearance.updated_at and client.get(f"{URL}?v={version}")["Cache-Control"] == IMMUTABLE
    assert client.get(URL)["Cache-Control"] == "no-cache"
    assert client.get(f"{URL}?v={version - 1}")["Cache-Control"] == "no-cache"


def test_the_same_file_in_every_language_and_for_every_visitor(client):
    store_font()
    for headers in (EN, {"HTTP_ACCEPT_LANGUAGE": "de"}, {"HTTP_COOKIE": "django_language=de"}):
        response = client.get(URL, **headers)
        assert response.status_code == 200 and not response.has_header("Vary"), headers


def test_served_while_another_font_is_chosen(client):
    """The editor's sample needs it (Ruling 5023)."""
    store_font(heading_font="classic")
    assert client.get(URL).content == TTF


@pytest.mark.parametrize("fields", [{}, {"heading_font_type": ""}, {"heading_font_file": b""}],
                         ids=["nothing", "no-type", "no-bytes"])
def test_not_found_without_bytes_or_type(client, fields):
    Appearance.load()
    if fields:
        store_font()
        Appearance.objects.update(**fields)
    assert client.get(URL).status_code == 404
    assert client.head(URL).status_code == 404


def test_head_and_get_only(client):
    store_font()
    head = client.head(URL)
    assert head.status_code == 200 and head["Content-Type"] == "font/ttf" and head.content == b""
    assert client.post(URL).status_code == 405
    assert client.options(URL).status_code == 405


def test_the_view_reads_the_three_columns_alone(client):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    store_font()
    with CaptureQueriesContext(connection) as queries:
        client.get(URL)
    [query] = [q["sql"] for q in queries if q["sql"].startswith("SELECT")]
    selected = query.split(" FROM ")[0]
    assert all(f'"{name}"' in selected for name in ("heading_font_file", "heading_font_type", "updated_at"))
    assert '"logo"' not in selected and '"cover_large"' not in selected


# --- the choice (Rulings 5003, 5028, 5029, 5033) -----------------------------------------------

from django.contrib.messages import get_messages  # noqa: E402

from theming.look_code import look_code, read_look_code  # noqa: E402
from theming.models import EarlierLook  # noqa: E402

NO_FONT = "No font of your own is stored. The headings therefore appear in the font of the text."
OWN_CODE = "look4/1f6f5c/-/plain/standard/own/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"


def post(client, files=None, **changes):
    data = form_data(**changes)
    data.update(files or {})
    response = client.post(CHANGE_URL, data, **EN)
    assert response.status_code == 302, response.context["adminform"].form.errors
    return [str(message) for message in get_messages(response.wsgi_request)]


def chosen():
    return Appearance.objects.values_list("heading_font", flat=True).get()


@pytest.mark.parametrize("posted", ["same", "classic", "own"])
def test_an_upload_also_chooses_it(admin_client, posted):
    Appearance.load()
    notes = post(admin_client, {"heading_font_upload": font_upload(TTF)}, heading_font=posted)
    assert chosen() == "own" and NO_FONT not in notes


def test_another_font_can_be_chosen_and_the_file_kept(admin_client):
    store_font(heading_font="own")
    post(admin_client, heading_font="classic")
    assert chosen() == "classic" and bytes(Appearance.objects.get().heading_font_file) == TTF
    post(admin_client, heading_font="own")
    assert chosen() == "own"


def test_removing_the_chosen_file_falls_back_to_same(admin_client):
    store_font(heading_font="own")
    notes = post(admin_client, heading_font="own", remove_heading_font="on")
    assert chosen() == "same" and Appearance.objects.values_list(*FONT_FIELDS).get() == (None, "", "")
    assert NO_FONT not in notes  # the organiser removed it: nothing to explain


def test_removing_a_file_not_chosen_keeps_the_choice(admin_client):
    store_font(heading_font="classic")
    post(admin_client, heading_font="classic", remove_heading_font="on")
    assert chosen() == "classic" and Appearance.objects.get().heading_font_type == ""


def test_a_new_file_wins_over_the_remove_tick_and_stays_chosen(admin_client):
    store_font(heading_font="own")
    post(admin_client, {"heading_font_upload": font_upload(WIDE)}, heading_font="own", remove_heading_font="on")
    assert chosen() == "own" and Appearance.objects.get().heading_font_name == "Probe Wide"


def test_own_without_a_file_is_saved_as_same_and_says_so(admin_client):
    Appearance.load()
    notes = post(admin_client, heading_font="own")
    assert chosen() == "same"
    assert notes.count(NO_FONT) == 1 and notes[0] == NO_FONT


def test_a_code_from_a_club_with_its_own_font(admin_client):
    """Codes carry no file (Ruling 5033): the code stays look4/, and without a file here the
    headings are the text's, said once on saving (Ruling 5028)."""
    Appearance.load()
    assert read_look_code(OWN_CODE)["heading_font"] == "own"
    assert look_code(read_look_code(OWN_CODE)) == OWN_CODE
    notes = post(admin_client, apply_code=OWN_CODE)
    assert chosen() == "same" and notes.count(NO_FONT) == 1


def test_a_code_with_own_where_a_file_is_stored_chooses_it(admin_client):
    store_font()
    notes = post(admin_client, apply_code=OWN_CODE)
    assert chosen() == "own" and NO_FONT not in notes


def test_choosing_the_file_keeps_the_look_before_as_an_earlier_look(admin_client):
    store_font(font="modern", heading_font="classic")
    post(admin_client, {"heading_font_upload": font_upload(WIDE)}, font="modern", heading_font="classic")
    [earlier] = EarlierLook.objects.all()
    assert (earlier.font, earlier.heading_font) == ("modern", "classic")


def heading_options(html):
    """The cards of «Font for headings» (round 94, Ruling 4943): value, " hidden" or " checked", words."""
    from tests.test_choice_cards import group_of

    _head, cards = group_of(html, "heading_font")
    return [(value, hidden + checked, words) for hidden, value, checked, words in re.findall(
        r'<label class="look-choice"( hidden)?><input type="radio" name="heading_font" value="(\w+)" required '
        r'id="[^"]+"( checked)?>\s*<span[^>]*></span><span class="look-choice-name">([^<]*)</span>', cards)]


def test_own_is_always_an_option_hidden_without_a_file(admin_client):
    """A hidden card since round 94 (Ruling 4943): a pasted code or a style can still choose it, the
    keyboard cannot; its words say there is no file (Ruling 5061b)."""
    Appearance.load()
    options = heading_options(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert [value for value, _attrs, _label in options] == Appearance.HeadingFont.values
    assert options[-1] == ("own", " hidden", "Your own font (none uploaded)")
    assert all("hidden" not in attrs for _value, attrs, _label in options[:-1])


def test_with_a_file_own_is_offered_and_shows_chosen(admin_client):
    store_font(heading_font="own")
    options = heading_options(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert options[-1] == ("own", " checked", "Your own font")


def test_ready_made_styles_never_choose_own():
    from theming.presets import PRESETS

    assert all(preset["heading_font"] != "own" for preset in PRESETS)
    mix = (ROOT / "theming/static/theming/look-mix.js").read_text()
    pairs = re.search(r'PAIRS = "([^"]*)"', mix).group(1)
    assert "own" not in {font for pair in pairs.split("/") for font in pair.split("-")}


# --- on the pages (Rulings 5005, 5030) ---------------------------------------------------------

import copy  # noqa: E402
from hashlib import sha256  # noqa: E402

from django.core.cache import cache  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import make_session  # noqa: E402
from theming.theme import FONT_FACES, FONT_STACKS, OWN_FONT_TYPES, current_theme, font_faces_css, font_url  # noqa: E402
from theming.theme import theme_from  # noqa: E402

FACE = ('@font-face{{font-family:"Club headings";font-style:normal;font-display:swap;font-weight:100 900;'
        'src:url({})}}')
PRELOAD = '<link rel="preload" href="{}" as="font" type="{}" crossorigin>'


def own_theme(**values):
    store_font(**{"heading_font": "own", **values})
    cache.clear()
    return current_theme()


def font_address():
    return f"/brand/heading-font?v={version_of(Appearance.objects.get().updated_at)}"


def test_the_types_the_pages_take_are_the_uploads():
    assert OWN_FONT_TYPES == frozenset(own_font.SIGNATURES.values())
    assert OWN_FONT_TYPES == {"font/woff2", "font/woff", "font/ttf", "font/otf"}


def test_with_own_the_headings_name_the_club_family_then_the_text_font():
    theme = own_theme(font="modern")
    url = font_address()
    assert theme.heading_file == url and theme.heading_file_name == "Probe Sans"
    assert theme.heading_stack == '"Club headings", ' + FONT_STACKS["modern"]
    assert theme.heading_font == "modern"  # the pictures keep drawing the text font (Ruling 5032)
    assert theme.font_faces == font_faces_css(*FONT_FACES["modern"]) + FACE.format(url)
    assert (theme.heading_font_preload, theme.heading_font_preload_type) == (url, "font/ttf")
    assert theme.font_preload == font_url("figtree", "latin")
    assert f'--heading-font:"Club headings", {FONT_STACKS["modern"]};' in theme.css
    assert theme.css.endswith(FACE.format(url) + WRAP)


# A word of the club's name or a month's may be wider than its box in the club's font: a flex item
# and a table's caption, which break-word never shrinks below their longest word (Ruling 5060h,
# measured in Chromium below).
WRAP = ".brand span,.month-grid caption{overflow-wrap:anywhere}"


def test_with_own_the_club_name_may_break_inside_a_word():
    theme = own_theme(font="modern")
    assert theme.css.count(WRAP) == 1 and theme.css.endswith(FACE.format(font_address()) + WRAP)
    for mode in ("light", "dark"):
        assert theme.css_for_mode(mode, text=True).endswith(WRAP) and theme.css_for_mode(mode).endswith(WRAP)
    assert theme.page_css.count(WRAP) == 1


@pytest.mark.parametrize("values", [{"heading_font": "classic"}, {"heading_font": "own", "heading_font_type": ""}])
def test_without_the_file_chosen_no_name_breaks_inside_a_word(values):
    store_font(**values)
    cache.clear()
    theme = current_theme()
    assert WRAP not in theme.css and WRAP not in theme.page_css and WRAP not in theme.css_for_mode("light")


@pytest.mark.parametrize("kind", sorted(own_font.SIGNATURES.values()))
def test_the_preload_names_the_stored_type(kind):
    assert own_theme(heading_font_type=kind).heading_font_preload_type == kind


def test_over_standard_text_only_the_club_file_is_loaded():
    theme = own_theme(font="standard")
    assert theme.font_faces == FACE.format(font_address())
    assert theme.font_preload is None
    assert theme.heading_stack == '"Club headings", ' + FONT_STACKS["standard"]


def test_the_font_rule_has_no_format_and_no_range():
    face = own_theme().font_faces
    assert "format(" not in face and "unicode-range" not in face and face.count("@font-face") == 1


def plain_theme(heading_font):
    """The theme of the stored row as it would be with ``heading_font`` and no file at all."""
    appearance = copy.copy(Appearance.load())
    appearance.heading_font = heading_font
    appearance.heading_font_file, appearance.heading_font_type, appearance.heading_font_name = None, "", ""
    return theme_from(appearance)


@pytest.mark.parametrize("values, shown", [
    ({"heading_font": "same"}, "same"),
    ({"heading_font": "classic", "font": "modern"}, "classic"),
    ({"heading_font": "own", "kind": ""}, "same"),  # a look that says own, no file (Ruling 5007)
    ({"heading_font": "own", "kind": "image/png"}, "same"),  # a type written outside the form
], ids=["same", "classic", "own-no-file", "own-other-type"])
def test_anything_else_is_todays_theme(values, shown):
    """In every other case than own with a file the theme is exactly today's (Ruling 5030)."""
    store_font(**values)
    cache.clear()
    theme = current_theme()
    assert theme == plain_theme(shown)
    assert theme.heading_file is None and theme.heading_file_name == ""
    assert theme.heading_font_preload_type == "font/woff2"


def test_a_stored_file_not_chosen_leaves_the_theme_equal():
    store_font(font="modern", heading_font="classic")
    cache.clear()
    assert current_theme() == plain_theme("classic")
    assert current_theme().heading_file is None


def preloads(html):
    return re.findall(r'<link rel="preload" href="([^"]+)" as="font" type="([^"]+)" crossorigin>', html)


def member_pages(client):
    session = make_session(max_people=10)
    return [client.get(path, **EN).content.decode()
            for path in ("/", reverse("session_detail", args=[session.public_id]))]


@pytest.mark.parametrize("font, text_files", [("standard", []), ("modern", [("figtree", "font/woff2")])])
def test_the_member_pages_preload_the_file_with_its_type_and_declare_it(client, font, text_files):
    own_theme(font=font, data=woff(TTF), kind="font/woff")
    url = font_address()
    for html in member_pages(client):
        expected = [(font_url(stem, "latin"), kind) for stem, kind in text_files] + [(url, "font/woff")]
        assert preloads(html) == expected
        assert html.index(PRELOAD.format(url, "font/woff")) < html.index("<style>")
        style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
        assert FACE.format(url) in style and '--heading-font:"Club headings", ' in style


def test_the_poster_the_programme_and_the_sheet_follow_the_file(admin_client):
    own_theme(font="modern")
    url = font_address()
    session = make_session()
    for address in (reverse("admin:signups_session_programme"),
                    reverse("admin:signups_session_poster", args=[session.pk]),
                    reverse("admin:theming_appearance_sheet")):
        html = admin_client.get(address, **EN).content.decode()
        assert preloads(html) == [(font_url("figtree", "latin"), "font/woff2"), (url, "font/ttf")], address
        assert FACE.format(url) in html and '--heading-font:"Club headings", ' in html, address


@pytest.mark.parametrize("template", ["signups/templates/signups/base.html",
                                      "signups/templates/admin/signups/poster.html",
                                      "signups/templates/admin/signups/programme.html",
                                      "theming/templates/admin/theming/appearance/sheet.html"])
def test_the_four_heading_preloads_name_the_themes_type(template):
    source = (ROOT / template).read_text()
    heading = re.search(r'\{% if theme.heading_font_preload %\}<link rel="preload" href="\{\{ '
                        r'theme.heading_font_preload \}\}" as="font" type="([^"]+)" crossorigin>', source)
    assert heading.group(1) == "{{ theme.heading_font_preload_type }}"
    text = re.search(r'\{% if theme.font_preload %\}<link rel="preload" href="\{\{ theme.font_preload \}\}" '
                     r'as="font" type="([^"]+)" crossorigin>', source)
    assert text.group(1) == "font/woff2"


def test_bundled_heading_fonts_preload_as_before(client):
    store_font(font="modern", heading_font="classic")
    cache.clear()
    for html in member_pages(client):
        assert preloads(html) == [(font_url("figtree", "latin"), "font/woff2"),
                                  (font_url("literata", "latin"), "font/woff2")]


# A stored file that is not chosen changes no page (Ruling 5030): the pinned pages of round 41,
# undone round by round as test_card_style undoes them, have the same hashes.
from tests.test_card_style import (  # noqa: E402
    PAGES_BEFORE, a_fixed_programme, before_round_74, before_round_79, before_round_80, before_round_81,
    before_round_90, before_round_91, masked, session_page_before_round_74,
)


@pytest.mark.parametrize("page, layout, dark_mode", list(PAGES_BEFORE))
def test_a_stored_file_not_chosen_leaves_the_pages_byte_for_byte(client, settings, page, layout, dark_mode):
    settings.TIME_ZONE = "Europe/Zurich"
    a_fixed_programme()
    store_font(club_name="Spielgruppe", welcome_text="Willkommen!", notice_text="Sommerpause",
               layout=layout, dark_mode=dark_mode, card_style="soft", heading_font="same")
    cache.clear()
    url = "/" if page == "home" else "/s/cardstyle01/"
    raw = client.get(url, **EN).content.decode()
    html = before_round_90(before_round_91(masked(raw)), session_page=page == "session")
    html = before_round_74(html) if page == "home" else session_page_before_round_74(html)
    html = before_round_81(before_round_80(html), session_page=page == "session")
    html = before_round_79(html)
    assert sha256(html.encode()).hexdigest() == PAGES_BEFORE[(page, layout, dark_mode)]
    # The CSS, which the hashes blank, is the theme's without the file.
    assert current_theme().page_css in raw and "heading-font" not in raw.split("</head>")[0]


# --- emails keep their fonts (Ruling 5031) -----------------------------------------------------

from signups import messages as mail  # noqa: E402
from tests.test_email_html import DEFAULT_NOTE, KINDS, fixed_signup  # noqa: E402


@pytest.fixture
def mail_settings(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


@pytest.mark.parametrize("font", ["standard", "classic"])
def test_with_own_every_email_is_the_one_with_same(mail_settings, font):
    signup = fixed_signup()

    def emails():
        cache.clear()
        return {kind: mail.build_message(kind, signup, note=DEFAULT_NOTE) for kind in KINDS}

    store_font(font=font, heading_font="same")
    same = emails()
    store_font(font=font, heading_font="own")
    assert current_theme().heading_file
    own = emails()
    for kind in KINDS:
        assert own[kind].html == same[kind].html, kind
        assert (own[kind].subject, own[kind].body) == (same[kind].subject, same[kind].body), kind
        assert "Club headings" not in own[kind].html + own[kind].body


def test_the_email_preview_with_own(admin_client):
    store_font(font="classic", heading_font="own", club_name="Family Club")
    html = admin_client.get(reverse("admin:theming_appearance_email_preview"), {"heading_font": "own"}).content.decode()
    assert "Club headings" not in html and "Georgia," in html


# --- the editor's previews follow (Ruling 5030) ------------------------------------------------

from theming.admin import _CHOICES, preview_appearance  # noqa: E402


def test_the_preview_takes_own_and_copies_the_files_facts():
    assert _CHOICES["heading_font"] == Appearance.HeadingFont.values
    store_font(heading_font="classic")
    cache.clear()
    preview = preview_appearance({"heading_font": "own"})
    assert (preview.heading_font, preview.heading_font_type, preview.heading_font_name) == (
        "own", "font/ttf", "Probe Sans")
    assert "heading_font_file" not in preview.__dict__ or preview.heading_font_file is None  # never the bytes
    assert theme_from(preview).heading_file == font_address()


def test_the_preview_page_wears_the_file(admin_client):
    store_font(heading_font="same")
    html = admin_client.get("/admin/theming/appearance/preview/", {"heading_font": "own", "page": "home"},
                            **EN).content.decode()
    assert FACE.format(font_address()) in html and (font_address(), "font/ttf") in preloads(html)


# --- the pictures keep the text font (Ruling 5032) ---------------------------------------------

def test_the_share_picture_the_link_card_and_the_icons_are_drawn_as_with_same(settings):
    from signups import link_card
    from signups.share_picture import share_picture_png
    from theming.icons import icons_version, render_icon

    settings.LANGUAGE_CODE = "en"
    session = make_session(title="Play afternoon")
    store_font(font="modern", heading_font="same", club_name="Sonnenberg")
    cache.clear()
    same = current_theme()
    pictures = (share_picture_png(session), link_card.draw(session, same, None), render_icon(same, None, "icon-512"))
    store_font(heading_font="own")
    cache.clear()
    own = current_theme()
    assert own.heading_file and own.heading_font == same.heading_font == "modern"
    assert (share_picture_png(session), link_card.draw(session, own, None), render_icon(own, None, "icon-512")) == pictures
    assert icons_version(own) != icons_version(same)  # a save names new addresses, as any save does


# --- looks, the editor's sample, the sheet (Rulings 5033-5035) ---------------------------------

from django.db import connection  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from tests.test_cover import selected_blobs  # noqa: E402
from tests.test_look_on_one_sheet import sheet, words  # noqa: E402
from theming.look_sheet import font_rows  # noqa: E402
from theming.theme import own_font_face_css  # noqa: E402

SAMPLE = "Games afternoon for young and old"
# The admin names its font --font-family-primary; it has no --font. Two classes, as the admin's
# «.form-row p» sets the font, its size, weight and spacing of every paragraph in a row (Ruling 5060f).
SAMPLE_CSS = ('.readonly .heading-font-sample{font-family:"Club headings",var(--font-family-primary);'
              "font-size:1.25rem;font-weight:700;line-height:1.3;margin:8px 0 0;padding:0}")
SHEET_NOTE = "Uploaded by the club. Whether it may also be used for print depends on its licence."


def styles(html):
    return re.findall(r"<style>(.*?)</style>", html, re.S)


def test_the_editor_without_a_file_has_no_sample_and_no_club_headings(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "Club headings" not in html and "heading-font-sample" not in html and "/brand/heading-font" not in html


@pytest.mark.parametrize("heading_font", ["own", "classic"])
def test_with_a_file_a_second_style_draws_the_sample_in_it(admin_client, heading_font):
    """Ruling 5034: the first style, pinned elsewhere, stays byte for byte; the face and the sample's
    rule come in a style of their own right after it, also while another font is chosen."""
    Appearance.load()
    before = styles(admin_client.get(CHANGE_URL, **EN).content.decode())
    store_font(heading_font=heading_font)
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    after = styles(html)
    first = next(index for index, css in enumerate(after) if css.startswith("\n.appearance-presets{"))
    assert after[:first + 1] == before[:first + 1] and after[first + 2:] == before[first + 1:]
    assert after[first + 1] == f"\n{own_font_face_css(font_address())}\n{SAMPLE_CSS}\n"
    assert re.search(r'<label>Current font:</label>\s*<div class="readonly"><span class="heading-font-name">'
                     rf'Probe Sans</span><p class="heading-font-sample">{SAMPLE}</p></div>', html)


def test_the_editors_face_is_the_pages_and_its_address_serves_the_file(admin_client):
    store_font(heading_font="own")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    cache.clear()
    assert current_theme().heading_file == font_address() and own_font_face_css(font_address()) in html
    assert html.count("/brand/heading-font") == 1
    response = admin_client.get(font_address())
    assert response.status_code == 200 and b"".join(response.streaming_content
                                                    if response.streaming else [response.content]) == TTF


def test_a_viewer_sees_the_sample_too(client):
    store_font(heading_font="classic")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert f'<p class="heading-font-sample">{SAMPLE}</p>' in html
    assert f"\n{own_font_face_css(font_address())}\n{SAMPLE_CSS}\n" in styles(html)


def test_the_name_in_the_editor_is_text(admin_client):
    store_font(name='Club <b>"Sans"</b> & Co')
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert ('<span class="heading-font-name">Club &lt;b&gt;&quot;Sans&quot;&lt;/b&gt; &amp; Co</span>' in html
            and "<b>" not in html)


def test_the_editor_with_a_file_reads_no_font_bytes(admin_client):
    store_font(heading_font="own")
    with CaptureQueriesContext(connection) as queries:
        response = admin_client.get(CHANGE_URL, **EN)
    assert response.status_code == 200 and selected_blobs(queries) == set()


def test_the_sheet_rows_with_the_clubs_file():
    """Ruling 5035: the headings' row names the stored file; never Appearance.Font("own")."""
    for font, family, label in (("modern", "Figtree", "Modern"), ("standard", None, "Standard")):
        own_theme(font=font)
        cache.clear()
        with translation.override("en"):
            rows = font_rows(current_theme())
            assert [(row["use"], row["family"], str(row["label"])) for row in rows] == [
                ("Text", family, label), ("Headings", "Probe Sans", "Your own font")]
        text, own = rows
        assert own["own"] and not text.get("own") and (own["text"], own["heading"]) == (False, True)
        assert own["stack"] == "var(--heading-font, var(--font))"
        assert "page" not in own and "licence" not in own


def test_the_sheet_names_the_file_with_its_note_and_offers_no_download(admin_client):
    own_theme(font="modern")
    html = sheet(admin_client)
    text = words(html)
    assert f"Headings: Probe Sans (Your own font) {SAMPLE} {SHEET_NOTE}" in text
    assert text.count("Where to get it:") == 1 and text.count("Licence:") == 1  # Figtree's, for the text
    # The file's address only where the browser loads it: the preload and the face, no link.
    assert html.count("/brand/heading-font") == 2 and not re.search(r"<a [^>]*heading-font", html)
    assert re.search(r'<link rel="preload" href="/brand/heading-font\?v=\d+"', html)
    assert not re.search(r'download="[^"]*\.(?:woff2?|ttf|otf)"', html)


def test_the_sheet_with_a_file_over_standard_text(admin_client):
    own_theme(font="standard")
    text = words(sheet(admin_client))
    assert "Text: Standard" in text and "The device's own font. Nothing to install." in text
    assert f"Headings: Probe Sans (Your own font) {SAMPLE} {SHEET_NOTE}" in text
    assert "Where to get it:" not in text


def test_the_sheet_names_a_nameless_file_by_its_choice_and_escapes_a_name(admin_client):
    own_theme(name="")
    assert f"Headings: Your own font {SAMPLE} {SHEET_NOTE}" in words(sheet(admin_client))
    own_theme(name="Club <i>Sans</i> & Co")
    html = sheet(admin_client)
    assert "Club &lt;i&gt;Sans&lt;/i&gt; &amp; Co" in html and "<i>" not in html


@pytest.mark.parametrize("values", [{"font": "modern", "heading_font": "classic"}, {"heading_font": "same"},
                                    {"font": "rounded", "heading_font": "standard"}])
def test_a_stored_file_not_chosen_leaves_the_sheet_byte_for_byte(admin_client, values):
    store_font(**values)
    cache.clear()
    with_file = sheet(admin_client)
    Appearance.objects.update(heading_font_file=None, heading_font_type="", heading_font_name="")
    cache.clear()
    assert sheet(admin_client) == with_file and "Club headings" not in with_file

# --- in Chromium (Rulings 5030, 5038, 5039) ----------------------------------------------------

import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

from tests.test_heading_style import CLUB, heading_pages  # noqa: E402
from tests.test_organisers_pages_tidy import in_chromium as tidy_in_chromium  # noqa: E402
from tests.test_organisers_pages_tidy import needs_chromium, site  # noqa: E402


def in_chromium(sites, visits) -> list:
    """Tidy's visits, every one without scrollbars, as these numbers were measured (Ruling 5124)."""
    return tidy_in_chromium(sites, [{**visit, "overlay": True} for visit in visits])


# The page measured once its fonts are in: at every width as wide as the visit, 320 means 320
# (Rulings 4371a, 5106).
TRUE_WIDTH = """
  await document.fonts.ready;
"""
# How far the page scrolls sideways; every box drawn in the club's file whose text reaches past
# its own content box or lies under a button or link it is not part of (not the next month that
# peeks into the strip under its arrow, faded, as with every font); each month of the overview
# wider than the strip that shows it; and whether the file was loaded and is the headings' first
# family.
WIDE_MEASURE = "async () => {" + TRUE_WIDTH + r"""
  const root = document.documentElement;
  const past = [];
  const shown = (el) => { const r = el.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  // Round 91's sign-up bar is fixed at the screen's foot over the page as it scrolls (Ruling 5044).
  const controls = [...document.querySelectorAll("a, button, input, select, textarea")]
    .filter((el) => shown(el) && getComputedStyle(el).position !== "fixed");
  const meets = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  for (const el of document.querySelectorAll("body *")) {
    const style = getComputedStyle(el);
    if (!style.fontFamily.startsWith('"Club headings"') || style.display === "inline") continue;
    const box = el.getBoundingClientRect();
    if (box.width <= 1) continue;  // visually hidden: clipped, never shown
    const strip = el.closest(".months");
    if (strip && (box.left < strip.getBoundingClientRect().left - 0.5
                  || box.right > strip.getBoundingClientRect().right + 0.5)) continue;  // peeking in
    const left = box.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft);
    const right = box.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight);
    const range = document.createRange();
    range.selectNodeContents(el);
    for (const rect of range.getClientRects()) {
      const under = rect.width > 0 && controls.find((control) => !control.contains(el) && !el.contains(control)
                                                    && meets(rect, control.getBoundingClientRect()));
      if (rect.width > 0 && (rect.right > right + 0.5 || rect.left < left - 0.5 || under)) {
        past.push([el.tagName, el.className, el.textContent.trim().slice(0, 30), under ? under.className : "box"]);
        break;
      }
    }
  }
  for (const strip of document.querySelectorAll(".months")) {
    for (const month of strip.querySelectorAll(".month-grid")) {
      if (month.getBoundingClientRect().width > strip.clientWidth + 0.5) past.push(["months", month.caption.textContent]);
    }
  }
  const h1 = document.querySelector("h1");
  return {
    width: root.clientWidth,
    sideways: root.scrollWidth - root.clientWidth,
    past,
    faces: [...document.fonts].filter((face) => face.family.replace(/"/g, "") === "Club headings")
      .map((face) => [face.status, face.weight]),
    family: getComputedStyle(h1).fontFamily,
    h1: h1.getBoundingClientRect().width,
  };
}"""


def own_pages():
    """heading_pages (home, a session with its sign-up form, a confirmation) and the page after
    signing up."""
    home, session, confirm = heading_pages()
    return [home, session, f"{session}sent/", confirm]


@needs_chromium
@pytest.mark.parametrize("width", [320, 1280])
def test_in_chromium_a_wide_font_never_scrolls_sideways(client, width):
    """Ruling 5039: a font whose every letter is 1.4 em wide, a 100-character club name and a
    200-character title, in each heading style and text size: the long words break, nothing
    reaches past the page's edge (WCAG 1.4.10), the file is loaded and named first."""
    urls = own_pages()
    sites, visits, keys = {}, [], []
    for style in ("standard", "large", "capitals"):
        for size in ("standard", "larger"):
            store_font(WIDE, name="Probe Wide", heading_font="own", heading_style=style, text_size=size,
                       club_name=CLUB, welcome_text="Willkommen beim Familienverein Sonnenberg-Hinterwald\nWir spielen.",
                       welcome_style="headline", month_overview=True)
            cache.clear()
            name = f"{style}-{size}"
            sites[name] = site(client, urls)
            for url in urls:
                visits.append({"site": name, "url": url, "width": width, "measure": WIDE_MEASURE})
                keys.append((name, url))
    found = dict(zip(keys, in_chromium(sites, visits), strict=True))
    assert {key: page["width"] for key, page in found.items()} == dict.fromkeys(keys, width)
    assert {key: (page["sideways"], page["past"]) for key, page in found.items()
            if page["sideways"] > 0 or page["past"]} == {}
    assert all(page["faces"] == [["loaded", "100 900"]] and page["family"].startswith('"Club headings"')
               for page in found.values())


# Ink in the club's font at 400 and at 800, and in the same file declared with no weights, which a
# browser thickens itself (Ruling 5030: measured 2,808 against 3,952 with LiberationSans).
BOLD_MEASURE = "async () => {" + TRUE_WIDTH + r"""
  const ink = async (font) => {
    await document.fonts.load(font);
    const canvas = document.createElement("canvas");
    canvas.width = 400;
    canvas.height = 120;
    const context = canvas.getContext("2d");
    context.font = font;
    context.fillText("AbÄ", 10, 90);
    const data = context.getImageData(0, 0, 400, 120).data;
    let count = 0;
    for (let i = 3; i < data.length; i += 4) if (data[i] > 127) count++;
    return count;
  };
  const source = [...document.fonts].find((face) => face.family.replace(/"/g, "") === "Club headings");
  const url = document.querySelector('link[rel="preload"][href^="/brand/heading-font"]').href;
  const plain = new FontFace("Plain probe", `url(${url})`);
  document.fonts.add(await plain.load());
  return {
    weight: source.weight,
    regular: await ink('400 64px "Club headings"'),
    bold: await ink('800 64px "Club headings"'),
    h1: await ink('750 64px "Club headings"'),
    plain: await ink('400 64px "Plain probe"'),
    thickened: await ink('800 64px "Plain probe"'),
  };
}"""


@needs_chromium
def test_in_chromium_a_static_file_is_never_thickened(client):
    store_font(heading_font="own")
    cache.clear()
    [found] = in_chromium({"own": site(client, ["/"])},
                          [{"site": "own", "url": "/", "width": 1280, "measure": BOLD_MEASURE}])
    assert found["weight"] == "100 900"
    assert found["regular"] > 0 and found["regular"] == found["bold"] == found["h1"] == found["plain"]
    assert found["thickened"] > found["plain"]  # what the descriptor prevents


SAMPLE_MEASURE = "async () => {" + TRUE_WIDTH + r"""
  const sample = document.querySelector(".heading-font-sample");
  const name = document.querySelector(".heading-font-name");
  const style = getComputedStyle(sample);
  return {
    family: style.fontFamily, weight: style.fontWeight, size: style.fontSize,
    faces: [...document.fonts].filter((face) => face.family.replace(/"/g, "") === "Club headings")
      .map((face) => face.status),
    left: Math.round(sample.getBoundingClientRect().left - name.getBoundingClientRect().left),
    right: sample.getBoundingClientRect().right <= document.documentElement.clientWidth,
  };
}"""


@needs_chromium
def test_in_chromium_the_editors_sample_is_drawn_in_the_file(admin_client):
    store_font(WIDE, heading_font="classic")
    found = in_chromium({"editor": site(admin_client, [CHANGE_URL])},
                        [{"site": "editor", "url": CHANGE_URL, "width": width, "measure": SAMPLE_MEASURE}
                         for width in (320, 1280)])
    for page in found:
        assert page["family"].startswith('"Club headings"') and page["faces"] == ["loaded"], page
        assert (page["weight"], page["size"], page["left"], page["right"]) == ("700", "20px", 0, True), page


SHEET_MEASURE = r"""async () => {
  await document.fonts.ready;
  return [...document.querySelectorAll(".fonts .sample")].map((sample) => [
    sample.className, getComputedStyle(sample).fontFamily.split(",")[0],
    [...document.fonts].filter((face) => face.family.replace(/"/g, "") === "Club headings").map((face) => face.status),
  ]);
}"""


@needs_chromium
def test_in_chromium_the_sheets_heading_sample_is_drawn_in_the_file(admin_client):
    own_theme(font="modern")
    url = reverse("admin:theming_appearance_sheet")
    [found] = in_chromium({"sheet": site(admin_client, [url])},
                          [{"site": "sheet", "url": url, "width": 1280, "measure": SHEET_MEASURE}])
    assert found == [["sample text", "Figtree", ["loaded"]], ["sample heading", '"Club headings"', ["loaded"]]]


from tests.test_previews_follow_the_form import in_chromium as on_live_server  # noqa: E402

# «Font for headings» with no file stored, as cards (round 94): its first letter typed on the chosen
# card, then «own» set as a pasted code sets it (look-code.js: the value), then Save.
TYPE_AHEAD = r"""
await page.goto(base + data.change);
await page.waitForFunction(() => document.querySelector(".appearance-picker"));  // the editor's script has run
const chosen = () => page.$eval("#id_heading_font input:checked", (radio) => [radio.value,
  radio.closest(".look-choice").textContent.trim(), radio.closest(".look-choice").hidden]);
await page.focus("#id_heading_font input:checked");
await page.keyboard.press(data.letter);
const typed = await chosen();
await page.evaluate(() => (document.getElementById("appearance_form").elements.heading_font.value = "own"));
const coded = await chosen();
await Promise.all([page.waitForNavigation(), page.locator('input[name="_save"]').last().click()]);
return { typed, coded, saved: await chosen(),
         messages: await page.$$eval(".messagelist li", (items) => items.map((item) => item.textContent.trim())) };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_typing_y_picks_own_which_says_none_is_uploaded_and_falls_back(live_server, admin_client):
    """Ruling 5061b, as cards (round 94, Ruling 4943): a letter typed on a card chooses nothing, so the
    hidden card is out of the keyboard's reach; a code or a style can still choose it, its words say
    no file is stored, and saving falls back to «Same as the text» with Ruling 5028's message."""
    store_font(None, kind="", name="", heading_font="classic")
    found = on_live_server(live_server, admin_client, TYPE_AHEAD, change=CHANGE_URL, letter="y")
    assert found["typed"] == ["classic", "Classic", False]
    assert found["coded"] == ["own", "Your own font (none uploaded)", True]
    assert found["saved"] == ["same", "Same as the text", False]
    assert NO_FONT in found["messages"]
    assert Appearance.objects.values_list("heading_font", flat=True).get() == "same"


# axe-core is no part of the project: the test runs where it is found (AXE_CORE, the path of its
# axe.min.js, or node's global packages) and is skipped elsewhere (Ruling 5060g).
def _axe_source() -> str | None:
    path = os.environ.get("AXE_CORE")
    if not path and shutil.which("npm"):
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        path = os.path.join(root, "axe-core", "axe.min.js")
    return Path(path).read_text(encoding="utf-8") if path and Path(path).is_file() else None


AXE = _axe_source()
needs_axe = pytest.mark.skipif(AXE is None, reason="axe-core is not installed (set AXE_CORE to its axe.min.js)")
AXE_MEASURE = "async () => {" + TRUE_WIDTH + "%s\n" + r"""
  const result = await axe.run(document, { iframes: false,
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] } });
  return result.violations.map((v) => [v.id, v.nodes.map((node) => node.target.join(" "))]);
}"""


@needs_chromium
@needs_axe
def test_in_chromium_axe_finds_nothing_in_the_editor_with_and_without_a_file(admin_client):
    Appearance.load()
    sites = {"without": site(admin_client, [CHANGE_URL])}
    store_font(heading_font="own")
    sites["with"] = site(admin_client, [CHANGE_URL])
    measure = AXE_MEASURE % AXE
    found = in_chromium(sites, [{"site": name, "url": CHANGE_URL, "width": width, "measure": measure}
                                for name in sites for width in (320, 1280)])
    assert found == [[], [], [], []]
