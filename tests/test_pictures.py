import io
import re
import warnings

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from django.urls import reverse
from PIL import Image, ImageCms

from signups import pictures
from signups.models import Session, SessionPicture
from signups.pictures import PictureError, picture_url, picture_version, process, save_picture
from tests.factories import jpeg_bytes, make_picture, make_session

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def english(settings):
    settings.LANGUAGE_CODE = "en"


def png_bytes(size, mode="RGB", colour=None, **save_kwargs) -> bytes:
    out = io.BytesIO()
    Image.new(mode, size, colour).save(out, format="PNG", **save_kwargs)
    return out.getvalue()


def open_jpeg(data: bytes) -> Image.Image:
    im = Image.open(io.BytesIO(data))
    assert im.format == "JPEG"
    return im


def gps_exif() -> Image.Exif:
    ex = Image.Exif()
    gps = ex.get_ifd(0x8825)
    gps[1] = "N"
    gps[2] = (47.0, 22.0, 1.0)
    return ex


# --- what survives processing -------------------------------------------------

def test_location_and_other_metadata_never_survive():
    xmp = b"<x:xmpmeta>secret-xmp-payload</x:xmpmeta>"
    data = jpeg_bytes((3000, 2000), exif=gps_exif(), comment=b"secret place", xmp=xmp)
    assert b"Exif" in data and b"secret place" in data and xmp in data  # the test picture really carries them
    result = process(data)
    for blob, size in ((result.large, (1600, 1067)), (result.small, (640, 427))):
        im = open_jpeg(blob)
        assert im.size == size
        assert dict(im.getexif()) == {}
        assert b"Exif" not in blob
        assert b"secret place" not in blob
        assert b"secret-xmp-payload" not in blob
        assert b"\xff\xfe" not in blob  # no COM segment
        assert not {"exif", "comment", "icc_profile", "xmp"} & set(im.info)
    assert (result.width, result.height) == (1600, 1067)
    assert (result.small_width, result.small_height) == (640, 427)


def test_phone_jpegs_with_several_pictures_are_accepted():
    # Phones write "MPO" files, which Pillow reports as format MPO, not JPEG.
    buffer = io.BytesIO()
    first = Image.new("RGB", (1200, 800), "#2a9d8f")
    first.save(buffer, format="MPO", save_all=True, append_images=[Image.new("RGB", (300, 200), "red")])
    assert Image.open(io.BytesIO(buffer.getvalue())).format == "MPO"
    result = process(buffer.getvalue())
    assert open_jpeg(result.large).size == (1200, 800)


def test_orientation_turns_the_picture_upright():
    ex = Image.Exif()
    ex[0x0112] = 6
    result = process(jpeg_bytes((1200, 800), exif=ex))
    assert open_jpeg(result.large).size == (800, 1200)  # never enlarged
    assert open_jpeg(result.small).size == (427, 640)
    assert (result.width, result.height) == (800, 1200)


def test_small_pictures_are_never_enlarged():
    result = process(jpeg_bytes((800, 450)))
    assert open_jpeg(result.large).size == (800, 450)
    assert open_jpeg(result.small).size == (640, 360)


def test_transparency_is_flattened_onto_white():
    im = Image.new("RGBA", (800, 450), (0, 0, 0, 0))
    im.paste((200, 0, 0, 255), (400, 0, 800, 450))
    out = io.BytesIO()
    im.save(out, format="PNG")
    result = open_jpeg(process(out.getvalue()).large)
    assert result.getpixel((5, 5)) == pytest.approx((255, 255, 255), abs=3)
    assert result.getpixel((600, 200))[0] > 180


def test_animated_pictures_keep_their_first_frame():
    frames = [Image.new("RGB", (800, 450), colour) for colour in ("#ff0000", "#0000ff")]
    out = io.BytesIO()
    frames[0].save(out, format="WEBP", save_all=True, append_images=frames[1:], duration=100)
    assert Image.open(io.BytesIO(out.getvalue())).n_frames == 2
    pixel = open_jpeg(process(out.getvalue()).large).getpixel((10, 10))
    assert pixel[0] > 200 and pixel[2] < 60


def junk_exif_pictures():
    png, webp = io.BytesIO(), io.BytesIO()
    Image.new("RGB", (800, 450), "#2a9d8f").save(png, format="PNG", exif=b"this is not exif")
    Image.new("RGB", (800, 450), "#2a9d8f").save(webp, format="WEBP", exif=b"this is not exif")
    return png.getvalue(), webp.getvalue()


@pytest.mark.parametrize("data", junk_exif_pictures(), ids=["png", "webp"])
def test_broken_exif_is_ignored_not_an_error(data):
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # Pillow's "Corrupt EXIF data" must not leak
        result = process(data)
    assert open_jpeg(result.large).size == (800, 450)


# --- colour -------------------------------------------------------------------

def tagged_jpeg(icc: bytes) -> bytes:
    return jpeg_bytes((800, 450), icc_profile=icc)


def test_a_colour_profile_is_converted_to_srgb(monkeypatch):
    calls = []
    real = ImageCms.profileToProfile

    def spy(*args, **kwargs):
        calls.append(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(pictures.ImageCms, "profileToProfile", spy)
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    data = tagged_jpeg(profile)
    assert "icc_profile" in Image.open(io.BytesIO(data)).info
    result = process(data)
    assert len(calls) == 1 and calls[0]["outputMode"] == "RGB"
    for blob in (result.large, result.small):
        assert "icc_profile" not in open_jpeg(blob).info


def test_a_junk_colour_profile_does_not_fail_the_upload():
    result = process(tagged_jpeg(b"this is not a colour profile"))
    assert open_jpeg(result.large).size == (800, 450)
    assert "icc_profile" not in open_jpeg(result.large).info


def test_a_picture_without_profile_skips_the_conversion(monkeypatch):
    monkeypatch.setattr(pictures.ImageCms, "profileToProfile", lambda *a, **k: pytest.fail("converted"))
    process(jpeg_bytes((800, 450)))


# --- modes --------------------------------------------------------------------

def cmyk_jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("CMYK", (800, 450), (0, 100, 100, 0)).save(out, format="JPEG")
    return out.getvalue()


def palette_png() -> bytes:
    im = Image.new("P", (800, 450), 0)
    im.putpalette([255, 0, 0] * 256)
    out = io.BytesIO()
    im.save(out, format="PNG", transparency=0)
    return out.getvalue()


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(palette_png(), id="P with transparency"),
        pytest.param(png_bytes((800, 450), "LA", (100, 128)), id="LA"),
        pytest.param(png_bytes((800, 450), "L", 100), id="L"),
        pytest.param(cmyk_jpeg(), id="CMYK"),
        pytest.param(png_bytes((800, 450), "I;16", 30000), id="16-bit"),
    ],
)
def test_every_mode_becomes_an_rgb_jpeg(data):
    result = process(data)
    for blob in (result.large, result.small):
        assert open_jpeg(blob).mode == "RGB"


def test_16_bit_grey_is_scaled_not_clipped():
    result = process(png_bytes((800, 450), "I;16", 32768))
    assert open_jpeg(result.large).getpixel((10, 10)) == pytest.approx((128, 128, 128), abs=3)


def test_colour_key_transparency_is_flattened_onto_white():
    im = Image.new("RGB", (800, 450), (200, 0, 0))
    im.paste((0, 0, 0), (0, 0, 400, 450))
    out = io.BytesIO()
    im.save(out, format="PNG", transparency=(0, 0, 0))
    assert "transparency" in Image.open(io.BytesIO(out.getvalue())).info
    result = open_jpeg(process(out.getvalue()).large)
    assert result.getpixel((10, 10)) == pytest.approx((255, 255, 255), abs=3)
    assert result.getpixel((600, 200))[0] > 180


# --- errors -------------------------------------------------------------------

def gif_bytes() -> bytes:
    out = io.BytesIO()
    Image.new("P", (800, 450)).save(out, format="GIF")
    return out.getvalue()


BAD_TYPE = "Choose a JPEG, PNG or WebP picture."
TOO_MANY = "The picture has too many pixels (at most 40 megapixels)."
TOO_MANY_JPEG = "The picture has too many pixels (at most 120 megapixels)."


def jpeg_claiming(width: int, height: int) -> bytes:
    """A small JPEG whose header claims another size, to test limits without the memory."""
    data = bytearray(jpeg_bytes((640, 480)))
    sof = data.index(b"\xff\xc0")  # baseline frame header: length, precision, height, width
    data[sof + 5:sof + 7] = height.to_bytes(2, "big")
    data[sof + 7:sof + 9] = width.to_bytes(2, "big")
    return bytes(data)


@pytest.mark.parametrize(
    "data, code, message",
    [
        pytest.param(b"x" * (20 * 1024 * 1024 + 1), "too_big_file", "The picture can be at most 20 MB.", id="20 MB + 1"),
        pytest.param(gif_bytes(), "bad_type", BAD_TYPE, id="gif"),
        pytest.param(b"just some text", "bad_type", BAD_TYPE, id="text"),
        pytest.param(jpeg_bytes((1200, 800))[:3000], "bad_type", BAD_TYPE, id="truncated"),
        pytest.param(
            jpeg_bytes((479, 300)), "too_small",
            "The picture is too small. It needs to be at least 480 × 270 pixels.", id="too small",
        ),
        pytest.param(png_bytes((9000, 5000), "1"), "too_many_pixels", TOO_MANY, id="45 MP"),
        pytest.param(png_bytes((20000, 10000), "1"), "too_many_pixels", TOO_MANY, id="bomb"),
        pytest.param(jpeg_claiming(12000, 11000), "too_many_pixels", TOO_MANY_JPEG, id="132 MP JPEG"),
    ],
)
def test_errors_give_their_message_and_code(data, code, message):
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # no Pillow warning may leak out
        with pytest.raises(PictureError) as error:
            process(data)
    assert error.value.code == code
    assert str(error.value) == message


def test_the_size_in_pixels_is_checked_before_decoding(monkeypatch):
    data = png_bytes((9000, 5000), "1")
    monkeypatch.setattr(Image.Image, "load", lambda self: pytest.fail("decoded"))
    with pytest.raises(PictureError) as error:
        process(data)
    assert error.value.code == "too_many_pixels"


@pytest.mark.filterwarnings("ignore::PIL.Image.DecompressionBombWarning")  # pytest resets the module's filter
def test_a_jpeg_too_big_in_pixels_is_refused_before_decoding(monkeypatch):
    data = jpeg_claiming(12000, 11000)
    monkeypatch.setattr(Image.Image, "load", lambda self: pytest.fail("decoded"))
    with pytest.raises(PictureError) as error:
        process(data)
    assert error.value.code == "too_many_pixels"


# --- large and odd pictures (review round 4) -------------------------------

def grey_jpeg(size) -> bytes:
    out = io.BytesIO()
    Image.new("L", size, 90).save(out, format="JPEG", quality=70)
    return out.getvalue()


def test_a_48_megapixel_phone_photo_is_decoded_at_reduced_scale(monkeypatch):
    """Ruling 28: big JPEGs are decoded just above the stored size, not in full."""
    from PIL import JpegImagePlugin

    decoded = []
    real_load = JpegImagePlugin.JpegImageFile.load

    def load(self):
        result = real_load(self)
        decoded.append(self.size)
        return result

    monkeypatch.setattr(JpegImagePlugin.JpegImageFile, "load", load)
    result = process(grey_jpeg((8000, 6000)))
    assert (result.width, result.height) == (1600, 1200)
    assert (result.small_width, result.small_height) == (640, 480)
    assert decoded and decoded[0] == (2000, 1500)  # an eighth of the pixels


def test_reduced_decoding_respects_a_sideways_photo():
    ex = Image.Exif()
    ex[0x0112] = 6
    out = io.BytesIO()
    Image.new("RGB", (6000, 4000), "#336699").save(out, format="JPEG", exif=ex, quality=60)
    result = process(out.getvalue())
    assert (result.width, result.height) == (1067, 1600)


@pytest.mark.parametrize(
    "size, large, small",
    [
        ((10000, 500), (1500, 500), (640, 213)),  # cropped to 3:1 around the centre
        ((500, 10000), (500, 1500), (213, 640)),
        ((3000, 1000), (1600, 533), (640, 213)),  # exactly 3:1: unchanged
    ],
)
def test_very_wide_or_tall_pictures_are_cropped_to_three_to_one(size, large, small):
    """Ruling 27: no frame shows more than the centre 3:1, so the rest is not kept."""
    result = process(grey_jpeg(size))
    assert (result.width, result.height) == large
    assert (result.small_width, result.small_height) == small


def test_a_cropped_panorama_keeps_its_centre():
    im = Image.new("RGB", (9000, 600), "#0000ff")
    im.paste((255, 0, 0), (0, 0, 2000, 600))  # red only at the far left
    im.paste((0, 255, 0), (3600, 0, 5400, 600))  # green in the middle
    out = io.BytesIO()
    im.save(out, format="PNG")
    result = open_jpeg(process(out.getvalue()).large).convert("RGB")
    assert result.size == (1600, 533)
    r, g, b = result.getpixel((800, 266))
    assert g > 200 and r < 60
    assert all(result.getpixel((x, 266))[0] < 60 for x in (5, 800, 1594))  # no red left


def test_sixteen_bit_grey_with_a_transparent_colour_keeps_its_greys():
    im = Image.new("I;16", (800, 450), 117 * 257)
    im.paste(5 * 257, (0, 0, 100, 100))  # the colour key
    out = io.BytesIO()
    im.save(out, format="PNG", transparency=5 * 257)
    result = open_jpeg(process(out.getvalue()).large).convert("L")
    assert abs(result.getpixel((400, 300)) - 117) <= 3
    assert result.getpixel((10, 10)) >= 250


def test_processing_leaves_the_process_wide_warning_filters_alone(monkeypatch):
    """Two uploads at once (gunicorn threads) must not switch warnings off for good."""
    # warnings.catch_warnings swaps the filters of the whole process, not one thread;
    # the filters are set once when the module loads instead.
    monkeypatch.setattr(pictures, "warnings", None)
    process(junk_exif_pictures()[0])  # Pillow warns "Corrupt EXIF data"
    process(png_bytes((9000, 4000), "1"))  # 36 MP: above Pillow's own warning size for its limit


# --- storing ------------------------------------------------------------------

def test_replacing_a_picture_does_not_read_the_old_bytes():
    session = make_session()
    make_picture(session)
    new = process(jpeg_bytes((800, 600)))
    with CaptureQueriesContext(connection) as ctx:
        save_picture(session, new)
    for q in ctx.captured_queries:
        assert not re.search(r'"signups_sessionpicture"\."(large|small)"', q["sql"].split("SET")[0]
                             if q["sql"].startswith("UPDATE") else q["sql"]), q["sql"]

def test_saving_twice_keeps_one_row_and_replaces_the_bytes():
    session = make_session()
    first = save_picture(session, process(jpeg_bytes((1200, 800), colour="#ff0000")), description="Red")
    second = save_picture(
        session, process(jpeg_bytes((800, 600), colour="#0000ff")), focus=SessionPicture.Focus.TOP
    )
    assert SessionPicture.objects.count() == 1
    stored = SessionPicture.objects.get(session=session)
    assert bytes(stored.large) == second.large != first.large
    assert (stored.width, stored.height) == (800, 600)
    assert stored.focus == "top" and stored.description == ""
    assert stored.updated_at > first.updated_at


def test_deleting_the_session_deletes_the_picture():
    session = make_session()
    make_picture(session)
    session.delete()
    assert SessionPicture.objects.count() == 0


def test_model_basics():
    session = make_session(title="Forest afternoon")
    picture = make_picture(session)
    assert str(picture) == "Forest afternoon"
    assert picture.object_position == "center"
    picture.focus = "top"
    assert picture.object_position == "center top"
    picture.focus = "bottom"
    assert picture.object_position == "center bottom"
    assert [label for _value, label in SessionPicture.Focus.choices] == ["Top", "Middle", "Bottom"]


def test_picture_url_carries_the_version():
    session = make_session()
    picture = make_picture(session)
    url = picture_url(session.public_id, "small", picture.updated_at)
    stamp = picture.updated_at
    assert url == f"/s/{session.public_id}/picture/small.jpg?v={int(stamp.timestamp())}{stamp.microsecond:06d}"


def test_pictures_saved_within_one_second_get_different_versions():
    """A year-long cache must never serve the picture that was replaced a moment ago."""
    from datetime import datetime, timezone as tz

    first = datetime(2027, 3, 6, 10, 0, 0, 1, tzinfo=tz.utc)
    second = first.replace(microsecond=999_999)
    assert picture_version(first) != picture_version(second)
    assert picture_version(first) == "1804327200000001"


def test_the_old_version_is_not_cached_after_a_replacement(client):
    session = make_session()
    old = make_picture(session)
    new = make_picture(session, size=(1600, 900))
    stale = client.get(picture_url(session.public_id, "small", old.updated_at))
    assert stale["Cache-Control"] == "no-cache"
    assert stale.content == bytes(new.small)


# --- the view -----------------------------------------------------------------

@pytest.fixture
def pictured():
    session = make_session()
    return session, make_picture(session)


@pytest.mark.parametrize("size", ["small", "large"])
def test_view_serves_each_size(client, pictured, size):
    session, picture = pictured
    response = client.get(picture_url(session.public_id, size, picture.updated_at))
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert response.content == bytes(getattr(picture, size))
    assert response["Cache-Control"] == "public, max-age=31536000, immutable"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Security-Policy"] == "default-src 'none'"


def test_view_does_not_cache_without_the_right_version(client, pictured):
    session, _picture = pictured
    url = reverse("session_picture", args=[session.public_id, "small"])
    assert client.get(url)["Cache-Control"] == "no-cache"
    assert client.get(url + "?v=1")["Cache-Control"] == "no-cache"


def test_view_loads_one_query_with_only_the_requested_column(client, pictured):
    session, _picture = pictured
    with CaptureQueriesContext(connection) as context:
        client.get(reverse("session_picture", args=[session.public_id, "small"]))
    picture_queries = [q["sql"] for q in context.captured_queries if "signups_sessionpicture" in q["sql"]]
    assert len(picture_queries) == 1
    assert '"small"' in picture_queries[0] and '"large"' not in picture_queries[0]


def test_view_404s(client, pictured):
    session, _picture = pictured
    other = make_session()
    assert client.get(reverse("session_picture", args=[session.public_id, "huge"])).status_code == 404
    assert client.get(reverse("session_picture", args=["nope", "small"])).status_code == 404
    assert client.get(reverse("session_picture", args=[other.public_id, "small"])).status_code == 404


def test_view_works_for_head_and_refuses_post(client, pictured):
    session, _picture = pictured
    url = reverse("session_picture", args=[session.public_id, "small"])
    assert client.head(url).status_code == 200
    assert client.post(url).status_code == 405


def test_cancelled_sessions_still_serve_their_picture(client):
    session = make_session(cancelled_at=timezone.now())
    make_picture(session)
    assert client.get(reverse("session_picture", args=[session.public_id, "large"])).status_code == 200
