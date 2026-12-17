"""Round 77: a logo for every background (Rulings 3201, 3221-3225, 3250a-)."""
import ast
import importlib
import io
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from theming import fonts
from theming.logo import PLATE_SHARE, logo_needs_plate_on_dark

ROOT = Path(__file__).resolve().parent.parent
# The demo logo's three colours, as measured in the tour's file: a red disc with a white
# cross, and dark blue words, on a transparent background.
RED, WHITE, BLUE = (196, 30, 58), (255, 255, 255), (20, 60, 120)
CLEAR = (0, 0, 0, 0)


def encoded(image: Image.Image, fmt: str = "PNG", **options) -> bytes:
    out = io.BytesIO()
    image.save(out, format=fmt, **options)
    return out.getvalue()


def demo_logo(words=BLUE, disc=RED, cross=WHITE, size=(400, 160)) -> Image.Image:
    """The demo logo as drawn here: the disc and its cross, «FV» above «Sonnenberg»."""
    image = Image.new("RGBA", size, CLEAR)
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, 154, 154), fill=disc + (255,))
    draw.rectangle((62, 36, 98, 124), fill=cross + (255,))
    draw.rectangle((36, 62, 124, 98), fill=cross + (255,))
    draw.text((168, 24), "FV", font=fonts.load("figtree", "latin", 60, 800), fill=words + (255,))
    draw.text((168, 92), "Sonnenberg", font=fonts.load("figtree", "latin", 38, 800), fill=words + (255,))
    return image


def words_only(colour, size=(400, 160)) -> Image.Image:
    image = Image.new("RGBA", size, CLEAR)
    draw = ImageDraw.Draw(image)
    font = fonts.load("figtree", "latin", round(size[1] * 0.5), 800)
    draw.text((size[1] // 8, size[1] // 5), "FV Sonnenberg", font=font, fill=colour + (255,))
    return image


def blocks(width, height, rows) -> Image.Image:
    """``rows`` of (count, RGBA) filled pixel by pixel from the top left: exact shares."""
    image = Image.new("RGBA", (width, height), CLEAR)
    pixels = [colour for count, colour in rows for _ in range(count)]
    assert len(pixels) == width * height
    image.putdata(pixels)
    return image


# --- knowing a dark logo (Ruling 3221) ------------------------------------------------------------

def test_dark_words_on_a_transparent_background_get_the_plate():
    assert logo_needs_plate_on_dark(encoded(words_only(BLUE))) is True
    assert logo_needs_plate_on_dark(encoded(words_only((0, 0, 0)))) is True


def test_the_demo_logo_gets_the_plate():
    assert logo_needs_plate_on_dark(encoded(demo_logo())) is True


def test_a_white_logo_gets_none():
    assert logo_needs_plate_on_dark(encoded(words_only(WHITE))) is False
    # White words beside a light emblem: nothing of it is lost on dark.
    light = demo_logo(words=WHITE, disc=(240, 240, 240), cross=(250, 200, 40))
    assert logo_needs_plate_on_dark(encoded(light)) is False


def test_an_opaque_logo_brings_its_own_background():
    dark_on_white = demo_logo()
    flat = Image.new("RGBA", dark_on_white.size, WHITE + (255,))
    flat.alpha_composite(dark_on_white)
    assert logo_needs_plate_on_dark(encoded(flat)) is False  # RGBA, every pixel opaque
    assert logo_needs_plate_on_dark(encoded(flat.convert("RGB"))) is False
    navy = Image.new("RGB", (200, 100), BLUE)
    assert logo_needs_plate_on_dark(encoded(navy)) is False  # any colours


def test_a_jpeg_always_brings_its_own_background():
    navy = Image.new("RGB", (200, 100), BLUE)
    assert logo_needs_plate_on_dark(encoded(navy, "JPEG", quality=90)) is False
    assert logo_needs_plate_on_dark(encoded(demo_logo().convert("RGB"), "JPEG")) is False


@pytest.mark.parametrize("data", [
    b"", b"not a picture", b"\x89PNG\r\n\x1a\n" + b"0" * 10, b"GIF89a" + b"\0" * 20,
])
def test_what_cannot_be_drawn_gets_none(data):
    assert logo_needs_plate_on_dark(data) is False


def test_a_gif_is_not_a_logo_format():
    # The upload refuses it; a GIF written into the row some other way is not drawn.
    assert logo_needs_plate_on_dark(encoded(words_only(BLUE), "GIF")) is False


def test_nothing_but_transparency_gets_none():
    assert logo_needs_plate_on_dark(encoded(Image.new("RGBA", (200, 100), CLEAR))) is False


def test_a_logo_with_almost_no_transparency_brings_its_own_background():
    # Fewer than 2 % of its pixels transparent: a square logo with rounded corners, say.
    dark = BLUE + (255,)
    assert logo_needs_plate_on_dark(encoded(blocks(100, 100, [(199, CLEAR), (9801, dark)]))) is False
    assert logo_needs_plate_on_dark(encoded(blocks(100, 100, [(200, CLEAR), (9800, dark)]))) is True
    # Half transparent counts as transparent (alpha below 128), from 128 it is ink.
    faint = BLUE + (127,)
    assert logo_needs_plate_on_dark(encoded(blocks(100, 100, [(200, faint), (9800, dark)]))) is True
    almost = BLUE + (128,)
    assert logo_needs_plate_on_dark(encoded(blocks(100, 100, [(200, almost), (9800, dark)]))) is False


def test_a_little_dark_ink_on_much_transparency_gets_the_plate():
    """Pinned: the share is of the ink, not of the picture. A thin dark mark on a large
    transparent picture is all ink that a dark page loses."""
    image = Image.new("RGBA", (300, 200), CLEAR)
    ImageDraw.Draw(image).rectangle((140, 90, 149, 99), fill=BLUE + (255,))  # 100 of 60 000 pixels
    assert logo_needs_plate_on_dark(encoded(image)) is True


def test_the_threshold_is_half_of_the_ink():
    """Ruling 3250a: the plate when at least half of the ink reads below 3:1 on the dark card."""
    assert PLATE_SHARE == 0.5
    dark, light = BLUE + (255,), WHITE + (255,)
    exactly = blocks(100, 100, [(5000, CLEAR), (2500, dark), (2500, light)])
    assert logo_needs_plate_on_dark(encoded(exactly)) is True
    just_under = blocks(100, 100, [(5000, CLEAR), (2499, dark), (2501, light)])
    assert logo_needs_plate_on_dark(encoded(just_under)) is False


def test_what_the_share_of_ink_cannot_tell():
    """Known (Ruling 3250a): pixels do not say which ink is words. White words beside a red disc
    larger than them get the plate (the disc is 56 % of the ink), and black words beside a
    larger yellow disc get none (20 %)."""
    assert logo_needs_plate_on_dark(encoded(demo_logo(words=WHITE))) is True
    assert logo_needs_plate_on_dark(encoded(demo_logo(words=(0, 0, 0), disc=(250, 200, 40)))) is False


@pytest.mark.parametrize("ink, lost", [
    (RED, True),  # the demo's red reads at 2.76:1 on the dark card: a red logo gets the plate too
    ((106, 106, 106), True),  # 2.98:1
    ((107, 107, 107), False),  # 3.03:1
    ((0, 0, 0), True),  # darker than the card itself
])
def test_three_to_one_against_the_dark_card_decides_what_is_lost(ink, lost):
    image = blocks(100, 100, [(5000, CLEAR), (5000, ink + (255,))])
    assert logo_needs_plate_on_dark(encoded(image)) is lost


def test_a_wide_wordmark_is_judged_too():
    """Ruling 3250b: the icons' 3:1 limit on the shape (a sliver at 60 px) is not the plate's."""
    assert logo_needs_plate_on_dark(encoded(words_only(BLUE, size=(800, 100)))) is True
    assert logo_needs_plate_on_dark(encoded(words_only(WHITE, size=(800, 100)))) is False


def test_every_kind_of_transparency_is_read():
    words = words_only(BLUE)
    assert logo_needs_plate_on_dark(encoded(words, "WEBP", lossless=True)) is True
    assert logo_needs_plate_on_dark(encoded(words.convert("LA"))) is True  # grey and alpha
    paletted = words.quantize(8)  # a palette with a transparent entry (tRNS)
    assert paletted.mode == "P" and "transparency" in Image.open(io.BytesIO(encoded(paletted))).info
    assert logo_needs_plate_on_dark(encoded(paletted)) is True


def test_a_large_logo_is_shrunk_before_it_is_judged():
    big = words_only(BLUE, size=(4000, 1600))
    assert logo_needs_plate_on_dark(encoded(big, compress_level=9)) is True


def test_the_logo_module_needs_no_app_code():
    """3221: icons.py and logo.py share the opening of a logo without a cycle; the migration
    imports logo.py, so it imports neither the theme nor the models."""
    tree = ast.parse((ROOT / "theming/logo.py").read_text(encoding="utf-8"))
    imported = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    imported |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert imported <= {"io", "PIL", "theming.palette"}
    icons = (ROOT / "theming/icons.py").read_text(encoding="utf-8")
    assert "def open_logo" not in icons and "def _open_logo" not in icons
    assert "from theming.logo import" in icons


# --- stored once, and on the Theme (Rulings 3222, 3223) -------------------------------------------

from django.apps import apps as django_apps  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.db import models  # noqa: E402
from django.utils import timezone  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, upload  # noqa: E402
from theming.admin import preview_appearance  # noqa: E402
from theming.models import LOOK, Appearance  # noqa: E402
from theming.plans import make_plan  # noqa: E402
from theming.theme import current_theme, own_theme, theme_from  # noqa: E402

MIGRATION = "theming.migrations.0030_logo_dark_plate"
DARK_LOGO = encoded(demo_logo())
WHITE_LOGO = encoded(words_only(WHITE))


def stored():
    return Appearance.objects.values_list("logo_dark_plate", flat=True).get()


def test_the_field_is_the_servers_own():
    field = Appearance._meta.get_field("logo_dark_plate")
    assert isinstance(field, models.BooleanField)
    assert field.null and not field.editable and field.default is models.NOT_PROVIDED
    assert Appearance().logo_dark_plate is None  # not known: no plate
    # The club's logo, not its look (3222): no look, code, style or plan keeps it.
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge")


@pytest.mark.django_db
@pytest.mark.parametrize("logo, plate", [(DARK_LOGO, True), (WHITE_LOGO, False)])
def test_saving_a_logo_decides_its_plate(admin_client, logo, plate):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(logo_upload=upload(logo)))
    assert response.status_code == 302
    assert stored() is plate


@pytest.mark.django_db
def test_a_jpeg_and_a_logo_that_cannot_be_drawn_get_none(admin_client):
    Appearance.load()
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(encoded(demo_logo().convert("RGB"), "JPEG"))))
    assert stored() is False
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(b"\x89PNG\r\n\x1a\n" + b"0" * 10)))
    assert stored() is False


@pytest.mark.django_db
def test_the_plate_stays_until_the_logo_changes_or_goes(admin_client):
    Appearance.load()
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(DARK_LOGO)))
    admin_client.post(CHANGE_URL, form_data(accent="#a23b72", dark_mode="on"))
    assert stored() is True
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(WHITE_LOGO)))
    assert stored() is False
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(DARK_LOGO)))
    admin_client.post(CHANGE_URL, form_data(remove_logo="on"))
    appearance = Appearance.objects.get()
    assert appearance.logo is None and appearance.logo_type == "" and appearance.logo_dark_plate is None


@pytest.mark.django_db
def test_a_new_logo_wins_over_remove_and_brings_its_plate(admin_client):
    set_appearance(logo=WHITE_LOGO, logo_type="image/png", logo_dark_plate=False)
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(DARK_LOGO), remove_logo="on"))
    assert stored() is True


@pytest.mark.django_db
def test_the_cached_appearance_carries_it():
    set_appearance(logo=DARK_LOGO, logo_type="image/png", logo_dark_plate=True)
    cache.clear()
    appearance = Appearance.load()
    assert "logo_dark_plate" not in appearance.get_deferred_fields()
    assert Appearance.load().logo_dark_plate is True  # from the cache


@pytest.mark.django_db
@pytest.mark.parametrize("logo_type, flag, plate", [
    ("image/png", True, True), ("image/png", False, False), ("image/png", None, False),
    ("", True, False),  # no logo, whatever a row written elsewhere says
])
def test_the_theme_has_the_plate_only_with_a_logo(logo_type, flag, plate):
    appearance = set_appearance(logo_type=logo_type, logo_dark_plate=flag)
    assert theme_from(appearance).logo_plate is plate
    assert own_theme().logo_plate is plate and current_theme().logo_plate is plate


@pytest.mark.django_db
def test_a_planned_look_and_the_previews_keep_the_plate():
    from theming.models import SavedStyle

    set_appearance(logo=DARK_LOGO, logo_type="image/png", logo_dark_plate=True)
    style = SavedStyle.objects.create(name="Winter", **{**{name: getattr(Appearance.load(), name) for name in LOOK},
                                                          "accent": "#123456", "dark_mode": "on"})
    today = timezone.localdate()
    make_plan(style, today, today)
    cache.clear()
    assert current_theme().light.accent != own_theme().light.accent  # the plan is worn
    assert current_theme().logo_plate is True
    assert theme_from(preview_appearance({"dark_mode": "on"})).logo_plate is True


# --- the migration (Ruling 3222) ------------------------------------------------------------------

def migration():
    return importlib.import_module(MIGRATION)


def test_the_migration_adds_the_field_and_fills_it():
    module = migration()
    assert module.Migration.dependencies == [("theming", "0029_celebrate")]
    add, fill = module.Migration.operations[:2]
    assert (type(add).__name__, add.model_name, add.name) == ("AddField", "appearance", "logo_dark_plate")
    assert isinstance(add.field, models.BooleanField) and add.field.null and not add.field.editable
    assert type(fill).__name__ == "RunPython" and fill.code is module.fill_logo_dark_plate
    assert fill.reverse_code is not None  # the step can be undone: the field goes with it


@pytest.mark.django_db
@pytest.mark.parametrize("logo, logo_type, plate", [
    (DARK_LOGO, "image/png", True), (WHITE_LOGO, "image/png", False),
    (b"\x89PNG\r\n\x1a\n" + b"0" * 10, "image/png", False), (None, "", None),
])
def test_the_migration_decides_a_logo_already_saved(logo, logo_type, plate):
    set_appearance(logo=logo, logo_type=logo_type)
    Appearance.objects.update(logo_dark_plate=None)  # as before the migration
    before = Appearance.objects.get().updated_at
    migration().fill_logo_dark_plate(django_apps, None)
    appearance = Appearance.objects.get()
    assert appearance.logo_dark_plate is plate
    assert appearance.updated_at == before  # nothing else changes, not even the version


@pytest.mark.django_db
def test_the_migration_needs_a_row_no_more():
    Appearance.objects.all().delete()
    migration().fill_logo_dark_plate(django_apps, None)
    assert not Appearance.objects.exists()
