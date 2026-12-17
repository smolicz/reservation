"""Round 78: tips for your page (Rulings 3301-3309, 3321-3333, 3350a-)."""
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from theming import forms as theming_forms
from theming.forms import AppearanceForm
from theming.logo import logo_size
from theming.palette import colour_distance
from theming.presets import PRESETS


def picture(size=(200, 100), fmt="PNG", orientation=None, mode="RGB") -> bytes:
    """A plain picture of ``size`` in ``fmt``, with an EXIF orientation if given."""
    out = io.BytesIO()
    options = {}
    if orientation is not None:
        exif = Image.Exif()
        exif[0x0112] = orientation
        options["exif"] = exif.tobytes()
    Image.new(mode, size, "#1f6f5c").save(out, format=fmt, **options)
    return out.getvalue()


# --- the measures (Task 1; Rulings 3327, 3329) ----------------------------------------------------

@pytest.mark.parametrize("colour", ["#1f6f5c", "#000000", "#ffffff", "#f2b705"])
def test_a_colour_is_no_distance_from_itself(colour):
    assert colour_distance(colour, colour) == 0
    assert colour_distance(colour, colour.upper()) == 0  # any spelling of a colour


def test_the_distance_is_the_same_both_ways():
    for a, b in (("#1f4e8c", "#d52b1e"), ("#2a6f4e", "#2e7553"), ("#000", "#fff")):
        assert colour_distance(a, b) == pytest.approx(colour_distance(b, a))


def test_black_and_white_are_one_apart_in_oklab():
    """OKLab's lightness runs from 0 (black) to 1 (white); the greys have no a or b."""
    assert colour_distance("#000000", "#ffffff") == pytest.approx(1, abs=1e-4)


@pytest.mark.parametrize("a, b, distance", [
    ("#2a6f4e", "#2e7553", 0.019), ("#1f6f5c", "#287a66", 0.036),
])
def test_the_distances_the_builder_check_measured(a, b, distance):
    assert colour_distance(a, b) == pytest.approx(distance, abs=0.002)


def test_the_ready_made_two_colour_styles_measure_from_0_300_to_0_329():
    pairs = [(preset["accent"], preset["second_colour"]) for preset in PRESETS if preset["second_colour"]]
    assert len(pairs) == 3
    for accent, second in pairs:
        assert 0.300 - 0.002 <= colour_distance(accent, second) <= 0.329 + 0.002, (accent, second)


def test_a_distance_needs_two_colours():
    with pytest.raises(ValueError):
        colour_distance("#1f6f5c", "green")


def test_a_plain_logo_has_its_size():
    assert logo_size(picture((200, 100))) == (200, 100)
    assert logo_size(picture((64, 300), "JPEG")) == (64, 300)
    assert logo_size(picture((120, 90), "WEBP")) == (120, 90)
    assert logo_size(picture((50, 50), mode="RGBA")) == (50, 50)


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
@pytest.mark.parametrize("orientation, upright", [
    (1, (200, 100)), (2, (200, 100)), (3, (200, 100)), (4, (200, 100)),
    (5, (100, 200)), (6, (100, 200)), (7, (100, 200)), (8, (100, 200)),
])
def test_a_turned_logo_is_measured_upright(fmt, orientation, upright):
    """EXIF orientations 5-8 turn the picture a quarter, so its width and height swap; 1-4 only
    flip or turn it half way."""
    assert logo_size(picture((200, 100), fmt, orientation)) == upright


def test_the_size_comes_from_the_header_alone(monkeypatch):
    turned, wide = picture((200, 100), "JPEG", 6), picture((300, 40))
    monkeypatch.setattr(Image.Image, "load", lambda self, *args, **kwargs: pytest.fail("decoded"))
    assert logo_size(turned) == (100, 200)
    assert logo_size(wide) == (300, 40)


@pytest.mark.parametrize("data", [
    b"", b"not a picture", b"\x89PNG\r\n\x1a\n" + b"0" * 10, b"\xff\xd8\xff" + b"\0" * 20,
    b"RIFF\0\0\0\0WEBPVP8 ",
])
def test_what_cannot_be_read_has_no_size(data):
    assert logo_size(data) is None


def test_a_gif_is_not_a_logo_and_has_no_size():
    out = io.BytesIO()
    Image.new("RGB", (40, 40)).save(out, format="GIF")
    assert logo_size(out.getvalue()) is None


def test_a_broken_orientation_keeps_the_size_as_stored():
    """An EXIF block that cannot be read says nothing about the turn: the size as stored."""
    data = bytearray(picture((200, 100), "JPEG", 6))
    start = data.index(b"Exif\x00\x00") + 6
    data[start:start + 8] = b"\xff" * 8  # neither II nor MM: no byte order
    assert logo_size(bytes(data)) == (200, 100)


def test_the_upload_checks_the_size_logo_size_reads(monkeypatch):
    """3327: one reading of the header, shared by the upload's check and the stored height."""
    seen = []

    def measured(data):
        seen.append(data)
        return (5000, 10)

    monkeypatch.setattr(theming_forms, "logo_size", measured)
    data = picture((20, 10))
    form = AppearanceForm(files={"logo_upload": SimpleUploadedFile("l.png", data)})
    assert not form.is_valid()
    assert [error.code for error in form.errors.as_data()["logo_upload"]] == ["too_many_pixels"]
    assert seen == [data]


def test_a_turned_logo_over_4096_pixels_is_still_refused():
    data = picture((10, 5000), "JPEG", 6)  # 5000 wide when upright
    form = AppearanceForm(files={"logo_upload": SimpleUploadedFile("l.jpg", data)})
    assert not form.is_valid()
    assert [error.code for error in form.errors.as_data()["logo_upload"]] == ["too_many_pixels"]


# --- the stored logo height (Task 2; Ruling 3327) -------------------------------------------------

import importlib  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

from django.apps import apps as django_apps  # noqa: E402
from django.db import models  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, upload  # noqa: E402
from theming.admin import preview_appearance  # noqa: E402
from theming.models import LOOK, Appearance  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HEIGHT_MIGRATION = "theming.migrations.0031_logo_height"
GARBAGE_PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10


def stored_height() -> int:
    return Appearance.objects.values_list("logo_height", flat=True).get()


def test_the_height_is_the_servers_own():
    field = Appearance._meta.get_field("logo_height")
    assert isinstance(field, models.PositiveIntegerField)
    assert field.default == 0 and not field.editable and not field.null
    assert Appearance().logo_height == 0
    assert "logo_height" not in LOOK  # the logo's, not the look's


@pytest.mark.django_db
@pytest.mark.parametrize("data, height", [
    (picture((300, 90)), 90),
    (picture((90, 300), "JPEG"), 300),
    (picture((200, 60), "JPEG", 6), 200),  # upright it is 60 wide and 200 high
    (picture((64, 64), "WEBP"), 64),
    (GARBAGE_PNG, 0),  # accepted, as before; its height is not known
])
def test_saving_a_logo_stores_its_height(admin_client, data, height):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(logo_upload=upload(data))).status_code == 302
    assert stored_height() == height


@pytest.mark.django_db
def test_the_height_stays_until_the_logo_changes_or_goes(admin_client):
    Appearance.load()
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(picture((300, 90)))))
    admin_client.post(CHANGE_URL, form_data(accent="#a23b72"))
    assert stored_height() == 90
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(picture((300, 120)))))
    assert stored_height() == 120
    admin_client.post(CHANGE_URL, form_data(remove_logo="on"))
    appearance = Appearance.objects.get()
    assert appearance.logo is None and appearance.logo_height == 0


@pytest.mark.django_db
def test_a_new_logo_wins_over_remove_and_brings_its_height(admin_client):
    set_appearance(logo=picture((300, 90)), logo_type="image/png", logo_height=90)
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(picture((300, 150))), remove_logo="on"))
    assert stored_height() == 150


@pytest.mark.django_db
def test_the_cached_appearance_and_the_previews_carry_it():
    from django.core.cache import cache

    set_appearance(logo=picture((300, 90)), logo_type="image/png", logo_height=90)
    cache.clear()
    appearance = Appearance.load()
    assert "logo_height" not in appearance.get_deferred_fields()
    assert Appearance.load().logo_height == 90
    assert preview_appearance({}).logo_height == 90  # beside logo_dark_plate


def test_every_line_that_sets_a_logo_sets_its_height():
    """Every path that stores a logo (or removes it) sets its height beside its type and its
    plate: a scan of the app's code for an assignment to either, the fields' own declarations
    and the migrations left out."""
    found = set()
    for path in [*ROOT.glob("theming/*.py"), *ROOT.glob("signups/**/*.py")]:
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines):
            if re.search(r"\blogo_(type|dark_plate)\s*=(?!=)", line) and "models." not in line:
                found.add(str(path.relative_to(ROOT)))
                nearby = "\n".join(lines[max(0, number - 2):number + 3])
                assert "logo_height" in nearby, (path, number + 1, line)
    assert found == {"theming/forms.py", "theming/admin.py"}  # the form and the previews


# --- the migration (Ruling 3327) ------------------------------------------------------------------

def height_migration():
    return importlib.import_module(HEIGHT_MIGRATION)


def test_the_migration_comes_after_round_77s_and_fills_the_height():
    module = height_migration()
    assert module.Migration.dependencies == [("theming", "0030_logo_dark_plate")]
    add, fill = module.Migration.operations
    assert (type(add).__name__, add.model_name, add.name) == ("AddField", "appearance", "logo_height")
    assert isinstance(add.field, models.PositiveIntegerField) and add.field.default == 0
    assert not add.field.editable
    assert type(fill).__name__ == "RunPython" and fill.code is module.fill_logo_height
    assert fill.reverse_code is not None  # the step can be undone: the field goes with it


@pytest.mark.django_db
@pytest.mark.parametrize("logo, logo_type, height", [
    (picture((300, 90)), "image/png", 90),
    (picture((200, 60), "JPEG", 6), "image/jpeg", 200),  # turned: 200 high as shown
    (picture((200, 60), "JPEG", 3), "image/jpeg", 60),  # turned half way: as stored
    (GARBAGE_PNG, "image/png", 0),
    (None, "", 0),
])
def test_the_migration_measures_a_logo_already_saved(logo, logo_type, height):
    set_appearance(logo=logo, logo_type=logo_type)
    Appearance.objects.update(logo_height=0)  # as before the migration
    before = Appearance.objects.get().updated_at
    height_migration().fill_logo_height(django_apps, None)
    appearance = Appearance.objects.get()
    assert appearance.logo_height == height
    assert appearance.updated_at == before  # nothing else changes, not even the version


@pytest.mark.django_db
def test_the_height_migration_needs_no_row():
    Appearance.objects.all().delete()
    height_migration().fill_logo_height(django_apps, None)
    assert not Appearance.objects.exists()
