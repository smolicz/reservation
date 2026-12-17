"""Checks for the uploaded club logo, its size as shown (Ruling 3327), its opening for the
pictures the server draws, and whether it needs a plate on a dark page (Rulings 3221, 3260a).
Pillow and the palette only: the icons and two migrations import it."""
import io
import struct

from PIL import Image, ImageChops, ImageFilter

from theming.palette import DARK_CARD, UI_MIN, contrast

MAX_LOGO_BYTES = 300 * 1024
MAX_LOGO_PIXELS = 16_000_000  # a logo stored before the upload limit may be bigger: not drawn
MAX_LOGO_ASPECT = 2  # wider than 2:1 or taller than 1:2 is a sliver at 60 px: the letter instead (Ruling 3607)
SHRINK_TO = 4  # a logo is shrunk to at most this many times the icon size before it is converted
LOGO_FORMATS = ("PNG", "JPEG", "WEBP")
# Unreadable, damaged or too big; KeyError, TypeError and struct.error come from broken EXIF
# (struct.error from a block that ends inside its TIFF header, Ruling 3352a). The warning is
# raised by Image.open itself where warnings are made errors (python -W error), before our own
# pixel check runs.
LOGO_ERRORS = (
    OSError, ValueError, SyntaxError, KeyError, TypeError, struct.error,
    Image.DecompressionBombError, Image.DecompressionBombWarning,
)
ORIENTATIONS = {
    2: Image.Transpose.FLIP_LEFT_RIGHT, 3: Image.Transpose.ROTATE_180,
    4: Image.Transpose.FLIP_TOP_BOTTOM, 5: Image.Transpose.TRANSPOSE,
    6: Image.Transpose.ROTATE_270, 7: Image.Transpose.TRANSVERSE, 8: Image.Transpose.ROTATE_90,
}
# The plate on dark pages (Rulings 3221, 3250a, 3250b, 3260a).
PLATE_PROBE = 64  # judged as opened for a 64 px icon: shrunk to at most about 256 px
INK_ALPHA = 128  # from this alpha a pixel is ink; below it the page shows through
PLATE_TRANSPARENT = 0.02  # fewer of its pixels transparent: the logo has a background of its own
PLATE_OUTLINE = 2  # ink this many pixels or fewer from the page is the logo's outline
PLATE_SHARE = 0.5  # the plate when at least this share of the outline is lost on the dark card


def sniff_image_type(data: bytes) -> str | None:
    """Return the MIME type of a PNG, JPEG or WebP file from its first bytes."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def logo_size(data: bytes) -> tuple[int, int] | None:
    """The logo's width and height as shown, upright, read from its header alone: no pixel is
    decoded (Ruling 3327). EXIF orientations 5 to 8 turn it a quarter, so they swap the two; an
    orientation that cannot be read leaves the size as stored. A PNG's EXIF after its pixels is
    not in the header and is not read. None if the header is not a PNG, JPEG or WebP one that
    Pillow can read. The upload's check and the stored height both use it."""
    try:
        with Image.open(io.BytesIO(data), formats=LOGO_FORMATS) as header:
            width, height = header.size
            exif = header.info.get("exif")
    except LOGO_ERRORS:
        return None
    orientation = None
    if exif:
        try:
            tags = Image.Exif()
            tags.load(exif)
            orientation = tags.get(0x0112)
        except LOGO_ERRORS:
            pass
    return (height, width) if orientation in (5, 6, 7, 8) else (width, height)


def open_logo(data: bytes, size: int, *, any_shape: bool = False) -> Image.Image | None:
    """The logo's first frame, upright, in RGBA, shrunk early to at most SHRINK_TO times
    ``size`` on its longer side; None if Pillow cannot draw it, it has too many pixels, or
    it is a very wide or tall sliver (unless ``any_shape``: the icons' limit, not the plate's)."""
    try:
        with Image.open(io.BytesIO(data), formats=LOGO_FORMATS) as source:
            # Pillow's own limit (None: no limit), checked here rather than by turning its
            # warning into an error: warnings.catch_warnings() is not thread-safe (see
            # signups.pictures).
            limit = Image.MAX_IMAGE_PIXELS
            if limit and source.width * source.height > limit:
                return None
            if source.width * source.height > MAX_LOGO_PIXELS:
                return None
            if not any_shape and max(source.size) > MAX_LOGO_ASPECT * min(source.size):
                return None
            orientation = source.getexif().get(0x0112)
            source.seek(0)
            target = SHRINK_TO * size
            if source.format == "JPEG":  # the decoder itself skips most of the work
                longer = max(source.size)
                source.draft(None, tuple(max(1, target * side // longer) for side in source.size))
            source.load()
            image = source
            if source.mode not in ("RGB", "RGBA", "L", "LA"):
                image = source.convert("RGBA")  # the other modes cannot all be reduced
            factor = max(image.size) // target
            if factor > 1:
                image = image.reduce(factor)
            if orientation in ORIENTATIONS:
                image = image.transpose(ORIENTATIONS[orientation])
            return image.convert("RGBA")
    except LOGO_ERRORS:
        return None


def logo_needs_plate_on_dark(data: bytes) -> bool:
    """Whether the logo sits on a white plate on dark pages (Rulings 3201, 3221, 3260a): a logo
    the page shows through (at least 2 % of its pixels below alpha 128) whose outline reads
    below 3:1 on the dark card for at least half of it. The outline is the ink (the pixels from
    alpha 128) within 2 px of a transparent pixel: what the page meets. Ink inside it, a cross on
    a disc or the letters on a badge's ring, keeps its own background on any page. False for a
    logo that cannot be drawn, one with a background of its own (a JPEG always) and one with a
    light outline. Decided once, when the logo is saved."""
    image = open_logo(data, PLATE_PROBE, any_shape=True)
    if image is None:
        return False
    pixels = image.width * image.height
    page = image.getchannel("A").point(lambda alpha: 255 if alpha < INK_ALPHA else 0)
    transparent = page.histogram()[255]
    if transparent < PLATE_TRANSPARENT * pixels or transparent == pixels:
        return False
    # Ink with a transparent pixel in the square around it; the picture's own border is not
    # the page (3260h).
    near = page.filter(ImageFilter.MaxFilter(2 * PLATE_OUTLINE + 1))
    image.putalpha(ImageChops.darker(near, ImageChops.invert(page)))  # 255 on the outline, else 0
    outline = lost = 0
    # (count, RGBA) for each colour, never None at this limit: each colour of the outline once.
    for count, (red, green, blue, on_outline) in image.getcolors(pixels):
        if on_outline:
            outline += count
            if contrast("#%02x%02x%02x" % (red, green, blue), DARK_CARD) < UI_MIN:
                lost += count
    # At 3:1 no colour is lost on both the dark card and white (16.1:1 apart, more than 3 × 3),
    # so a plate for at least half of the outline never hides more of it than it rescues.
    return bool(outline) and lost >= PLATE_SHARE * outline
