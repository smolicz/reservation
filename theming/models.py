from typing import TYPE_CHECKING

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from theming.palette import normalize_hex

if TYPE_CHECKING:  # signups imports theming, never the other way round at run time
    from signups.pictures import ProcessedPicture

CACHE_KEY = "theming.appearance"
CACHE_SECONDS = 60
# Columns that pages never read: only the views that serve them do.
# The club's own heading font among them (Ruling 5022): /brand/heading-font serves it.
BLOB_FIELDS = ("logo", "cover_large", "cover_small", "heading_font_file")
# The fields that make a look, in the form's order: the edge after dark mode, then the buttons and
# the headings' style last, where the look code writes them (Rulings 1708, 1723, 3921, 3926, 4336).
LOOK = ("accent", "second_colour", "background", "font", "heading_font", "corners", "card_style",
        "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
        "heading_style")


def _invalid_colour():
    return ValidationError(
        _("Enter a colour as six hex digits, for example #1f6f5c."),
        code="invalid_colour",
    )


def version_of(updated_at) -> int:
    """A number that changes whenever the appearance is saved (for URLs)."""
    if not updated_at:
        return 0
    return int(updated_at.timestamp()) * 1_000_000 + updated_at.microsecond


def normalise_heading(font: str, heading: str) -> str:
    """The heading font as stored: "same" when it is the text font, so no comparison ever
    sees two spellings of one look (Ruling 312, §8.8). Lossy by design: with "same" the
    headings follow a later change of the text font."""
    return "same" if heading == font else heading


def normalise_look(values: dict) -> dict:
    """A copy of ``values`` (a look) as earlier looks and saved styles keep it: the colours
    normalised (a blank second colour is none) and the heading font in its one spelling. A
    value that is not a colour is kept as it is: a look kept for later is not the place to
    refuse it."""
    values = dict(values)
    try:
        values["accent"] = normalize_hex(values["accent"])
    except ValueError:
        pass
    second = (values["second_colour"] or "").strip()
    try:
        values["second_colour"] = normalize_hex(second) if second else ""
    except ValueError:
        pass
    values["heading_font"] = normalise_heading(values["font"], values["heading_font"])
    return values


def style_key(name: str) -> str:
    """What makes two style names one (Ruling 402): inner spaces collapsed, case folded."""
    return " ".join(name.split()).casefold()


def club_name_of(appearance: "Appearance") -> str:
    return appearance.club_name.strip() or settings.CLUB_NAME


def validate_colour(value):
    try:
        normalize_hex(value)
    except ValueError:
        raise _invalid_colour() from None


class Appearance(models.Model):
    """The club's look. There is only ever one row (pk 1)."""

    class Background(models.TextChoices):
        PLAIN = "plain", _("Plain")
        TINTED = "tinted", _("Tinted")
        # Translators: a choice of page background: two soft glows of the club's colours from the top corners.
        GLOW = "glow", _("Soft glow")  # Ruling 1501
        # Translators: a choice of page background: the plain page colour with a fine grain, like paper.
        PAPER = "paper", _("Paper")  # Ruling 2301

    class Font(models.TextChoices):
        STANDARD = "standard", _("Standard")
        ROUNDED = "rounded", _("Rounded")
        CLASSIC = "classic", _("Classic")
        MODERN = "modern", _("Modern")
        LEGIBLE = "legible", _("Easy to read")

    class HeadingFont(models.TextChoices):
        """The text font's choices, after "same" (Ruling 311); the club's own file last (Ruling 5022)."""
        SAME = "same", _("Same as the text")
        STANDARD = "standard", _("Standard")
        ROUNDED = "rounded", _("Rounded")
        CLASSIC = "classic", _("Classic")
        MODERN = "modern", _("Modern")
        LEGIBLE = "legible", _("Easy to read")
        # The club's uploaded file (Rulings 5003, 5022): offered once one is stored; without one the
        # pages show the text font.
        # Translators: a choice of «Font for headings»: the font file the club uploaded; also the upload field's label.
        OWN = "own", _("Your own font")

    class CoverFocus(models.TextChoices):
        TOP = "top", _("Top")
        MIDDLE = "middle", _("Middle")
        BOTTOM = "bottom", _("Bottom")

    class CoverStyle(models.TextChoices):
        """How the cover picture sits on the home page (Rulings 1401, 1421): today's band, a
        large picture, or beside the welcome text. Not part of the look (Ruling 1402)."""
        # Translators: a choice of how the cover picture sits: a band across the top of the home page.
        BAND = "band", _("Band across the page")
        # Translators: a choice of how the cover picture sits: a taller picture, the welcome text on its lower edge.
        TALL = "tall", _("Large picture")
        # Translators: a choice of how the cover picture sits: in the welcome text's box, beside the text.
        BESIDE = "beside", _("Beside the welcome text")

    class CoverTint(models.TextChoices):
        """The cover picture's colours (Ruling 1801): as taken, leaning towards the club colour,
        or a duotone in the club's colours. Drawn by the browser; not part of the look (Ruling 1802)."""
        # Translators: a choice of colours for the cover picture: the photo unchanged.
        NONE = "none", _("As taken")
        # Translators: a choice of colours for the cover picture: the photo's colours lean towards the club colour.
        SOFT = "soft", _("Soft tint")
        # Translators: a choice of colours for the cover picture: a duotone in the club's two colours.
        DUO = "duo", _("Club colours")

    class WelcomeStyle(models.TextChoices):
        """How the home page shows the welcome text (Ruling 2701): as one paragraph, or its first
        line large, as a headline. Not part of the look (Ruling 2702)."""
        # Translators: a choice of how the welcome text is shown on the home page: as it is typed, in the usual size.
        PLAIN = "plain", _("Plain text")
        # Translators: a choice of how the welcome text is shown on the home page: its first line large, as a headline.
        HEADLINE = "headline", _("First line as a headline")

    class Corners(models.TextChoices):
        SQUARE = "square", _("Square")
        SOFT = "soft", _("Soft")
        ROUND = "round", _("Round")

    class CardStyle(models.TextChoices):
        """How the cards stand out (Ruling 552): today's shadow, a thin line, or a thick line
        with a solid offset shadow."""
        SOFT = "soft", _("Soft shadow")
        # Translators: a style for the cards: a thin line and no shadow.
        OUTLINE = "outline", _("Outlined")
        # Translators: a style for the cards: a thick outline in the text colour and a solid offset shadow.
        BOLD = "bold", _("Bold")

    class Motion(models.TextChoices):
        """How the sessions appear as they scroll into view (Rulings 583, 644): still, or with
        plain CSS that the visitor's reduce-motion setting turns off."""
        NONE = "none", _("No motion")
        # Translators: a choice of motion: each session fades in as it scrolls into view.
        FADE = "fade", _("Fade in")
        # Translators: a choice of motion: each session fades in and rises a little into its place.
        RISE = "rise", _("Rise")

    class Header(models.TextChoices):
        LIGHT = "light", _("Light")
        COLOUR = "colour", _("Club colour")
        # Translators: a choice for the header band: drawn in the club's second colour (Ruling 4001).
        SECOND = "second", _("Second colour")

    class Pattern(models.TextChoices):
        NONE = "none", _("No pattern")
        DOTS = "dots", _("Dots")
        WAVES = "waves", _("Waves")
        CONFETTI = "confetti", _("Confetti")

    class Edge(models.TextChoices):
        """The header band's lower edge (Ruling 1701): straight, or one of three shapes seen with
        the header in the club colour (Ruling 1702)."""
        # Translators: a choice for the lower edge of the header band: a straight line, as before.
        STRAIGHT = "straight", _("Straight")
        # Translators: a choice for the lower edge of the header band: one shallow arc, lowest in the middle.
        CURVE = "curve", _("Curve")
        # Translators: a choice for the lower edge of the header band: a slanted line, lower at the right.
        SLANT = "slant", _("Slant")
        # Translators: a choice for the lower edge of the header band: a row of soft waves.
        WAVE = "wave", _("Wave")

    class ButtonStyle(models.TextChoices):
        """How the families' main buttons look (Rulings 3901, 3921): in the club colour as before,
        a pale tint of it, a line, or a thick line with a solid offset shadow as the bold cards."""
        # Translators: a style for the main buttons: the club colour with its text colour, as before.
        FILLED = "filled", _("Filled")
        # Translators: a style for the main buttons: a pale tint of the club colour, the words in the club's link colour.
        TINTED = "tinted", pgettext_lazy("button style", "Tinted")
        # Translators: a style for the main buttons (the cards' word too): no fill, a line and the words in the club's link colour.
        OUTLINED = "outlined", _("Outlined")
        # Translators: a style for the main buttons (the cards' word too): a thick line and a solid offset shadow, as the bold cards.
        BOLD = "bold", _("Bold")

    class HeadingStyle(models.TextChoices):
        """How the families' page titles and session names look (Rulings 4301, 4336): as before,
        larger and heavier, or in capitals with open letter-spacing. headings.css draws all but
        standard, on screen only (Ruling 4327)."""
        STANDARD = "standard", _("Standard")
        # Translators: a style for the headings: larger and heavier.
        LARGE = "large", _("Large")
        # Translators: a style for the headings: capital letters.
        CAPITALS = "capitals", _("Capitals")

    class Layout(models.TextChoices):
        LIST = "list", _("List")
        CARDS = "cards", _("Picture cards")

    class TextSize(models.TextChoices):
        STANDARD = "standard", _("Standard")
        LARGER = "larger", _("Larger")

    class DarkMode(models.TextChoices):
        AUTO = "auto", _("Follow the device")
        OFF = "off", _("Always light")
        ON = "on", _("Always dark")  # Ruling 528: the same dark palette on every device

    accent = models.CharField(
        _("Club colour"), max_length=7, default="#1f6f5c", validators=[validate_colour]
    )
    second_colour = models.CharField(
        _("Second colour (optional)"), max_length=7, blank=True, default="",
        validators=[validate_colour],
        help_text=_(
            "Optional. Used sparingly: for the date of each session and the chosen category. "
            "Buttons and links stay in the club colour."
        ),
    )
    background = models.CharField(
        _("Background"), max_length=10, choices=Background, default=Background.PLAIN
    )
    font = models.CharField(
        _("Font"), max_length=10, choices=Font, default=Font.STANDARD
    )
    heading_font = models.CharField(
        _("Font for headings"), max_length=10, choices=HeadingFont, default=HeadingFont.SAME,
        help_text=_(
            "For the club name, page titles and session names. A clear contrast works best, "
            "for example Classic headings with Modern text."
        ),
    )
    corners = models.CharField(
        _("Corners"), max_length=10, choices=Corners, default=Corners.SOFT
    )
    card_style = models.CharField(
        # Translators: the editor's choice of how the boxes on the families' pages look.
        _("Cards"), max_length=10, choices=CardStyle, default=CardStyle.SOFT,
        help_text=_("How the boxes on the families' pages stand out from the page."),
    )
    motion = models.CharField(
        _("Motion when scrolling"), max_length=10, choices=Motion, default=Motion.NONE,
        help_text=_(
            "How the sessions appear as families scroll. "
            "Phones and computers set to reduce motion never move."
        ),
    )
    header = models.CharField(
        _("Header"), max_length=10, choices=Header, default=Header.LIGHT,
        help_text=_("The band at the top of every page."),
    )
    pattern = models.CharField(
        _("Pattern"), max_length=10, choices=Pattern, default=Pattern.NONE,
        help_text=_(
            "A quiet pattern at the end of the header band, in a tone of its own colour. "
            "It fades out towards the club name."
        ),
    )
    # A look setting like the pattern; the pages show it only with a coloured header, the club
    # colour's or the second colour's (Ruling 4021), and nothing normalises the stored value
    # (Ruling 1702).
    edge = models.CharField(
        # Translators: the editor's choice of the shape of the header band's lower edge.
        _("Edge of the header"), max_length=10, choices=Edge, default=Edge.STRAIGHT,
        # Translators: the help under «Edge of the header»: the shapes show only when the header
        # band is in the club colour or in the second colour, not with the light header.
        help_text=_("Seen with the header in the club colour or the second colour."),
    )
    # A look setting like the card style (Ruling 3921): the stored value is the shown value.
    buttons = models.CharField(
        # Translators: the editor's choice of how the main buttons on the families' pages look.
        _("Buttons"), max_length=10, choices=ButtonStyle, default=ButtonStyle.FILLED,
        help_text=_("How the main buttons look on the families' pages."),
    )
    # A look setting like the buttons (Ruling 4336): the stored value is the shown value.
    heading_style = models.CharField(
        # Translators: the editor's choice of how the page titles and session names look, beside «Font for headings».
        _("Headings"), max_length=10, choices=HeadingStyle, default=HeadingStyle.STANDARD,
        # Translators: the help under «Headings»: «session names» are the titles of the club's sessions (Anlässe).
        help_text=_("How page titles and session names look on the families' pages."),
    )
    layout = models.CharField(
        _("Layout of the home page"), max_length=10, choices=Layout, default=Layout.LIST,
        help_text=_(
            "Picture cards show each session's picture large, in up to three columns on wide "
            "screens. Best when most sessions have a picture."
        ),
    )
    text_size = models.CharField(
        _("Text size"), max_length=10, choices=TextSize, default=TextSize.STANDARD,
        help_text=_(
            "Larger makes all text on the members' pages about an eighth bigger, for clubs with "
            "many older members. Members can still zoom further in their browser."
        ),
    )
    dark_mode = models.CharField(
        _("Dark mode"), max_length=4, choices=DarkMode, default=DarkMode.AUTO,
        # Translators: help for the dark mode choice; the quoted words are its choices' names. The
        # plate is a small white box behind a dark logo, so it stays readable on a dark page.
        help_text=_(
            "Phones and computers set to dark mode get a dark version of the pages. "
            "Choose “Always light” if your logo or cover picture does not suit a dark page, "
            "or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark pages."
        ),
    )
    # A page setting, like the notice (Ruling 900): not in LOOK, so no stored look keeps it.
    month_overview = models.BooleanField(
        _("Show a month overview"), default=False,
        help_text=_(
            "Above the list, a small calendar for each month with sessions. A day with a session "
            "leads to it."
        ),
    )
    # A page setting too (Rulings 2806, 2829): not in LOOK, so no look, code, style or plan
    # keeps it. On by default: the confirmation page is glad unless the organiser says no.
    celebrate = models.BooleanField(
        # Translators: a tick box in the appearance editor. The celebration is a short
        # animation on the page a family sees when it confirms its sign-up.
        _("A small celebration when a sign-up is confirmed"), default=True,
        help_text=_(
            "When a family confirms their sign-up, the tick draws itself and a few pieces of "
            "confetti in the club's colours fly out, once. Never for visitors whose device asks "
            "for less motion."
        ),
    )
    club_name = models.CharField(_("Club name"), max_length=100, blank=True)
    # Part of the club's identity, not its look (Ruling 352): not in LOOK.
    logo_alone = models.BooleanField(
        _("Logo only in the header"), default=False,
        help_text=_(
            "Tick this if your logo already contains the club name. The header then shows the "
            "logo larger, without the name beside it; screen readers still read the name. "
            "Without a logo the header shows the club name."
        ),
    )
    welcome_text = models.TextField(_("Welcome text"), max_length=1000, blank=True)
    # How families reach the club (Ruling 360): not part of the look either.
    contact_email = models.EmailField(
        _("Email for questions"), blank=True,
        help_text=_(
            "Families see it at the foot of every page and below the sign-up form, and their "
            "replies to the club's emails go there. Use a club address rather than a private "
            "one: it is shown publicly."
        ),
    )
    links = models.TextField(
        _("Links"), blank=True,
        help_text=_(
            "Up to three addresses, one per line: the club's website, Instagram or Facebook "
            "page. They appear at the foot of every page."
        ),
    )
    # One short line for every family (Ruling 481): content like the contact, not in LOOK.
    # Whether it shows is decided per request, from the date (Ruling 506).
    notice_text = models.CharField(
        _("Notice"), max_length=160, blank=True, default="",
        help_text=_(
            "One short line shown at the top of every page, for example “Summer break until "
            "12 August”. Leave empty for none."
        ),
    )
    notice_until = models.DateField(
        _("Show until"), null=True, blank=True,
        help_text=_("Optional. The notice disappears by itself after this day."),
    )
    logo = models.BinaryField(null=True, editable=False)
    logo_type = models.CharField(max_length=20, blank=True, editable=False)
    # Whether the logo sits on a white plate on dark pages, decided when it is saved
    # (Rulings 3221, 3222); None: no logo, or not known, and no plate. The logo's, not the look's.
    logo_dark_plate = models.BooleanField(null=True, editable=False)
    # The logo's height in pixels as shown, upright, read from its header when it is saved
    # (Ruling 3327); 0: no logo, or a header that cannot be read. For the tips (look_check).
    logo_height = models.PositiveIntegerField(default=0, editable=False)
    # The club's own font for the headings, as uploaded and checked (Rulings 5022, 5024): served at
    # /brand/heading-font with its type; the name FreeType reports, cleaned, for the editor and the
    # sheet only, never for CSS (Ruling 5027). The club's, like the logo: not in LOOK.
    heading_font_file = models.BinaryField(null=True, editable=False)
    heading_font_type = models.CharField(max_length=20, blank=True, editable=False)
    heading_font_name = models.CharField(max_length=100, blank=True, editable=False)
    cover_large = models.BinaryField(null=True, editable=False)
    cover_small = models.BinaryField(null=True, editable=False)
    cover_width = models.PositiveIntegerField(default=0, editable=False)
    cover_height = models.PositiveIntegerField(default=0, editable=False)
    cover_small_width = models.PositiveIntegerField(default=0, editable=False)
    cover_small_height = models.PositiveIntegerField(default=0, editable=False)
    cover_focus = models.CharField(
        _("Focus"), max_length=10, choices=CoverFocus, default=CoverFocus.MIDDLE
    )
    # The club's content, like the focus: not in LOOK (Rulings 1402, 1434).
    cover_style = models.CharField(
        _("How the picture sits"), max_length=8, choices=CoverStyle, default=CoverStyle.BAND,
        help_text=_("On a phone, “Beside the welcome text” puts the picture above the text."),
    )
    # The picture's, like how it sits: not in LOOK (Rulings 1802, 1809).
    cover_tint = models.CharField(
        # Translators: the editor's choice of how the cover picture is coloured on the home page.
        _("Colours of the picture"), max_length=10, choices=CoverTint, default=CoverTint.NONE,
        # Translators: help for that choice; "as taken" means as the photo was taken, untouched.
        help_text=_("Drawn by the browser: the file stays as it is, and link previews show it as taken."),
    )
    # The welcome text's, like how the cover sits: not in LOOK (Rulings 2702, 2750a).
    welcome_style = models.CharField(
        # Translators: the editor's choice of how the welcome text is shown on the home page.
        _("Style of the welcome text"), max_length=8, choices=WelcomeStyle, default=WelcomeStyle.PLAIN,
        # Translators: help for that choice; the quoted words are the choice's name.
        help_text=_("With “First line as a headline”, the first line of the welcome text is shown large, "
                    "in the font for headings; the lines after it follow in the usual size. A short first "
                    "line works best."),
    )
    # The session pictures' colours, with the cover's three choices (Rulings 4201, 4230): drawn by
    # the browser like the cover's tint, and like it not in LOOK. After the welcome's style, which
    # round 71 keeps right after the cover's tint.
    session_tint = models.CharField(
        # Translators: the editor's choice of how the sessions' pictures are coloured on the members' pages.
        _("Colours of the session pictures"), max_length=10, choices=CoverTint, default=CoverTint.NONE,
        # Translators: help for that choice; "as taken" means as the photos were taken, untouched.
        help_text=_("Drawn by the browser: the files stay as they are. Link previews, emails, the poster "
                    "and the programme show the pictures as taken."),
    )
    cover_is_sample = models.BooleanField(default=False, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("appearance")
        verbose_name_plural = _("appearance")

    def __str__(self):
        return club_name_of(self)

    def save(self, *args, **kwargs):
        self.pk = 1
        try:
            self.accent = normalize_hex(self.accent)
        except ValueError:
            raise ValidationError({"accent": _invalid_colour()}) from None
        # Blank means none (Ruling 279); anything else must be a colour.
        second = (self.second_colour or "").strip()
        try:
            self.second_colour = normalize_hex(second) if second else ""
        except ValueError:
            raise ValidationError({"second_colour": _invalid_colour()}) from None
        self.heading_font = normalise_heading(self.font, self.heading_font)
        self.club_name = self.club_name.strip()
        super().save(*args, **kwargs)
        cache.delete(CACHE_KEY)

    def set_cover(self, processed: "ProcessedPicture | None", *, sample: bool = False) -> None:
        """Set (or, with None, clear) every cover field together. Does not save
        and leaves the focus alone."""
        self.cover_large = processed.large if processed else None
        self.cover_small = processed.small if processed else None
        self.cover_width = processed.width if processed else 0
        self.cover_height = processed.height if processed else 0
        self.cover_small_width = processed.small_width if processed else 0
        self.cover_small_height = processed.small_height if processed else 0
        self.cover_is_sample = bool(processed) and sample

    @classmethod
    def load(cls) -> "Appearance":
        """The appearance, cached. The picture bytes (logo, cover) are left out
        (deferred): pages only need the types and sizes, and the picture views
        read the bytes from the database. Saving the loaded copy keeps them."""
        appearance = cache.get(CACHE_KEY)
        if appearance is None:
            appearance = cls.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]
            cache.set(CACHE_KEY, appearance, CACHE_SECONDS)
        return appearance


class StoredLook(models.Model):
    """The look settings as earlier looks and saved styles keep them.

    No choices and no link to Appearance: a value a later version no longer offers
    must still load, and an entry stands alone."""

    accent = models.CharField(max_length=7, default="#1f6f5c")
    second_colour = models.CharField(max_length=7, blank=True, default="")
    background = models.CharField(max_length=10, default=Appearance.Background.PLAIN)
    font = models.CharField(max_length=10, default=Appearance.Font.STANDARD)
    heading_font = models.CharField(max_length=10, default=Appearance.HeadingFont.SAME)
    corners = models.CharField(max_length=10, default=Appearance.Corners.SOFT)
    card_style = models.CharField(max_length=10, default=Appearance.CardStyle.SOFT)
    motion = models.CharField(max_length=10, default=Appearance.Motion.NONE)
    header = models.CharField(max_length=10, default=Appearance.Header.LIGHT)
    pattern = models.CharField(max_length=10, default=Appearance.Pattern.NONE)
    layout = models.CharField(max_length=10, default=Appearance.Layout.LIST)
    text_size = models.CharField(max_length=10, default=Appearance.TextSize.STANDARD)
    dark_mode = models.CharField(max_length=4, default=Appearance.DarkMode.AUTO)
    # Ruling 1709: those kept before round 61 have the straight edge.
    edge = models.CharField(max_length=10, default=Appearance.Edge.STRAIGHT)
    # Ruling 3926: those kept before round 84 are filled.
    buttons = models.CharField(max_length=10, default=Appearance.ButtonStyle.FILLED)
    # Ruling 4339: those kept before round 88 have standard headings.
    heading_style = models.CharField(max_length=10, default=Appearance.HeadingStyle.STANDARD)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        look = normalise_look({name: getattr(self, name) for name in LOOK})
        for name, value in look.items():
            setattr(self, name, value)
        super().save(*args, **kwargs)


class EarlierLook(StoredLook):
    """A look the club used before: the look settings and when it was replaced."""

    used_until = models.DateTimeField(db_index=True)

    class Meta:
        verbose_name = _("earlier look")
        verbose_name_plural = _("earlier looks")
        ordering = ["-used_until", "-id"]


class SavedStyle(StoredLook):
    """A look the club saved under a name of its own (Rulings 388, 402). Read only by the
    Appearance editor, never cached (Ruling 405)."""

    name = models.CharField(max_length=40)
    name_key = models.CharField(max_length=120, unique=True, editable=False)
    # Set when the style is created, never on a replacement: a button keeps its place.
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("saved style")
        verbose_name_plural = _("saved styles")
        ordering = ["saved_at", "id"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.name_key = style_key(self.name)
        super().save(*args, **kwargs)


class PlannedLook(StoredLook):
    """A saved style planned for a stretch of days (Rulings 808, 835, 839): a copy of its name
    and look at planning time, so changing or removing the style later changes nothing here.
    The families' pages wear it from the first to the last day, both included, in the club's
    time zone (Ruling 809); theming.plans looks it up."""

    name = models.CharField(max_length=40)
    starts_on = models.DateField()
    ends_on = models.DateField(db_index=True)
    planned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("planned look")
        verbose_name_plural = _("planned looks")
        # Decided even if code writes overlapping plans: the earliest first day wins.
        ordering = ["starts_on", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(ends_on__gte=F("starts_on")), name="plannedlook_ends_after_start"),
        ]

    def __str__(self):
        return self.name
