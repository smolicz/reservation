"""The share picture: a 1080 × 1350 PNG of a session for chats, feeds and print.

Drawn per request with Pillow in the club's self-hosted font and light colours
(Rulings 116–123)."""
import io
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache, partial

from django.conf import settings
from django.http import Http404, HttpResponse
from django.utils import translation
from django.utils.formats import date_format
from django.utils.text import slugify
from django.utils.timezone import localtime
from django.utils.translation import gettext as _
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageOps

from signups.links import session_url
from signups.pictures import large_picture_bytes, picture_facts
from signups.poster import _session_for
from signups.qr import qr_image
from signups.templatetags.daywords import time_range_plain
# The font code is shared with the home-screen icons; FONT_DIR stays importable from here.
from theming.fonts import FONT_DIR, STANDARD_STEM, SUBSET_RANGES, font_runs, has_glyph, stem_for
from theming.fonts import load as _font
from theming.models import Appearance
from theming.palette import Palette, mix
from theming.theme import Theme, club_name, current_theme

WIDTH, HEIGHT = 1080, 1350
PAD = 64
CONTENT_WIDTH = WIDTH - 2 * PAD  # 952
# Tried in this order until everything above the sign-up block ends by BOTTOM_LIMIT (§8.5).
PICTURE_HEIGHTS = (600, 520, 440)
TITLE_SIZES = (76, 68, 62, 56)
TITLE_LINES = 3
TITLE_LEADING = 1.16  # at least: lines also clear a capital umlaut under a descender
TILE_WIDTH, TILE_HEIGHT = 176, 196
TITLE_X = PAD + TILE_WIDTH + 32  # 272
TITLE_WIDTH = WIDTH - PAD - TITLE_X  # 744
FACTS_GAP = 40
FACTS_SIZE = 38
FACTS_LEADING = 1.45
EXAMPLE_SIZE = 32
EXAMPLE_GAP = 32
EXAMPLE_PAD = (22, 14)  # across, down
BOTTOM_LIMIT = 1030
# The sign-up block never moves: the QR code at the bottom right, the words beside it.
QR_SIZE = 232
QR_X, QR_Y = WIDTH - PAD - QR_SIZE, HEIGHT - PAD - QR_SIZE  # 784, 1054
SIGN_UP_TOP = 1090
SIGN_UP_WIDTH = QR_X - 40 - PAD  # 680
SIGN_UP_SIZE = 52
SIGN_UP_GAP = 22
LINK_SIZE = 34
LINK_LEADING = 1.3
# Weights as the pages use them (Ruling 117).
TITLE_WEIGHT = 800
FACTS_WEIGHT = 500
EXAMPLE_WEIGHT = 700
SIGN_UP_WEIGHT = 800
LINK_WEIGHT = 500

# The club plate on the picture, the date tile, the club name when there is no picture.
PLATE_X = PLATE_Y = 48
PLATE_PAD = (28, 18)  # across, down
PLATE_SIZE = 34
PLATE_WEIGHT = 700
PLATE_WIDTH = WIDTH - 2 * PLATE_X  # 984
TILE_TEXT = ((30, 700), (88, 800), (30, 600))  # weekday, day, month: (size, weight)
TILE_GAP = 18
TILE_EDGE = 3  # the site's 1.5 px outline, at the picture's scale
WEEKDAY_TRACKING = 0.06  # em, as the site spaces the weekday
CLUB_SIZES = (88, 76, 64, 52)
CLUB_WEIGHT = 800
FOCUS_ANCHORS = {"top": 0.0, "middle": 0.5, "bottom": 1.0}
SUPERSAMPLE = 4  # shapes are drawn at four times the size, for smooth edges

ELLIPSIS = "…"
TRIM = " ,;:.-‐–—·/"  # not left in front of "…"


# ---- Text the fonts can draw (Ruling 118) ----

DROPPED_CATEGORIES = {"Cc", "Cf", "Cs", "Co"}
# Hyphens no file has, drawn as the hyphen-minus every file has (Ruling 162).
HYPHENS = {"\u2010": "-", "\u2011": "-"}


def clean_text(text: str, stem: str = STANDARD_STEM) -> str:
    """The text as the font ``stem`` can draw it (Rulings 118, 162): NFC, every kind
    of space a plain one, without control and format characters (zero-width joiners,
    soft hyphens); "‐" and "‑" as "-"; a character the font lacks as its compatibility
    form when the font has all of that ("‼" as "!!"), else left out (emoji, other
    scripts); no doubled spaces. The pages still show the text as typed."""
    text = unicodedata.normalize("NFC", text)
    kept = []
    for char in text:
        if char.isspace():
            kept.append(" ")
        elif unicodedata.category(char) in DROPPED_CATEGORIES:
            continue
        elif char in HYPHENS:
            kept.append(HYPHENS[char])
        elif has_glyph(stem, char):
            kept.append(char)
        else:
            form = unicodedata.normalize("NFKC", char)
            if form != char and all(has_glyph(stem, part) for part in form):
                kept.append(form)
    return " ".join("".join(kept).split())


# ---- Fonts ----

def text_width(text: str, stem: str, size: int, weight: int) -> float:
    return sum(_font(stem, subset, size, weight).getlength(run) for subset, run in font_runs(text))


@lru_cache(maxsize=256)
def _vertical(stem: str, size: int, weight: int) -> tuple[int, int, int]:
    """(cap height, descender depth, height of a capital umlaut): text is placed by
    what the eye sees, not by the font's line box."""
    font = _font(stem, SUBSET_RANGES[0][0], size, weight)
    return (
        -font.getbbox("H", anchor="ls")[1],
        font.getbbox("gjpqy", anchor="ls")[3],
        -font.getbbox("ÄÖÜ", anchor="ls")[1],
    )


def _title_advance(stem: str, size: int) -> int:
    """Baseline to baseline: never so tight that an "Ü" touches a "g" above it."""
    _cap, descent, umlaut = _vertical(stem, size, TITLE_WEIGHT)
    return max(round(size * TITLE_LEADING), descent + umlaut + 4)


# ---- Lines ----

Fits = Callable[[str], bool]
VOWELS = set("aeiouy")
KEPT_TOGETHER = {"ch", "ck", "ph", "th", "sh", "sc", "qu", "gh"}


def _fits(stem: str, size: int, weight: int, width: float) -> Fits:
    return lambda text: text_width(text, stem, size, weight) <= width


def _pieces(text: str) -> list[tuple[str, bool]]:
    """The text between break opportunities, each with whether a space comes before it.
    A line may break at a space and after a hyphen inside a word."""
    pieces = []
    for word in text.split(" "):
        if word:
            parts = re.split(r"(?<=[-\u2010])(?=\w)", word)
            pieces += [(part, index == 0) for index, part in enumerate(parts)]
    return pieces


def _is_vowel(char: str) -> bool:
    return unicodedata.normalize("NFD", char)[:1].lower() in VOWELS


def _syllable_break(word: str, at: int) -> bool:
    """A rough German and English rule: between two consonants that are not kept
    together ("Nachmit-tag", "Bastel-nachmittag"), or before the one consonant
    between two vowels ("Na-tur")."""
    before, after = word[at - 1], word[at]
    if not (before.isalpha() and after.isalpha()):
        return False
    if not _is_vowel(before) and not _is_vowel(after):
        return (before + after).lower() not in KEPT_TOGETHER
    following = word[at + 1:at + 2]
    return _is_vowel(before) and not _is_vowel(after) and bool(following) and _is_vowel(following)


def _hyphenate(word: str, fits: Fits) -> tuple[str, str]:
    """(head with "-", rest) for a word wider than the line: as much as fits,
    at a syllable when one is near the end of that."""
    low, high, most = 1, len(word) - 1, 1
    while low <= high:
        middle = (low + high) // 2
        if fits(word[:middle] + "-"):
            most, low = middle, middle + 1
        else:
            high = middle - 1
    for at in range(most, max(2, int(most * 0.6)) - 1, -1):
        if len(word) - at >= 3 and _syllable_break(word, at):
            return word[:at] + "-", word[at:]
    while most > 1 and unicodedata.category(word[most]) == "Mn":
        most -= 1  # a mark stays with its letter
    return word[:most] + "-", word[most:]


def _wrap(text: str, fits: Fits, hyphenate: bool) -> list[str] | None:
    """Lines filled greedily. A piece wider than a whole line is hyphenated, or,
    without `hyphenate`, the text does not fit (None)."""
    lines, line = [], ""
    for piece, spaced in _pieces(text):
        candidate = line + (" " if spaced and line else "") + piece
        if fits(candidate):
            line = candidate
            continue
        if line:
            lines.append(line)
        line = piece
        while not fits(line):
            if not hyphenate or len(line) < 2:
                return None
            head, line = _hyphenate(line, fits)
            lines.append(head)
    if line:
        lines.append(line)
    return lines


def _balanced(text: str, measure: Callable[[str], float], width: float) -> list[str] | None:
    """Whole-word lines of about equal length, as CSS `text-wrap: balance` makes them:
    the narrowest width that needs no more lines than the full width does."""
    lines = _wrap(text, lambda line: measure(line) <= width, hyphenate=False)
    if lines is None or len(lines) < 2:
        return lines
    low, high = 1, int(width)
    while low < high:
        middle = (low + high) // 2
        trial = _wrap(text, lambda line: measure(line) <= middle, hyphenate=False)
        if trial is not None and len(trial) <= len(lines):
            high = middle
        else:
            low = middle + 1
    return _wrap(text, lambda line: measure(line) <= low, hyphenate=False)


def _with_ellipsis(text: str, fits: Fits) -> str:
    """As much of the text as fits with "…" after it, ending at a word when that
    loses little."""
    low, high, most = 0, len(text), 0
    while low <= high:
        middle = (low + high) // 2
        if fits(text[:middle].rstrip(TRIM) + ELLIPSIS):
            most, low = middle, middle + 1
        else:
            high = middle - 1
    while 0 < most < len(text) and unicodedata.category(text[most]) == "Mn":
        most -= 1
    cut = text[:most]
    if most < len(text) and text[most] != " ":  # the cut is inside a word
        space = cut.rfind(" ")
        if space > 0.7 * len(cut):
            cut = cut[:space]
    return cut.rstrip(TRIM) + ELLIPSIS


def shorten(text: str, fits: Fits) -> str:
    """The text on one line, ending in "…" when it is too long."""
    return text if fits(text) else _with_ellipsis(text, fits)


def _clipped(text: str, fits: Fits, max_lines: int) -> list[str]:
    """At most `max_lines` lines, hyphenating where needed; the last ends in "…"
    when text is left over."""
    lines = _wrap(text, fits, hyphenate=True) or []
    if len(lines) <= max_lines:
        return lines
    return [*lines[:max_lines - 1], _with_ellipsis(lines[max_lines - 1], fits)]


# ---- Texts and layout ----

@dataclass(frozen=True)
class Texts:
    """What the picture says, cleaned for the fonts (Ruling 118)."""

    club: str
    title: str
    when: str
    place: str
    weekday: str
    day: str
    month: str
    example: str
    sign_up: str
    link: str  # without the scheme
    # The date line with the short weekday, for a line too long for the picture: a stay of
    # some days, «Do, 30. September 2027 · 10:00–Mi 13.10. 16:00» (Ruling 2950k).
    when_short: str = ""


def _clean_link(url: str) -> str:
    return url.split("://", 1)[-1]


def texts_for(session, stem: str = STANDARD_STEM, club: str | None = None,
              heading_stem: str | None = None) -> Texts:
    """The session's texts in the installation's language (Ruling 122), dates as
    the pages write them (§8.8), cleaned for the font ``stem`` (Ruling 162); the club
    name and the title for ``heading_stem``, the headings' font (default: ``stem``). The
    club name is ``club`` when given (the link card's theme), else the saved one."""
    with translation.override(settings.LANGUAGE_CODE):
        start = localtime(session.starts_at)
        date, times = date_format(start, "DATE_FORMAT"), time_range_plain(start, session.ends_at)  # Ruling 2927
        when = "{weekday}, {date} · {times}".format(weekday=date_format(start, "l"), date=date, times=times)
        when_short = "{weekday}, {date} · {times}".format(weekday=date_format(start, "D"), date=date, times=times)
        weekday, day, month = date_format(start, "D"), date_format(start, "j"), date_format(start, "M")
        sign_up = _("Sign up now")
        example = _("Example: this session does not take place.") if session.is_example else ""
    clean = partial(clean_text, stem=stem)
    heading = partial(clean_text, stem=heading_stem or stem)
    return Texts(
        club=heading(club_name() if club is None else club),
        title=heading(session.title),
        when=clean(when),
        place=clean(session.place),
        weekday=clean(weekday).upper(),
        day=clean(day),
        month=clean(month),
        example=clean(example),
        sign_up=clean(sign_up),
        link=clean(_clean_link(session_url(session))),
        when_short=clean(when_short),
    )


Box = tuple[int, int, int, int]


@dataclass(frozen=True)
class Layout:
    picture_height: int
    title_size: int
    title_lines: tuple[str, ...]
    title_baselines: tuple[int, ...]
    title_bottom: int
    tile: Box
    facts_top: int
    when_line: str
    when_baseline: int
    place_line: str
    place_baseline: int
    example_line: str
    example_box: Box | None
    example_baseline: int
    bottom: int  # of everything above the sign-up block
    sign_up_line: str
    sign_up_baseline: int
    link_lines: tuple[str, ...]
    link_size: int
    link_baselines: tuple[int, ...]


def _title_options(title: str, stem: str, width: int,
                   sizes: tuple[int, ...] = TITLE_SIZES) -> list[list[tuple[int, list[str]]]]:
    """Groups of (size, lines) to try at `width`, best group first: whole words in three
    lines or fewer; then with words hyphenated; then "…" at the smallest size (Ruling 119).
    The link card passes its own width and sizes."""
    whole, hyphenated = [], []
    for size in sizes:
        lines = _balanced(title, partial(text_width, stem=stem, size=size, weight=TITLE_WEIGHT), width)
        if lines is not None and len(lines) <= TITLE_LINES:
            whole.append((size, lines))
        lines = _wrap(title, _fits(stem, size, TITLE_WEIGHT, width), hyphenate=True)
        if lines is not None and len(lines) <= TITLE_LINES:
            hyphenated.append((size, lines))
    smallest = sizes[-1]
    clipped = [(smallest, _clipped(title, _fits(stem, smallest, TITLE_WEIGHT, width), TITLE_LINES))]
    return [group for group in (whole, hyphenated, clipped) if group]


def _sign_up_block(texts: Texts, stem: str) -> dict:
    sign_up = shorten(texts.sign_up, _fits(stem, SIGN_UP_SIZE, SIGN_UP_WEIGHT, SIGN_UP_WIDTH))
    # One line if it fits; else it breaks only before the session's code, like the poster's,
    # and a very long address gets smaller.
    head, marker, tail = texts.link.rpartition("/s/")
    lines, size = [texts.link], LINK_SIZE
    if head and text_width(texts.link, stem, size, LINK_WEIGHT) > SIGN_UP_WIDTH:
        lines = [head, marker + tail]
    while size > 20 and any(text_width(line, stem, size, LINK_WEIGHT) > SIGN_UP_WIDTH for line in lines):
        size -= 2
    lines = [shorten(line, _fits(stem, size, LINK_WEIGHT, SIGN_UP_WIDTH)) for line in lines]
    sign_up_cap = _vertical(stem, SIGN_UP_SIZE, SIGN_UP_WEIGHT)[0]
    link_cap, link_descent, _umlaut = _vertical(stem, size, LINK_WEIGHT)
    advance = round(size * LINK_LEADING)
    height = sign_up_cap + SIGN_UP_GAP + link_cap + (len(lines) - 1) * advance + link_descent
    # Centred beside the QR code, never above SIGN_UP_TOP.
    top = max(SIGN_UP_TOP, QR_Y + (QR_SIZE - height) // 2)
    first_link = top + sign_up_cap + SIGN_UP_GAP + link_cap
    return {
        "sign_up_line": sign_up,
        "sign_up_baseline": top + sign_up_cap,
        "link_lines": tuple(lines),
        "link_size": size,
        "link_baselines": tuple(first_link + index * advance for index in range(len(lines))),
    }


def _arrange(texts: Texts, stem: str, picture_height: int, title_size: int, title_lines,
             facts: dict, sign_up: dict, heading_stem: str | None = None) -> Layout:
    """``heading_stem`` is the title's font (default: ``stem``)."""
    tile_top = picture_height + PAD
    tile = (PAD, tile_top, PAD + TILE_WIDTH, tile_top + TILE_HEIGHT)
    cap, descent, _umlaut = _vertical(heading_stem or stem, title_size, TITLE_WEIGHT)
    advance = _title_advance(heading_stem or stem, title_size)
    # A title shorter than the tile sits in its middle (capitals to the last baseline);
    # a taller one starts level with it.
    block = cap + (len(title_lines) - 1) * advance
    title_top = tile_top + max(0, (TILE_HEIGHT - block) // 2)
    baselines = tuple(title_top + cap + index * advance for index in range(len(title_lines)))
    title_bottom = baselines[-1] + descent if baselines else tile_top
    facts_top = max(tile[3], title_bottom) + FACTS_GAP
    facts_cap, facts_descent, _umlaut = _vertical(stem, FACTS_SIZE, FACTS_WEIGHT)
    when_baseline = facts_top + facts_cap
    place_baseline = when_baseline + round(FACTS_SIZE * FACTS_LEADING)
    bottom = place_baseline + facts_descent
    example_line, example_box, example_baseline = facts["example_line"], None, 0
    if example_line:
        example_cap, example_descent, _umlaut = _vertical(stem, EXAMPLE_SIZE, EXAMPLE_WEIGHT)
        across, down = EXAMPLE_PAD
        top = bottom + EXAMPLE_GAP
        example_baseline = top + down + example_cap
        width = round(text_width(example_line, stem, EXAMPLE_SIZE, EXAMPLE_WEIGHT)) + 2 * across
        example_box = (PAD, top, PAD + width, example_baseline + example_descent + down)
        bottom = example_box[3]
    return Layout(
        picture_height=picture_height,
        title_size=title_size,
        title_lines=tuple(title_lines),
        title_baselines=baselines,
        title_bottom=title_bottom,
        tile=tile,
        facts_top=facts_top,
        when_line=facts["when_line"],
        when_baseline=when_baseline,
        place_line=facts["place_line"],
        place_baseline=place_baseline,
        example_line=example_line,
        example_box=example_box,
        example_baseline=example_baseline,
        bottom=bottom,
        **sign_up,
    )


def layout(texts: Texts, stem: str, heading_stem: str | None = None) -> Layout:
    """Where everything goes (§8.5), the title in ``heading_stem`` (default: ``stem``).
    Pure: the same texts and fonts give the same layout."""
    heading = heading_stem or stem
    facts_fit = _fits(stem, FACTS_SIZE, FACTS_WEIGHT, CONTENT_WIDTH)
    # The short weekday before an ellipsis, so the end of a long stay is never cut (Ruling 2950k).
    when = texts.when if facts_fit(texts.when) or not texts.when_short else texts.when_short
    facts = {
        "when_line": shorten(when, facts_fit),
        "place_line": shorten(texts.place, facts_fit),
        "example_line": shorten(
            texts.example, _fits(stem, EXAMPLE_SIZE, EXAMPLE_WEIGHT, CONTENT_WIDTH - 2 * EXAMPLE_PAD[0])
        ) if texts.example else "",
    }
    sign_up = _sign_up_block(texts, stem)
    for group in _title_options(texts.title, heading, TITLE_WIDTH):
        # The picture gives way last: every title size is tried under each height (§8.5).
        for height in PICTURE_HEIGHTS:
            for size, lines in group:
                arranged = _arrange(texts, stem, height, size, lines, facts, sign_up, heading)
                if arranged.bottom <= BOTTOM_LIMIT:
                    return arranged
    # Nothing fits: the smallest picture and two lines of the smallest title.
    smallest = TITLE_SIZES[-1]
    lines = _clipped(texts.title, _fits(heading, smallest, TITLE_WEIGHT, TITLE_WIDTH), 2)
    return _arrange(texts, stem, PICTURE_HEIGHTS[-1], smallest, lines, facts, sign_up, heading)


# ---- Drawing ----

def _rgb(colour: str) -> tuple[int, int, int]:
    return ImageColor.getrgb(colour)


def _draw_line(draw, x: float, baseline: int, text: str, stem: str, size: int, weight: int,
               fill: str, centre: bool = False, tracking: float = 0) -> None:
    """One line, run by run, each in the file that has its characters (§8.7).
    With `tracking` (extra pixels after each letter) letter by letter."""
    runs = font_runs(text)
    if tracking:
        runs = [(subset, char) for subset, run in runs for char in run]
    if centre:
        x -= (text_width(text, stem, size, weight) + tracking * (len(runs) - 1)) / 2
    for subset, run in runs:
        font = _font(stem, subset, size, weight)
        draw.text((x, baseline), run, font=font, fill=fill, anchor="ls")
        x += font.getlength(run) + tracking


def _rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    width, height = size
    big = Image.new("L", (width * SUPERSAMPLE, height * SUPERSAMPLE), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        (0, 0, big.width - 1, big.height - 1), radius * SUPERSAMPLE, fill=255
    )
    return big.reduce(SUPERSAMPLE)


def _rounded(image: Image.Image, box: Box, radius: int, fill: str) -> None:
    left, top, right, bottom = box
    image.paste(_rgb(fill), box, _rounded_mask((right - left, bottom - top), radius))


def _shadow(image: Image.Image, box: Box, radius: int) -> None:
    """A soft shadow under a plate, so a white plate still stands out from a light photo."""
    left, top, right, bottom = box
    blur, drop, margin = 10, 4, 32
    mask = Image.new("L", (right - left + 2 * margin, bottom - top + 2 * margin), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (margin, margin, margin + right - left - 1, margin + bottom - top - 1), radius, fill=70
    )
    image.paste((0, 0, 0), (left - margin, top - margin + drop), mask.filter(ImageFilter.GaussianBlur(blur)))


def _radius(theme: Theme) -> int:
    """The club's corner setting at the picture's scale: square 8, soft 20, round 36 px (§8.4)."""
    return int(theme.radius[:-2]) * 2


def _top_picture(session, theme: Theme, height: int) -> Image.Image | None:
    """The session's picture cut to fill the top, else the club cover, else None for the
    club colour (§8.3). A picture that cannot be drawn counts as no picture."""
    facts = picture_facts(session)
    if facts is not None:
        data = large_picture_bytes(session)
        picture = _cropped(data, (WIDTH, height), facts.focus) if data else None
        if picture is not None:
            return picture
    if theme.cover is not None:
        data = cover_bytes()
        if data:
            return _cropped(data, (WIDTH, height), Appearance.load().cover_focus)
    return None


def cover_bytes() -> bytes | None:
    """The club cover's large rendition, or None. The cached appearance has no
    picture bytes: this reads only the large cover."""
    data = Appearance.objects.filter(pk=1).values_list("cover_large", flat=True).first()
    return bytes(data) if data else None


def _cropped(data: bytes, size: tuple[int, int], focus: str, anchor_x: float = 0.5) -> Image.Image | None:
    """The picture scaled and cut to fill `size`, keeping the part the focus names
    (top, middle, bottom) and, across, the part at `anchor_x` (0 left, 1 right);
    None if the stored bytes cannot be drawn."""
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as source:
            return ImageOps.fit(
                source.convert("RGB"), size, Image.Resampling.LANCZOS,
                centering=(anchor_x, FOCUS_ANCHORS.get(focus, 0.5)),
            )
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        # Damaged, not a JPEG, or too many pixels (the warning arrives as an exception
        # only where warnings are made errors).
        return None


def _plate(image: Image.Image, draw, name: str, stem: str, palette: Palette, radius: int) -> None:
    across, down = PLATE_PAD
    name = shorten(name, _fits(stem, PLATE_SIZE, PLATE_WEIGHT, PLATE_WIDTH - 2 * across))
    if not name:
        return
    cap = _vertical(stem, PLATE_SIZE, PLATE_WEIGHT)[0]
    height = 2 * down + round(PLATE_SIZE * 1.2)
    width = round(text_width(name, stem, PLATE_SIZE, PLATE_WEIGHT)) + 2 * across
    box = (PLATE_X, PLATE_Y, PLATE_X + width, PLATE_Y + height)
    _shadow(image, box, radius)
    _rounded(image, box, radius, palette.card)
    # The capitals sit in the middle of the plate.
    _draw_line(draw, PLATE_X + across, PLATE_Y + (height + cap) // 2, name, stem, PLATE_SIZE,
               PLATE_WEIGHT, palette.text)


def _club_block(image: Image.Image, draw, name: str, stem: str, palette: Palette, height: int) -> None:
    """No picture: the top in the club colour, with soft rings and the club name."""
    image.paste(_rgb(palette.accent), (0, 0, WIDTH, height))
    layer = Image.new("L", (WIDTH * SUPERSAMPLE, height * SUPERSAMPLE), 0)
    rings = ImageDraw.Draw(layer)
    # (centre x, centre y, radius, ring width; 0 for a disc), clear of the top left.
    for x, y, r, width in ((1010, 40, 250, 64), (1010, 40, 110, 0), (40, height - 10, 170, 40)):
        box = [value * SUPERSAMPLE for value in (x - r, y - r, x + r, y + r)]
        if width:
            rings.ellipse(box, outline=255, width=width * SUPERSAMPLE)
        else:
            rings.ellipse(box, fill=255)
    ring = _rgb(mix(palette.on_accent, palette.accent, 0.09))
    image.paste(ring, (0, 0, WIDTH, height), layer.reduce(SUPERSAMPLE))
    if not name:
        return
    for size in CLUB_SIZES:
        lines = _balanced(name, partial(text_width, stem=stem, size=size, weight=CLUB_WEIGHT), CONTENT_WIDTH)
        if lines is not None and len(lines) <= 2:
            break
    else:
        lines = _clipped(name, _fits(stem, size, CLUB_WEIGHT, CONTENT_WIDTH), 2)
    cap = _vertical(stem, size, CLUB_WEIGHT)[0]
    advance = round(size * 1.12)
    first = (height - (cap + (len(lines) - 1) * advance)) // 2 + cap
    for index, line in enumerate(lines):
        _draw_line(draw, WIDTH / 2, first + index * advance, line, stem, size, CLUB_WEIGHT,
                   palette.on_accent, centre=True)


def _tile(image: Image.Image, draw, texts: Texts, box: Box, stem: str, palette: Palette,
          radius: int, fill: str | None = None, ink: str | None = None) -> None:
    """The member pages' date tile in `box`: club colour (or `fill`, with its date in
    `ink`), outlined so a light colour still stands out from the page."""
    left, top, right, bottom = box
    _rounded(image, box, radius, palette.edge)
    inner = (left + TILE_EDGE, top + TILE_EDGE, right - TILE_EDGE, bottom - TILE_EDGE)
    _rounded(image, inner, max(radius - TILE_EDGE, 0), fill or palette.accent)
    caps = [_vertical(stem, size, weight)[0] for size, weight in TILE_TEXT]
    baseline = top + (bottom - top - sum(caps) - 2 * TILE_GAP) // 2
    parts = (texts.weekday, texts.day, texts.month)
    for index, (text, cap, (size, weight)) in enumerate(zip(parts, caps, TILE_TEXT)):
        baseline += cap
        text = shorten(text, _fits(stem, size, weight, right - left - 24))
        tracking = round(size * WEEKDAY_TRACKING, 1) if index == 0 else 0
        _draw_line(draw, (left + right) / 2, baseline, text, stem, size, weight, ink or palette.on_accent,
                   centre=True, tracking=tracking)
        baseline += TILE_GAP


def draw_picture(texts: Texts, lay: Layout, stem: str, palette: Palette, radius: int,
                 picture: Image.Image | None, link: str, heading_stem: str | None = None) -> Image.Image:
    """``picture`` is the top picture already cut to ``lay.picture_height``, or None. The
    club name and the title are in ``heading_stem`` (default: ``stem``), the rest in ``stem``."""
    heading = heading_stem or stem
    image = Image.new("RGB", (WIDTH, HEIGHT), _rgb(palette.bg))
    draw = ImageDraw.Draw(image)
    if picture is not None:
        image.paste(picture, (0, 0))
        _plate(image, draw, texts.club, heading, palette, radius)
    else:
        _club_block(image, draw, texts.club, heading, palette, lay.picture_height)

    _tile(image, draw, texts, lay.tile, stem, palette, radius)
    for line, baseline in zip(lay.title_lines, lay.title_baselines):
        _draw_line(draw, TITLE_X, baseline, line, heading, lay.title_size, TITLE_WEIGHT, palette.text)
    _draw_line(draw, PAD, lay.when_baseline, lay.when_line, stem, FACTS_SIZE, FACTS_WEIGHT, palette.text)
    _draw_line(draw, PAD, lay.place_baseline, lay.place_line, stem, FACTS_SIZE, FACTS_WEIGHT, palette.muted)
    if lay.example_box:
        # Framed in ink, as on the poster.
        left, top, right, bottom = lay.example_box
        _rounded(image, lay.example_box, radius, palette.text)
        _rounded(image, (left + 3, top + 3, right - 3, bottom - 3), max(radius - 3, 0), palette.bg)
        _draw_line(draw, left + EXAMPLE_PAD[0], lay.example_baseline, lay.example_line, stem,
                   EXAMPLE_SIZE, EXAMPLE_WEIGHT, palette.text)

    # The call to sign up in the club's link colour, as the pages' links are.
    _draw_line(draw, PAD, lay.sign_up_baseline, lay.sign_up_line, stem, SIGN_UP_SIZE, SIGN_UP_WEIGHT,
               palette.link)
    for line, baseline in zip(lay.link_lines, lay.link_baselines):
        _draw_line(draw, PAD, baseline, line, stem, lay.link_size, LINK_WEIGHT, palette.muted)
    # White with its quiet zone; the rounding stays well inside the quiet zone.
    code = qr_image(link, QR_SIZE).convert("RGB")
    image.paste(code, (QR_X, QR_Y), _rounded_mask((QR_SIZE, QR_SIZE), min(radius, 24)))
    return image


def share_picture_png(session) -> bytes:
    """The share picture of a session, light whatever the club's dark mode (Ruling 123)."""
    theme = current_theme()
    # "Standard" is each device's own letters, which the server does not have (Ruling 117).
    # Both fonts from the one theme: the club name and the title in the headings' (§8.5).
    stem, heading_stem = stem_for(theme.font), stem_for(theme.heading_font)
    texts = texts_for(session, stem, heading_stem=heading_stem)
    lay = layout(texts, stem, heading_stem)
    picture = _top_picture(session, theme, lay.picture_height)
    image = draw_picture(texts, lay, stem, theme.light, _radius(theme), picture, session_url(session),
                         heading_stem)
    out = io.BytesIO()
    image.save(out, format="PNG", compress_level=6)
    return out.getvalue()


# ---- The organiser view ----

def share_picture_name(session) -> str:
    """The download's file name, ASCII: ``<club-slug>-<public_id>.png``."""
    return f"{slugify(club_name()) or 'session'}-{session.public_id}.png"


def share_picture_view(request, pk: int):
    """Organisers only, with the poster's permission rule; drawn on every request,
    so a change to the session shows at once (Ruling 116)."""
    session = _session_for(request, pk)
    if session.is_cancelled:
        raise Http404  # Ruling 121: nothing to share
    response = HttpResponse(share_picture_png(session), content_type="image/png")
    response["Content-Disposition"] = f'inline; filename="{share_picture_name(session)}"'
    response["Cache-Control"] = "no-store"
    response["Content-Language"] = settings.LANGUAGE_CODE
    response["X-Content-Type-Options"] = "nosniff"
    return response
