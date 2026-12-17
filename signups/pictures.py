"""Checking, cleaning and shrinking uploaded session pictures.

Pictures are re-encoded from pixels, so no metadata (GPS, camera, date,
comments, colour profile) of the original file survives."""
import hashlib
import io
import math
import warnings
from dataclasses import dataclass

from django.conf import settings
from django.urls import reverse
from django.utils.timezone import localtime
from django.utils.translation import gettext as _
from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError

from signups.models import Session, SessionPicture
from theming.models import version_of
from theming.theme import Theme

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000  # PNG and WebP are decoded in full
MAX_JPEG_PIXELS = 120_000_000  # JPEGs are decoded at 1/2 to 1/8 scale (Ruling 28)
JPEG_FORMATS = ("JPEG", "MPO")  # phone JPEGs holding several pictures open as "MPO"
MIN_SIZE = (480, 270)
MAX_RATIO = 3  # no frame shows more than the centre 3:1 (Ruling 27)
LARGE = 1600
SMALL = 640

# Set once for the whole process: warnings.catch_warnings() is not thread-safe, and
# two uploads at once could leave these switched off (or on) for every thread.
# Our own pixel limits are stricter than Pillow's warning, and broken EXIF only
# means the picture is not turned.
warnings.filterwarnings("ignore", category=Image.DecompressionBombWarning)
warnings.filterwarnings("ignore", message="Corrupt EXIF data", category=UserWarning)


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


def too_big_file() -> PictureError:
    return PictureError(_("The picture can be at most 20 MB."), "too_big_file")


def too_many_pixels(limit: int = MAX_PIXELS) -> PictureError:
    return PictureError(
        _("The picture has too many pixels (at most %(megapixels)d megapixels).")
        % {"megapixels": limit // 1_000_000},
        "too_many_pixels",
    )


def bad_type() -> PictureError:
    return PictureError(_("Choose a JPEG, PNG or WebP picture."), "bad_type")


def kept_size(width: int, height: int) -> tuple[int, int]:
    """The part of a picture that is kept: at most MAX_RATIO times as wide as tall, or as tall as wide."""
    return min(width, MAX_RATIO * height), min(height, MAX_RATIO * width)


def decode_target(width: int, height: int) -> tuple[int, int]:
    """The smallest decoded size that still gives the large rendition all its pixels."""
    scale = min(1.0, LARGE / max(kept_size(width, height)))
    return max(1, math.ceil(width * scale)), max(1, math.ceil(height * scale))


def open_checked(data: bytes) -> Image.Image:
    """Open the picture and load its first frame, refusing bombs before decoding."""
    limit = MAX_JPEG_PIXELS if data[:3] == b"\xff\xd8\xff" else MAX_PIXELS
    try:
        im = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
        if im.width * im.height > limit:
            raise too_many_pixels(limit)
        im.seek(0)  # animated pictures keep their first frame
        if im.format in JPEG_FORMATS:
            # Decode at 1/2, 1/4 or 1/8 scale when that still covers the large
            # rendition: a 48 MP photo then needs a sixteenth of the memory.
            im.draft(im.mode, decode_target(im.width, im.height))
        im.load()
    except PictureError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        # The warning only arrives as an exception where warnings are made errors.
        raise too_many_pixels(limit) from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise bad_type() from None
    return im


def crop_to_ratio(im: Image.Image) -> Image.Image:
    """Cut a panorama (or a very tall picture) down to its centre 3:1."""
    width, height = kept_size(*im.size)
    if (width, height) == im.size:
        return im
    left, top = (im.width - width) // 2, (im.height - height) // 2
    return im.crop((left, top, left + width, top + height))


def has_alpha(im: Image.Image) -> bool:
    # "transparency" also marks a colour-key (tRNS) picture in RGB or L mode.
    return im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info


SIXTEEN_BIT = ("I", "I;16", "I;16L", "I;16B")


def to_8_bit(im: Image.Image) -> Image.Image:
    """16-bit greyscale scaled down; a plain convert would clip it to white.

    A transparent colour key is scaled the same way, so it still marks the same pixels."""
    key = im.info.get("transparency")
    grey = im.point(lambda value: value / 256).convert("L")
    grey.info.pop("transparency", None)
    if isinstance(key, int):
        grey.info["transparency"] = to_8_bit(Image.new(im.mode, (1, 1), key)).getpixel((0, 0))
    return grey


def turn_upright(im: Image.Image) -> Image.Image:
    try:
        ImageOps.exif_transpose(im, in_place=True)  # no copy when it is already upright
    except (SyntaxError, ValueError, TypeError, KeyError, OSError, Warning):
        pass  # unreadable EXIF: keep the picture as stored; the metadata is dropped anyway
    return im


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
        raise too_big_file()
    im = open_checked(data)
    im = turn_upright(im)
    # A reduced JPEG decode is never smaller than the stored size, which is never
    # below the minimum when the original is not, so checking here is exact.
    if im.width < MIN_SIZE[0] or im.height < MIN_SIZE[1]:
        raise PictureError(
            _("The picture is too small. It needs to be at least 480 × 270 pixels."), "too_small"
        )
    im = crop_to_ratio(im)
    icc = im.info.get("icc_profile")  # before any convert, which drops it
    if im.mode in ("RGB", "RGBA", "L", "LA", "CMYK"):
        # Shrink first, so flattening and colour conversion work on the small picture
        # (in place: a second full-size copy would double the memory used).
        im.thumbnail((LARGE, LARGE), Image.Resampling.LANCZOS)
    if im.mode in SIXTEEN_BIT:
        im = to_8_bit(im)
    if has_alpha(im):
        im = flatten_on_white(im)
    im = to_srgb(im, icc)
    if im.mode != "RGB":
        im = im.convert("RGB")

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


def process_upload(upload) -> ProcessedPicture | PictureError:
    """The processed picture, or why it cannot be used. Reads no file over the limit."""
    if upload.size > MAX_UPLOAD_BYTES:
        return too_big_file()
    try:
        return process(upload.read())
    except PictureError as error:
        return error


def save_picture(
    session: Session, processed: ProcessedPicture, *, description: str = "",
    focus: str = SessionPicture.Focus.MIDDLE,
) -> SessionPicture:
    """Store the picture as the session's only one (replacing any earlier)."""
    # Deferred: replacing a picture need not read the old one's bytes first.
    picture, _created = SessionPicture.objects.defer("large", "small").update_or_create(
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
    return str(version_of(updated_at))


def picture_url(public_id: str, size: str, updated_at) -> str:
    return reverse("session_picture", args=[public_id, size]) + "?v=" + picture_version(updated_at)


def picture_facts(session: Session) -> SessionPicture | None:
    """The session's picture without its bytes, or None.

    Never `session.picture`: that loads both renditions' bytes."""
    return SessionPicture.objects.defer("large", "small").filter(session_id=session.pk).first()


def large_picture_bytes(session: Session) -> bytes | None:
    """Only the large rendition's bytes, read on their own."""
    data = SessionPicture.objects.filter(session_id=session.pk).values_list("large", flat=True).first()
    return bytes(data) if data else None


# ---- The link card's address (Ruling 181) ----

# Raised whenever signups/link_card.py draws differently, so chat apps fetch the new card.
# 2: the place on its own line (Ruling 259). 3: an end on a later day names its day (Ruling
# 2927), an end at midnight is 24:00 (Ruling 2952c); raised by Ruling 2952b.
CARD_RENDERER = 3


def card_version(session: Session, theme: Theme) -> str:
    """Changes with everything the link card shows (§8.6): the session's title, times,
    place and example flag, the look (`theme.version` changes on every appearance save:
    colour, font, corners, cover and its focus, club name), the club name as drawn (a
    blank one is the installation's CLUB_NAME, which no save changes), the language and
    the renderer. Not with the description, capacity, fee or sign-ups."""
    parts = (
        session.title,
        localtime(session.starts_at).isoformat(),
        localtime(session.ends_at).isoformat(),
        session.place,
        str(session.is_example),
        str(theme.version),
        theme.club_name,
        settings.LANGUAGE_CODE,
        str(CARD_RENDERER),
    )
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:12]


def card_url(session: Session, theme: Theme) -> str:
    return reverse("session_card", args=[session.public_id, card_version(session, theme)])
