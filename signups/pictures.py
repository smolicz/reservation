"""Checking, cleaning and shrinking uploaded session pictures.

Pictures are re-encoded from pixels, so no metadata (GPS, camera, date,
comments, colour profile) of the original file survives."""
import io
import warnings
from dataclasses import dataclass

from django.urls import reverse
from django.utils.translation import gettext as _
from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError

from signups.models import Session, SessionPicture

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000
MIN_SIZE = (480, 270)
LARGE = 1600
SMALL = 640


class PictureError(ValueError):
    """An upload that cannot be used. `str(error)` is meant for the organiser."""

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ProcessedPicture:
    large: bytes
    small: bytes
    width: int
    height: int
    small_width: int
    small_height: int


def too_many_pixels() -> PictureError:
    return PictureError(_("The picture has too many pixels (at most 40 megapixels)."), "too_many_pixels")


def bad_type() -> PictureError:
    return PictureError(_("Choose a JPEG, PNG or WebP picture."), "bad_type")


def open_checked(data: bytes) -> Image.Image:
    """Open the picture and load its first frame, refusing bombs before decoding."""
    try:
        with warnings.catch_warnings():
            # We apply our own, stricter limit right below.
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            # Phone JPEGs holding several pictures are detected as "MPO", so
            # the format is not checked a second time.
            im = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
            if im.width * im.height > MAX_PIXELS:
                raise too_many_pixels()
            im.seek(0)  # animated pictures keep their first frame
            im.load()
    except PictureError:
        raise
    except Image.DecompressionBombError:
        raise too_many_pixels() from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise bad_type() from None
    return im


def has_alpha(im: Image.Image) -> bool:
    # "transparency" also marks a colour-key (tRNS) picture in RGB or L mode.
    return im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info


def to_8_bit(im: Image.Image) -> Image.Image:
    """16-bit greyscale scaled down; a plain convert would clip it to white."""
    return im.point(lambda value: value / 256).convert("L")


def turn_upright(im: Image.Image) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)  # "Corrupt EXIF data"
            return ImageOps.exif_transpose(im)
    except (SyntaxError, ValueError, TypeError, KeyError, OSError):
        return im  # unreadable EXIF: keep the picture as stored; the metadata is dropped anyway


def flatten_on_white(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    background = Image.new("RGB", im.size, "white")
    background.paste(im, mask=im.getchannel("A"))
    return background


def to_srgb(im: Image.Image, icc: bytes | None) -> Image.Image:
    if icc:
        try:
            return ImageCms.profileToProfile(
                im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGB"
            )
        except Exception:
            pass  # a broken profile must not fail the upload: use the colours as they are
    return im


def encode(im: Image.Image, quality: int) -> bytes:
    # Pillow copies info["comment"] into the JPEG unless told otherwise.
    im.info = {}
    out = io.BytesIO()
    im.save(out, format="JPEG", quality=quality, optimize=True, progressive=True)
    return out.getvalue()


def process(data: bytes) -> ProcessedPicture:
    if len(data) > MAX_UPLOAD_BYTES:
        raise PictureError(_("The picture can be at most 10 MB."), "too_big_file")
    im = open_checked(data)
    im = turn_upright(im)
    if im.width < MIN_SIZE[0] or im.height < MIN_SIZE[1]:
        raise PictureError(
            _("The picture is too small. It needs to be at least 480 × 270 pixels."), "too_small"
        )
    icc = im.info.get("icc_profile")  # before any convert, which drops it
    if has_alpha(im):
        im = flatten_on_white(im)
    im = to_srgb(im, icc)
    if im.mode in ("I", "I;16", "I;16L", "I;16B"):
        im = to_8_bit(im)
    if im.mode != "RGB":
        im = im.convert("RGB")

    # Shrink in place: a second full-size copy would double the memory used.
    large = im
    large.thumbnail((LARGE, LARGE), Image.Resampling.LANCZOS)
    small = large.copy()
    small.thumbnail((SMALL, SMALL), Image.Resampling.LANCZOS)
    return ProcessedPicture(
        large=encode(large, 82),
        small=encode(small, 80),
        width=large.width,
        height=large.height,
        small_width=small.width,
        small_height=small.height,
    )


def save_picture(
    session: Session, processed: ProcessedPicture, *, description: str = "",
    focus: str = SessionPicture.Focus.MIDDLE,
) -> SessionPicture:
    """Store the picture as the session's only one (replacing any earlier)."""
    picture, _created = SessionPicture.objects.update_or_create(
        session=session,
        defaults={
            "large": processed.large,
            "small": processed.small,
            "width": processed.width,
            "height": processed.height,
            "small_width": processed.small_width,
            "small_height": processed.small_height,
            "description": description,
            "focus": focus,
        },
    )
    return picture


def picture_version(updated_at) -> str:
    """Changes with every saved picture, to the microsecond.

    Browsers keep a picture for a year, so a replacement must never reuse an address,
    even one made within the same second."""
    return str(int(updated_at.timestamp()) * 1_000_000 + updated_at.microsecond)


def picture_url(public_id: str, size: str, updated_at) -> str:
    return reverse("session_picture", args=[public_id, size]) + "?v=" + picture_version(updated_at)
