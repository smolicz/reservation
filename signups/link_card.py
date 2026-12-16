"""The link card: a 1200 × 630 JPEG that chat apps show as a session's link preview.

The club colour, the date tile, the title in the club's font and the time and place,
with the club's cover as a picture panel when there is one; light whatever the club's
dark mode (Rulings 178–183). It reuses the share picture's drawing code."""
import io
import threading
from dataclasses import dataclass, replace

from django.conf import settings
from django.core.cache import cache
from django.utils import translation
from django.utils.formats import date_format
from django.utils.timezone import localtime
from django.utils.translation import gettext as _
from PIL import Image, ImageDraw

from signups.share_picture import (
    TILE_EDGE, Box, _cropped, _draw_line, _fits, _radius, _rgb, _rounded, _tile, _title_advance,
    _title_options, _vertical, clean_text, cover_bytes, shorten, text_width, texts_for,
)
from theming.fonts import stem_for
from theming.palette import BLACK, UI_MIN, Palette, contrast, mix, step_until
from theming.theme import Theme

WIDTH, HEIGHT = 1200, 630
PAD = 56
# With a cover: the cover fills the right, the text column is on the left.
PANEL_X = 750
COLUMN_RIGHT = 710
# Without a cover: a block in the club colour on the left holds the tile.
BLOCK_WIDTH = 330
BLOCK_TEXT_X = 378
TILE_WIDTH, TILE_HEIGHT = 176, 196  # the date tile's own text sizes are made for this size
TILE_GAP = 28  # between the tile and the title
TILE_FRAME = 6  # the light tile's outline on a pale block: wide enough for a small preview
CLUB_SIZE, CLUB_WEIGHT = 30, 700
CLUB_GAP = 26  # under the club name
TITLE_SIZES = (64, 58, 52, 48)
TITLE_WEIGHT = 800  # as _title_options measures
TIME_SIZE, TIME_WEIGHT = 34, 500
TIME_GAP = 30  # above the time line
EXAMPLE_SIZE, EXAMPLE_WEIGHT = 26, 700
EXAMPLE_PAD = (18, 10)  # across, down
EXAMPLE_GAP = 24
EXAMPLE_FRAME = 3
# The poster's soft rings at 0.6 of their size, in the block's top right and bottom left:
# (centre x, centre y, radius, ring width; 0 for a disc).
RINGS = (
    (BLOCK_WIDTH - 42, 24, 150, 38),
    (BLOCK_WIDTH - 42, 24, 66, 0),
    (24, HEIGHT - 6, 102, 24),
)
RING_TINT = 0.09  # the share of the ink colour in the rings' colour
SUPERSAMPLE = 4  # the rings are drawn at four times the size, for smooth edges
# Baseline JPEG: some link preview fetchers handle progressive ones badly (§8.10).
QUALITIES = (88, 82, 76, 70)
MAX_BYTES = 300_000
CACHE_SECONDS = 24 * 60 * 60
# One draw at a time (gunicorn runs four threads): a burst of preview fetches draws a
# new card once, and no two threads use a font object at the same moment (§8.11).
_lock = threading.Lock()


@dataclass(frozen=True)
class CardTexts:
    """What the card says, cleaned for the font. Only what the session page shows
    publicly: never the fee, capacity, description, picture, link or counts (§8.8)."""

    club: str
    title: str
    time: str  # "14:00–16:30 · place"
    weekday: str
    day: str
    month: str
    example: str


def card_texts(session, stem: str, theme: Theme) -> CardTexts:
    """The card's texts in the installation's language (Ruling 183), cleaned for the
    font ``stem`` (Ruling 162), with the club name of ``theme``."""
    texts = texts_for(session, stem)
    with translation.override(settings.LANGUAGE_CODE):
        hours = "{start}–{end}".format(
            start=date_format(localtime(session.starts_at), "H:i"),
            end=date_format(localtime(session.ends_at), "H:i"),
        )
        example = _("Example") if session.is_example else ""
    return CardTexts(
        club=clean_text(theme.club_name, stem),
        title=texts.title,
        time=clean_text(" · ".join(part for part in (hours, texts.place) if part), stem),
        weekday=texts.weekday,
        day=texts.day,
        month=texts.month,
        example=clean_text(example, stem),
    )


@dataclass(frozen=True)
class CardLayout:
    cover: bool
    text_x: int  # the club name, the time line and the badge start here
    club_line: str
    club_baseline: int
    tile: Box
    title_x: int
    title_size: int
    title_lines: tuple[str, ...]
    title_baselines: tuple[int, ...]
    time_line: str
    time_baseline: int
    example_line: str
    example_box: Box | None
    example_baseline: int
    top: int  # of the text stack
    bottom: int


def _columns(cover: bool) -> tuple[int, int, int]:
    """(text x, title x, right edge of the text)."""
    if cover:
        return PAD, PAD + TILE_WIDTH + TILE_GAP, COLUMN_RIGHT
    return BLOCK_TEXT_X, BLOCK_TEXT_X, WIDTH - PAD


def _arrange(texts: CardTexts, stem: str, cover: bool, title_size: int, title_lines,
             example_line: str | None = None) -> CardLayout:
    """The text stack, centred vertically: the club name, the title (beside the tile
    when there is a cover), the time line and the example badge."""
    text_x, title_x, right = _columns(cover)
    width = right - text_x
    club_line = shorten(texts.club, _fits(stem, CLUB_SIZE, CLUB_WEIGHT, width))
    time_line = shorten(texts.time, _fits(stem, TIME_SIZE, TIME_WEIGHT, width))
    if example_line is None:
        example_line = texts.example
    title_lines = tuple(title_lines)

    # Laid out from y 0, then moved down to centre the whole stack. `bottom` is the
    # lowest point so far: None before the first piece, so no gap goes above it.
    bottom, club_baseline = None, 0
    if club_line:
        club_cap, club_descent, _umlaut = _vertical(stem, CLUB_SIZE, CLUB_WEIGHT)
        club_baseline = club_cap
        bottom = club_baseline + club_descent
    row_top = 0 if bottom is None else bottom + CLUB_GAP
    cap, descent, _umlaut = _vertical(stem, title_size, TITLE_WEIGHT)
    advance = _title_advance(stem, title_size)
    block = cap + (len(title_lines) - 1) * advance if title_lines else 0
    # Beside the tile, as on the poster: a title shorter than the tile sits in its middle
    # (capitals to the last baseline); a taller one starts level with it.
    title_top = row_top + max(0, (TILE_HEIGHT - block) // 2) if cover else row_top
    baselines = tuple(title_top + cap + index * advance for index in range(len(title_lines)))
    if baselines:
        bottom = baselines[-1] + descent
    if cover:
        bottom = max(bottom or 0, row_top + TILE_HEIGHT)
    time_cap, time_descent, _umlaut = _vertical(stem, TIME_SIZE, TIME_WEIGHT)
    time_baseline = (0 if bottom is None else bottom + TIME_GAP) + time_cap
    bottom = time_baseline + time_descent

    example_box, example_baseline = None, 0
    if example_line:
        example_cap, example_descent, _umlaut = _vertical(stem, EXAMPLE_SIZE, EXAMPLE_WEIGHT)
        across, down = EXAMPLE_PAD
        box_top = bottom + EXAMPLE_GAP
        example_baseline = box_top + down + example_cap
        box_width = round(text_width(example_line, stem, EXAMPLE_SIZE, EXAMPLE_WEIGHT)) + 2 * across
        example_box = (text_x, box_top, text_x + box_width, example_baseline + example_descent + down)
        bottom = example_box[3]

    shift = (HEIGHT - bottom) // 2
    if cover:
        tile = (PAD, row_top + shift, PAD + TILE_WIDTH, row_top + shift + TILE_HEIGHT)
    else:  # in the middle of the block
        left, top = (BLOCK_WIDTH - TILE_WIDTH) // 2, (HEIGHT - TILE_HEIGHT) // 2
        tile = (left, top, left + TILE_WIDTH, top + TILE_HEIGHT)
    if example_box:
        left, top, box_right, box_bottom = example_box
        example_box = (left, top + shift, box_right, box_bottom + shift)
    return CardLayout(
        cover=cover,
        text_x=text_x,
        club_line=club_line,
        club_baseline=club_baseline + shift,
        tile=tile,
        title_x=title_x,
        title_size=title_size,
        title_lines=title_lines,
        title_baselines=tuple(baseline + shift for baseline in baselines),
        time_line=time_line,
        time_baseline=time_baseline + shift,
        example_line=example_line,
        example_box=example_box,
        example_baseline=example_baseline + shift if example_line else 0,
        top=shift,
        bottom=bottom + shift,
    )


def card_layout(texts: CardTexts, stem: str, cover: bool) -> CardLayout:
    """Where everything goes (§8.3). Every title option fits the card's height, so the
    title takes the best one: whole words at the largest size that needs at most three
    lines, else hyphenated, else "…". A badge that does not fit is dropped (§8.9)."""
    _text_x, title_x, right = _columns(cover)
    size, lines = _title_options(texts.title, stem, right - title_x, sizes=TITLE_SIZES)[0][0]
    arranged = _arrange(texts, stem, cover, size, lines)
    box = arranged.example_box
    if box and (box[2] > right or arranged.top < PAD):
        arranged = _arrange(texts, stem, cover, size, lines, example_line="")
    return arranged


# ---- Drawing ----

def _block(image: Image.Image, palette: Palette) -> None:
    """No cover: the left in the club colour, with the poster's soft rings."""
    image.paste(_rgb(palette.accent), (0, 0, BLOCK_WIDTH, HEIGHT))
    layer = Image.new("L", (BLOCK_WIDTH * SUPERSAMPLE, HEIGHT * SUPERSAMPLE), 0)
    rings = ImageDraw.Draw(layer)
    for x, y, r, width in RINGS:
        box = [value * SUPERSAMPLE for value in (x - r, y - r, x + r, y + r)]
        if width:
            rings.ellipse(box, outline=255, width=width * SUPERSAMPLE)
        else:
            rings.ellipse(box, fill=255)
    ring = _rgb(mix(palette.on_accent, palette.accent, RING_TINT))
    image.paste(ring, (0, 0, BLOCK_WIDTH, HEIGHT), layer.reduce(SUPERSAMPLE))


def _light_tile(image: Image.Image, draw, texts: CardTexts, box: Box, stem: str, palette: Palette,
                radius: int) -> None:
    """The date tile on the block: light, so it shows on the club colour, with its date
    in the club colour as text (the club colour itself unless that is too light to read
    on the tile). On a pale block, where the light tile alone hardly shows, its outline
    is twice as wide and has 3:1 against the block (as a control's edge has on a page)."""
    if contrast(palette.bg, palette.accent) >= UI_MIN:
        _tile(image, draw, texts, box, stem, palette, radius, fill=palette.bg, ink=palette.link)
        return
    frame = step_until(palette.edge, BLACK, [palette.accent], UI_MIN)
    grow = TILE_FRAME - TILE_EDGE  # outside the tile: the tile itself keeps its size
    left, top, right, bottom = box
    _rounded(image, (left - grow, top - grow, right + grow, bottom + grow), radius + grow, frame)
    _tile(image, draw, texts, box, stem, replace(palette, edge=frame), radius, fill=palette.bg, ink=palette.link)


def card_image(texts: CardTexts, lay: CardLayout, stem: str, palette: Palette, radius: int,
               cover: Image.Image | None) -> Image.Image:
    """``cover`` is the cover already cut to the panel, or None (then ``lay`` is the
    layout without a cover)."""
    image = Image.new("RGB", (WIDTH, HEIGHT), _rgb(palette.bg))
    draw = ImageDraw.Draw(image)
    if cover is not None:
        image.paste(cover, (PANEL_X, 0))
        _tile(image, draw, texts, lay.tile, stem, palette, radius)
    else:
        _block(image, palette)
        _light_tile(image, draw, texts, lay.tile, stem, palette, radius)
    if lay.club_line:
        _draw_line(draw, lay.text_x, lay.club_baseline, lay.club_line, stem, CLUB_SIZE, CLUB_WEIGHT,
                   palette.muted)
    for line, baseline in zip(lay.title_lines, lay.title_baselines):
        _draw_line(draw, lay.title_x, baseline, line, stem, lay.title_size, TITLE_WEIGHT, palette.text)
    _draw_line(draw, lay.text_x, lay.time_baseline, lay.time_line, stem, TIME_SIZE, TIME_WEIGHT, palette.text)
    if lay.example_box:
        # Framed in ink, as on the share picture.
        left, top, right, bottom = lay.example_box
        _rounded(image, lay.example_box, radius, palette.text)
        inner = (left + EXAMPLE_FRAME, top + EXAMPLE_FRAME, right - EXAMPLE_FRAME, bottom - EXAMPLE_FRAME)
        _rounded(image, inner, max(radius - EXAMPLE_FRAME, 0), palette.bg)
        _draw_line(draw, left + EXAMPLE_PAD[0], lay.example_baseline, lay.example_line, stem,
                   EXAMPLE_SIZE, EXAMPLE_WEIGHT, palette.text)
    return image


def _cover_panel(theme: Theme) -> Image.Image | None:
    """The club cover cut to the panel by its focus; None without a cover or when the
    stored bytes cannot be drawn."""
    if theme.cover is None:
        return None
    data = cover_bytes()
    if not data:
        return None
    return _cropped(data, (WIDTH - PANEL_X, HEIGHT), theme.cover.focus, 0.5)


def picture(session, theme: Theme, cover: bool = True) -> Image.Image:
    """The card before encoding, in the look of ``theme``: the one its version was
    computed from. With ``cover`` False, the layout without the cover."""
    # "Standard" is each device's own letters, which the server does not have (Ruling 117).
    stem = stem_for(theme.font)
    texts = card_texts(session, stem, theme)
    panel = _cover_panel(theme) if cover else None
    lay = card_layout(texts, stem, panel is not None)
    # The light palette whatever the club's dark mode (§8.5).
    return card_image(texts, lay, stem, theme.light, _radius(theme), panel)


def _jpeg(image: Image.Image, quality: int) -> bytes:
    image.info = {}  # no ICC profile, no comment
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=quality, subsampling=0, optimize=True)
    return out.getvalue()


def _encoded(image: Image.Image) -> bytes:
    """The best quality that stays under MAX_BYTES, else the lowest."""
    for quality in QUALITIES:
        data = _jpeg(image, quality)
        if len(data) <= MAX_BYTES:
            break
    return data


def draw(session, theme: Theme) -> bytes:
    """The link card as JPEG bytes (§8.10), in the look of ``theme``. A cover so busy that
    the card stays too big at every quality gives way to the layout without it."""
    data = _encoded(picture(session, theme))
    if len(data) > MAX_BYTES and theme.cover is not None:
        data = _encoded(picture(session, theme, cover=False))
    return data


def card_bytes(session, theme: Theme, version: str) -> bytes:
    """The card under ``version`` (the one ``theme`` gives), drawn once and kept a day.
    The caller reads the session and the theme before this takes the lock."""
    key = f"link-card:{session.public_id}:{version}"
    data = cache.get(key)
    if data is None:
        with _lock:
            data = cache.get(key)  # drawn by another thread while this one waited
            if data is None:
                data = draw(session, theme)
                cache.set(key, data, CACHE_SECONDS)
    return data
