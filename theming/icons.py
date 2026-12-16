"""The home-screen icons: PNGs drawn per request from the saved appearance
(Rulings 126–128, 133; §8.4–8.7, 8.11).

With a logo: the logo on a white (light card) tile. Without one, or with one Pillow
cannot read: the club name's first letter, bold, in the club's heading font, on the club colour."""
import hashlib
import io
import math
import unicodedata

from django.conf import settings

from PIL import Image, ImageColor, ImageDraw, ImageOps

from theming import fonts
from theming.theme import Theme

# name: (size, shape). "full": an opaque square (iOS rounds it itself); "rounded": a
# rounded square with transparent corners; "maskable": an opaque square whose content
# stays inside the circle every launcher keeps.
ICONS = {
    "apple": (180, "full"),
    "icon-192": (192, "rounded"),
    "icon-512": (512, "rounded"),
    "maskable-512": (512, "maskable"),
}
# The content box, as parts of the size (§8.5).
BOX_WIDTH, BOX_HEIGHT = 0.70, 0.52
SAFE_DIAGONAL = 0.62  # maskable: inside Android's narrower circle (about 61 %)
CORNER_RADIUS = 0.22
MAX_LOGO_SCALE = 4.0  # a tiny logo stays crisp but small rather than blurry
LETTER_WEIGHT = 700
PROBE_SIZE = 400
SUPERSAMPLE = 4
MAX_LOGO_PIXELS = 16_000_000  # a logo stored before the upload limit may be bigger: not drawn
MAX_LOGO_ASPECT = 3  # wider than 3:1 or taller than 1:3 is a sliver at 60 px: the letter instead
SHRINK_TO = 4  # a logo is shrunk to at most this many times the icon size before it is converted
# Bump when the drawing changes, so that browsers and the server's cache draw the icons again.
ICONS_REVISION = 1
LOGO_FORMATS = ("PNG", "JPEG", "WEBP")
# Unreadable, damaged or too big; KeyError and TypeError come from broken EXIF. The
# warning is raised by Image.open itself where warnings are made errors (python -W error),
# before our own pixel check runs.
LOGO_ERRORS = (
    OSError, ValueError, SyntaxError, KeyError, TypeError,
    Image.DecompressionBombError, Image.DecompressionBombWarning,
)


def icons_version(theme: Theme) -> str:
    """One token for everything the icons depend on: the saved appearance, the installation
    name (drawn while the name field is blank), the site language (the manifest's), and the
    drawing code. It is in the icon URLs and the server's cache key."""
    parts = (str(theme.version), settings.CLUB_NAME, settings.LANGUAGE_CODE, str(ICONS_REVISION))
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()[:12]


def render_icon(theme: Theme, logo_bytes: bytes | None, kind: str) -> bytes:
    """One icon of ``ICONS`` as PNG bytes. ``logo_bytes`` is the stored logo, or None."""
    size, shape = ICONS[kind]
    image = None
    if logo_bytes:
        image = logo_tile(logo_bytes, theme.light.card, size, shape)
    if image is None:
        # theming.views serves the icons, so it is imported here, not at the top.
        from theming.views import first_letter

        image = letter_tile(
            first_letter(theme.club_name), fonts.stem_for(theme.heading_font),
            theme.light.accent, theme.light.on_accent, size, shape,
        )
    if shape == "rounded":
        image.putalpha(_rounded_mask(size))
    else:
        image = image.convert("RGB")
    out = io.BytesIO()
    image.save(out, format="PNG", compress_level=6)
    return out.getvalue()


def _fit(width: float, height: float, size: int, shape: str) -> float:
    """The largest scale at which something ``width`` × ``height`` fits the content box."""
    scale = min(BOX_WIDTH * size / width, BOX_HEIGHT * size / height)
    if shape == "maskable":
        scale = min(scale, SAFE_DIAGONAL * size / math.hypot(width, height))
    return scale


def _tile(colour: str, size: int) -> Image.Image:
    return Image.new("RGBA", (size, size), ImageColor.getrgb(colour) + (255,))


# ---- The logo ----

ORIENTATIONS = {
    2: Image.Transpose.FLIP_LEFT_RIGHT, 3: Image.Transpose.ROTATE_180,
    4: Image.Transpose.FLIP_TOP_BOTTOM, 5: Image.Transpose.TRANSPOSE,
    6: Image.Transpose.ROTATE_270, 7: Image.Transpose.TRANSVERSE, 8: Image.Transpose.ROTATE_90,
}


def _open_logo(data: bytes, size: int) -> Image.Image | None:
    """The logo's first frame, upright, in RGBA, shrunk early to at most SHRINK_TO times
    ``size`` on its longer side; None if Pillow cannot draw it, it has too many pixels, or
    it is a very wide or tall sliver."""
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
            if max(source.size) > MAX_LOGO_ASPECT * min(source.size):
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


def logo_tile(data: bytes, tile: str, size: int, shape: str) -> Image.Image | None:
    """The logo fitted to the content box and centred on the tile colour, never enlarged
    beyond MAX_LOGO_SCALE; None if the logo cannot be drawn."""
    logo = _open_logo(data, size)
    if logo is None:
        return None
    scale = min(_fit(logo.width, logo.height, size, shape), MAX_LOGO_SCALE)
    width, height = max(1, int(logo.width * scale)), max(1, int(logo.height * scale))
    logo = logo.resize((width, height), Image.Resampling.LANCZOS)
    image = _tile(tile, size)
    image.alpha_composite(logo, ((size - width) // 2, (size - height) // 2))
    return image


# ---- The letter ----

def _drawable(letter: str, stem: str) -> tuple[str, str, Image.Image]:
    """(letter, subset, ink at the probe size), with "?" in place of a letter the font
    lacks (it would draw the missing-glyph box) or one that draws nothing; its base letter
    ("Ō" gives "O") is tried first."""
    base = unicodedata.normalize("NFD", letter)[:1]  # "Ō" has no glyph in some files, "O" does
    for candidate in dict.fromkeys((letter, base)):
        if fonts.has_glyph(stem, candidate):
            subset = fonts.subset_of(candidate)
            ink = fonts.ink_mask(fonts.load(stem, subset, PROBE_SIZE, LETTER_WEIGHT), candidate)
            if ink is not None:
                return candidate, subset, ink
    return "?", "latin", fonts.ink_mask(fonts.load(stem, "latin", PROBE_SIZE, LETTER_WEIGHT), "?")


def _fits(ink: Image.Image, size: int, shape: str) -> bool:
    return _fit(ink.width, ink.height, size, shape) >= 1


def letter_tile(letter: str, stem: str, tile: str, colour: str, size: int, shape: str) -> Image.Image:
    """The letter's ink fitted to the content box and centred on the tile (§8.4): measured
    at a probe size, drawn again at the fitted size, never a scaled bitmap."""
    letter, subset, probe = _drawable(letter, stem)
    font_size = max(1, round(PROBE_SIZE * _fit(probe.width, probe.height, size, shape)))
    ink = fonts.ink_mask(fonts.load(stem, subset, font_size, LETTER_WEIGHT), letter)
    # Rounding and hinting can add a pixel: one size smaller until it is inside.
    while font_size > 1 and not _fits(ink, size, shape):
        font_size -= 1
        ink = fonts.ink_mask(fonts.load(stem, subset, font_size, LETTER_WEIGHT), letter)
    image = _tile(tile, size)
    image.paste(
        ImageColor.getrgb(colour) + (255,),
        ((size - ink.width) // 2, (size - ink.height) // 2),
        ink,
    )
    return image


# ---- Shapes ----

def _rounded_mask(size: int) -> Image.Image:
    """A rounded square, radius 22 % of the size, drawn at four times the size for a
    smooth edge; the corners are fully transparent (§8.7)."""
    big = size * SUPERSAMPLE
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, big - 1, big - 1), round(CORNER_RADIUS * big), fill=255
    )
    return mask.resize((size, size), Image.Resampling.LANCZOS)
