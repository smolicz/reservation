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


# --- look_check (Task 3; Rulings 3302-3308, 3323-3331) --------------------------------------------

import dataclasses  # noqa: E402
from datetime import date, datetime, timedelta  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from django.utils import timezone, translation  # noqa: E402
from django.utils.formats import date_format  # noqa: E402

from signups.models import SessionPicture  # noqa: E402
from tests.factories import make_session  # noqa: E402
from theming.look_check import Tip, look_check  # noqa: E402

ZURICH = ZoneInfo("Europe/Zurich")
NOW = datetime(2026, 12, 17, 10, 0, tzinfo=ZURICH)
SESSIONS = "/admin/signups/session/"
CONTACT_TEXT = ("Families cannot write to the club: there is no contact address. With one, every email "
                "says “Questions? Just reply to this email.”")
SECOND_TEXT = ("The second colour is close to the club colour, so it hardly shows. Pick one that stands "
               "apart, or leave it empty.")


def a_look(**values) -> Appearance:
    """An unsaved appearance that gives no tip, with ``values``."""
    fields = {"contact_email": "club@example.ch", **values}
    return Appearance(**fields)


def tips(appearance=None, now=NOW, **kwargs) -> list[Tip]:
    with translation.override("en"):
        return look_check(appearance if appearance is not None else a_look(), now, **kwargs)


def keys(found) -> list[str]:
    return [tip.key for tip in found]


def one(found, key) -> Tip:
    [tip] = [tip for tip in found if tip.key == key]
    return tip


def give_picture(session):
    return SessionPicture.objects.create(session=session, large=b"", small=b"", width=1600, height=900,
                                         small_width=640, small_height=360)


def test_a_tip_is_a_frozen_sentence_with_links():
    [tip] = tips(a_look(contact_email=""))
    assert isinstance(tip, Tip) and isinstance(tip.text, str) and isinstance(tip.links, tuple)
    assert all(isinstance(label, str) and href.startswith(("#id_", "/admin/")) for label, href in tip.links)
    with pytest.raises(dataclasses.FrozenInstanceError):
        tip.text = "other"


def test_a_look_without_a_cause_has_no_tip():
    assert tips() == []


def test_a_fresh_install_has_one_tip_the_contact():
    """3332: a fresh install shows one tip (3302)."""
    assert keys(tips(Appearance())) == ["contact"]


# 3302 / 3325 — no way to write to the club

@pytest.mark.parametrize("email", ["", "   "])
def test_no_contact_address_is_a_tip(email):
    tip = one(tips(a_look(contact_email=email)), "contact")
    assert tip.text == CONTACT_TEXT
    assert tip.links == (("Email for questions", "#id_contact_email"),)


def test_a_contact_address_is_no_tip():
    assert "contact" not in keys(tips(a_look(contact_email="club@example.ch")))


# 3303 / 3326 — a soft cover

def cover(width, height, style="band", **values) -> Appearance:
    return a_look(cover_width=width, cover_height=height, cover_style=style, **values)


@pytest.mark.parametrize("width, height, style, values", [
    (1199, 450, "band", {}), (800, 300, "tall", {}), (1000, 1000, "band", {}),  # square: as wide as high
    (640, 240, "beside", {}),  # beside without a welcome card is the band
])
def test_a_cover_narrower_than_1200_is_a_tip(width, height, style, values):
    tip = one(tips(cover(width, height, style, **values)), "cover")
    assert tip.text == (f"The cover picture is {width} pixels wide, so it looks soft on a laptop. "
                        "A landscape picture at least 1600 pixels wide stays sharp.")
    assert tip.links == (("Cover picture", "#id_cover_upload"),)


@pytest.mark.parametrize("width, height, style, values", [
    (0, 0, "band", {}),  # no cover
    (1200, 450, "band", {}), (1600, 600, "tall", {}),
    (900, 1200, "band", {}),  # a portrait cover can never be 1600 wide
    (640, 240, "beside", {"welcome_text": "Hello"}),  # small anyway
    (640, 240, "beside", {"logo_type": "image/png"}),
])
def test_a_wide_portrait_or_beside_cover_is_no_tip(width, height, style, values):
    assert "cover" not in keys(tips(cover(width, height, style, **values)))


# 3304 / 3327 — a soft logo

@pytest.mark.parametrize("logo_type, height, alone, need", [
    ("image/png", 79, False, 80), ("image/jpeg", 40, False, 80), ("image/webp", 1, False, 80),
    ("image/png", 111, True, 112), ("image/png", 80, True, 112),
])
def test_a_logo_lower_than_twice_its_shown_height_is_a_tip(logo_type, height, alone, need):
    tip = one(tips(a_look(logo_type=logo_type, logo_height=height, logo_alone=alone)), "logo")
    assert tip.text == (f"The logo is {height} pixels high, so it looks soft on sharp screens. "
                        f"Use one at least {need} pixels high.")
    assert tip.links == (("Logo", "#id_logo_upload"),)


@pytest.mark.parametrize("logo_type, height, alone", [
    ("image/png", 80, False), ("image/png", 112, True), ("image/jpeg", 2000, True),
    ("image/png", 0, False),  # a header that could not be read: not known
    ("", 40, False),  # no logo, whatever the row says
    ("image/svg+xml", 40, False),  # never uploaded: written some other way
])
def test_a_sharp_unknown_or_missing_logo_is_no_tip(logo_type, height, alone):
    assert "logo" not in keys(tips(a_look(logo_type=logo_type, logo_height=height, logo_alone=alone)))


# 3305 / 3328 — cards without pictures

def sessions(with_pictures, without, **values):
    for _ in range(with_pictures):
        give_picture(make_session(**values))
    for _ in range(without):
        make_session(**values)


@pytest.mark.django_db
def test_with_the_list_the_sessions_are_not_counted(django_assert_num_queries):
    sessions(0, 3)
    with django_assert_num_queries(0):
        assert "cards" not in keys(tips(a_look(layout="list"), timezone.now()))


@pytest.mark.django_db
def test_with_picture_cards_one_query_counts_them(django_assert_num_queries):
    sessions(1, 3)
    with django_assert_num_queries(1):
        found = tips(a_look(layout="cards"), timezone.now())
    tip = one(found, "cards")
    assert tip.text == ("3 of the 4 coming sessions have no picture, so their cards show a coloured "
                        "panel. Add pictures, or choose the list.")
    assert tip.links == (("Sessions", SESSIONS), ("Layout of the home page", "#id_layout"))


@pytest.mark.django_db
@pytest.mark.parametrize("with_pictures, without", [(0, 1), (1, 1)])
def test_one_session_without_a_picture_is_said_in_the_singular(with_pictures, without):
    sessions(with_pictures, without)
    tip = one(tips(a_look(layout="cards"), timezone.now()), "cards")
    assert tip.text == ("1 coming session has no picture, so its card shows a coloured panel. "
                        "Add a picture, or choose the list.")


@pytest.mark.django_db
@pytest.mark.parametrize("with_pictures, without, shown", [(0, 2, True), (2, 2, True), (3, 2, False),
                                                           (2, 1, False), (5, 0, False), (0, 0, False)])
def test_cards_are_a_tip_when_at_least_half_have_no_picture(with_pictures, without, shown):
    sessions(with_pictures, without)
    assert ("cards" in keys(tips(a_look(layout="cards"), timezone.now()))) is shown


@pytest.mark.django_db
def test_only_the_sessions_on_the_page_count_examples_included():
    now = timezone.now()
    sessions(1, 0)
    make_session(starts_at=now - timedelta(days=3))  # over
    make_session(cancelled_at=now)  # called off
    make_session(starts_at=now - timedelta(hours=1))  # under way: still on the page
    make_session(is_example=True)  # an example counts until it is removed
    tip = one(tips(a_look(layout="cards"), now), "cards")
    assert tip.text.startswith("2 of the 3 coming sessions have no picture")


@pytest.mark.django_db
def test_without_the_sessions_list_the_layout_alone():
    sessions(0, 1)
    tip = one(tips(a_look(layout="cards"), timezone.now(), sessions_link=False), "cards")
    assert tip.links == (("Layout of the home page", "#id_layout"),)


# 3306 / 3329 — a second colour that hides

@pytest.mark.parametrize("accent, second", [("#2a6f4e", "#2e7553"), ("#1f6f5c", "#1f6f5c"),
                                            ("#1f6f5c", "#1F6F5D")])
def test_a_second_colour_close_to_the_club_colour_is_a_tip(accent, second):
    tip = one(tips(a_look(accent=accent, second_colour=second)), "second_colour")
    assert tip.text == SECOND_TEXT
    assert tip.links == (("Second colour (optional)", "#id_second_colour"),)


@pytest.mark.parametrize("accent, second", [
    ("#1f6f5c", "#287a66"),  # 0.036: no tip
    ("#1f6f5c", ""), ("#1f6f5c", "  "),  # none
    ("#1f6f5c", "zzz"), ("green", "#1f6f5c"),  # written some other way: not a colour
    *((preset["accent"], preset["second_colour"]) for preset in PRESETS),
])
def test_a_second_colour_that_stands_apart_or_none_is_no_tip(accent, second):
    assert "second_colour" not in keys(tips(a_look(accent=accent, second_colour=second)))


# 3307 / 3330 — a long welcome

def test_a_welcome_longer_than_400_characters_is_a_tip():
    tip = one(tips(a_look(welcome_text="x" * 401)), "welcome")
    assert tip.text == ("The welcome text is 401 characters long; on a phone the sessions start further "
                        "down. Two or three sentences read best.")
    assert tip.links == (("Welcome text", "#id_welcome_text"),)


@pytest.mark.parametrize("text", [
    "x" * 400, "", "  " + "x" * 400 + "\n\n",  # the ends trimmed, as the form trims them
    "x" * 199 + "\r\n" + "x" * 200,  # a line break is one character, as the browser counts it
])
def test_a_welcome_of_400_characters_is_no_tip(text):
    assert "welcome" not in keys(tips(a_look(welcome_text=text)))


def test_line_breaks_count_once():
    tip = one(tips(a_look(welcome_text="x" * 200 + "\r\n" + "x" * 200)), "welcome")
    assert "is 401 characters long" in tip.text


# 3308 / 3331 — a notice that ended

def test_a_notice_whose_last_day_has_passed_is_a_tip():
    until = date(2026, 12, 16)
    tip = one(tips(a_look(notice_text="Summer break", notice_until=until)), "notice")
    with translation.override("en"):
        assert tip.text == f"This notice ended on {date_format(until)} and is no longer shown."
    assert tip.text == "This notice ended on Dec. 16, 2026 and is no longer shown."
    assert tip.links == (("Show until", "#id_notice_until"),)


@pytest.mark.parametrize("text, until", [
    ("Summer break", date(2026, 12, 17)),  # the last day is today: still shown
    ("Summer break", date(2027, 1, 5)), ("Summer break", None),
    ("", date(2026, 12, 1)), ("   ", date(2026, 12, 1)),  # no notice to end
])
def test_a_notice_still_shown_or_none_is_no_tip(text, until):
    assert "notice" not in keys(tips(a_look(notice_text=text, notice_until=until)))


def test_the_notice_ends_by_the_clubs_calendar():
    """Just after midnight in Zurich the 16th has passed, though it is still the 16th in UTC."""
    look = a_look(notice_text="Summer break", notice_until=date(2026, 12, 16))
    just_after = datetime(2026, 12, 17, 0, 30, tzinfo=ZURICH)
    just_before = datetime(2026, 12, 16, 23, 30, tzinfo=ZURICH)
    assert "notice" in keys(tips(look, just_after))
    assert "notice" not in keys(tips(look, just_before))


# the order (3301, 3323)

@pytest.mark.django_db
def test_every_tip_at_once_in_the_order_of_the_spec():
    sessions(0, 2)
    look = Appearance(
        contact_email="", cover_width=800, cover_height=300, logo_type="image/png", logo_height=40,
        layout="cards", accent="#2a6f4e", second_colour="#2e7553", welcome_text="x" * 500,
        notice_text="Summer break", notice_until=date(2000, 1, 1),
    )
    assert keys(tips(look, timezone.now())) == ["contact", "cover", "logo", "cards", "second_colour",
                                                "welcome", "notice"]


def test_the_tips_speak_the_active_language():
    look = a_look(contact_email="")
    with translation.override("de"):
        [tip] = look_check(look, NOW)
    with translation.override("en"):
        [english] = look_check(look, NOW)
    assert english.text == CONTACT_TEXT
    # The quoted line is the email's own, in the page's language (3325).
    with translation.override("de"):
        assert translation.gettext("Questions? Just reply to this email.") in tip.text
