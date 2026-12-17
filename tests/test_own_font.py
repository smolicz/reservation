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
    monkeypatch.setattr(own_font, "missing_letters", lambda font: pytest.fail("the letters were checked"))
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


@pytest.mark.parametrize("stem", ["figtree", "literata", "nunito", "atkinson-hyperlegible-next"])
def test_the_bundled_latin_files_have_every_letter(stem):
    font = ImageFont.truetype(str(FONTS / f"{stem}-latin-wght-normal.woff2"), 64)
    from theming.fonts import missing_letters

    assert missing_letters(font) == []


def test_the_latin_ext_files_lack_the_letters():
    from theming.fonts import missing_letters

    font = ImageFont.truetype(str(FONTS / "figtree-latin-ext-wght-normal.woff2"), 64)
    missing = missing_letters(font)
    assert {"B", "z", "ä", "0"} <= set(missing)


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
    select = re.search(r'<select name="heading_font"[^>]*>(.*?)</select>', html, re.S).group(1)
    return re.findall(r'<option value="(\w+)"([^>]*)>([^<]*)</option>', select)


def test_own_is_always_an_option_hidden_without_a_file(admin_client):
    Appearance.load()
    options = heading_options(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert [value for value, _attrs, _label in options] == Appearance.HeadingFont.values
    assert options[-1] == ("own", " hidden", "Your own font")
    assert all("hidden" not in attrs for _value, attrs, _label in options[:-1])


def test_with_a_file_own_is_offered_and_shows_chosen(admin_client):
    store_font(heading_font="own")
    options = heading_options(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert options[-1] == ("own", " selected", "Your own font")


def test_ready_made_styles_never_choose_own():
    from theming.presets import PRESETS

    assert all(preset["heading_font"] != "own" for preset in PRESETS)
    mix = (ROOT / "theming/static/theming/look-mix.js").read_text()
    pairs = re.search(r'PAIRS = "([^"]*)"', mix).group(1)
    assert "own" not in {font for pair in pairs.split("/") for font in pair.split("-")}

