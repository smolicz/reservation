"""Turns the stored appearance into CSS custom properties."""
import copy
import hashlib
from dataclasses import dataclass

from django.templatetags.static import static
from django.utils import timezone
from django.utils.safestring import SafeString

from theming.links import links_of
from theming.models import LOOK, Appearance, club_name_of, normalise_heading, version_of
from theming.palette import (
    BLACK, WHITE, Palette, build_palettes, button_tint, contrast, mix, normalize_hex, oklab_mix, step_until,
)
from theming.plans import planned

DEFAULT_ACCENT = "#1f6f5c"

FONT_STACKS = {
    "standard": 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "rounded": '"Nunito", ui-rounded, "SF Pro Rounded", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "classic": '"Literata", ui-serif, Georgia, Cambria, "Times New Roman", serif',
    "modern": '"Figtree", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "legible": '"Atkinson Hyperlegible Next", Verdana, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
}

# Fonts that come with the site: (family, file stem, weight range). The files are in
# theming/static/theming/fonts/ (@fontsource-variable 5.3.1, SIL Open Font Licence 1.1).
FONT_FACES = {
    "rounded": ("Nunito", "nunito", "200 1000"),
    "classic": ("Literata", "literata", "200 900"),
    "modern": ("Figtree", "figtree", "300 900"),
    "legible": ("Atkinson Hyperlegible Next", "atkinson-hyperlegible-next", "200 800"),
}

# The two files of every family: the latin one is preloaded, latin-ext loads only
# when a name needs it. The ranges are the same in all four packages.
FONT_SUBSETS = (
    ("latin", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,"
              "U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"),
    ("latin-ext", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,"
                  "U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,"
                  "U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"),
)


def font_url(stem: str, subset: str) -> str:
    return static(f"theming/fonts/{stem}-{subset}-wght-normal.woff2")


# The club's own heading font (Rulings 5005, 5030): the types an upload is stored as, and the one
# family name the pages give it, whatever the file calls itself (Ruling 5027).
OWN_FONT_TYPES = frozenset({"font/woff2", "font/woff", "font/ttf", "font/otf"})
OWN_FAMILY = '"Club headings"'


# In the club's own file a word may be wider than its box: the club's name is a flex item and a
# month's name a table's caption, which break-word never shrinks below their longest word; a month
# then grew wider than its strip, its name ran under the arrows (Ruling 5060h, measured in Chromium).
OWN_FONT_WRAP_CSS = ".brand span,.month-grid caption{overflow-wrap:anywhere}"


def own_font_face_css(url: str) -> str:
    """The club's file as one family for every weight: a static file is drawn as it is and never
    thickened by the browser (Ruling 5030, measured); no format(), no unicode-range."""
    return (f"@font-face{{font-family:{OWN_FAMILY};font-style:normal;font-display:swap;"
            f"font-weight:100 900;src:url({url})}}")


def font_faces_css(family: str, stem: str, weights: str) -> str:
    return "".join(
        f'@font-face{{font-family:"{family}";font-style:normal;font-display:swap;'
        f'font-weight:{weights};src:url({font_url(stem, subset)}) format("woff2");'
        f"unicode-range:{ranges}}}"
        for subset, ranges in FONT_SUBSETS
    )

# The stored dark mode choice as the mode the pages show (Rulings 529, 538).
MODES = {Appearance.DarkMode.AUTO: "auto", Appearance.DarkMode.OFF: "light",
         Appearance.DarkMode.ON: "dark"}

# Larger text (Ruling 338): 18px at the usual 16px, scaled by the member's own setting. Every
# size on the members' pages is in rem, so this one root size scales them all.
LARGER_TEXT = "html{font-size:112.5%}"
# With Larger text, Large and Capitals step the rows' titles down below 22.5rem, as measured on
# round 91's compact rows (Rulings 4373a, 4373b): headings.css cannot tell the text size apart.
# On screen, as headings.css; ":root" outweighs its rules, which come later in the page.
LARGER_ROWS = {
    "large": "@media screen and (max-width:22.49rem){:root[data-headings=large] .session-text strong"
             "{font-size:1.125rem}}",
    "capitals": "@media screen and (max-width:22.49rem){:root[data-headings=capitals] .session-text strong"
                "{font-size:.875rem;letter-spacing:.025em}}",
}

# Agrees with SessionPicture.position_of (a test checks it); theming cannot import signups.
COVER_POSITIONS = {"top": "center top", "middle": "center", "bottom": "center bottom"}

# The plain page where more contrast is asked for, in forced colours and on paper: after the
# glow's rule and paper's, so it wins there (Rulings 1527, 2304).
COMFORT_RULE = "@media (prefers-contrast: more), (forced-colors: active), print{html body{background:var(--bg)}}"

# The soft glow (Rulings 1526, 1527): two radial glows from the top corners over the page
# colour, left and right in both languages, the sizes radii. `html body`, so it beats site.css's
# `body` rule, which comes later. Then the comfort rule.
GLOW_CSS = (
    "html body{background:"
    "radial-gradient(min(70vw, 60rem) 45rem at 0 0, var(--glow-a), transparent 70%) no-repeat,"
    "radial-gradient(min(70vw, 60rem) 45rem at 100% 0, var(--glow-b), transparent 70%) no-repeat,"
    "var(--bg)}"
) + COMFORT_RULE

# Paper (Rulings 2304, 2309, 2325): the scheme's grain tile over the page colour, 200px square,
# scrolling with the page as any background does, then the comfort rule. `html body`, as the glow.
# The outlined red button sits on the page itself; on the grain its fixed red fell short of
# 4.5:1, so it keeps the plain page under it (Ruling 2361).
PAPER_CSS = "html body{background:var(--grain) 0 0/200px 200px,var(--bg)}html body .danger{background:var(--bg)}" + COMFORT_RULE

# A dark logo on a dark page (Rulings 3201, 3224): the club-colour header's white plate
# (site.css), for the header's logo and the welcome card's own (not the beside cover's picture).
# On screens only (Ruling 3260c): printed from a dark device the logo keeps its size.
PLATE_CSS = "@media screen{.brand img,.welcome>img{background:#fff;padding:4px;border-radius:min(var(--radius),8px)}}"

# The notice band on a dark page under a coloured header, the club colour's or the second
# colour's (Rulings 3702, 3752a, 4040): the cards' colour, not site.css's club-colour mix, so the
# header and its edge stand out from it. (0,2,0) over site.css's `.notice-band`.
NOTICE_DARK_CSS = ":root .notice-band{background:var(--card)}"
# Elsewhere site.css tints the notice band with the club colour's share of the cards' colour:
# `color-mix(in srgb, var(--accent) 12%, var(--card))`.
NOTICE_TINT = 0.12


def notice_band(palette: Palette) -> str:
    """The notice band's colour on a page in ``palette`` as site.css mixes it (Ruling 4051b):
    ``color-mix(in srgb, …)`` blends the club colour and the cards' colour per channel in sRGB, as
    ``mix`` does. Not on a dark page under a coloured header, whose band is the cards' colour
    (NOTICE_DARK_CSS)."""
    return mix(palette.accent, palette.card, NOTICE_TINT)

# The session pictures in the club's colours (Rulings 4221-4223, 4228, 4251a, 4251b): tint.css's
# cover tints as SVG filters on the <img> itself. CSS grayscale()'s weights and the cover's
# contrast(); the soft tint's opacity; the cover's dimming on dark pages, of the duotone (its --dim)
# and of the picture under the soft tint (site.css's brightness).
GREY_WEIGHTS = (0.2126, 0.7152, 0.0722)
DUO_CONTRAST = 1.1
SOFT_SHARE = 0.35
DUO_DIM = 0.7
PICTURE_DIM = 0.85
PICTURE_SVG = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'
               "{light}{dark}</svg>")
PICTURE_FILTER = ('<filter id="{id}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
                  "{steps}</filter>")


def grain_url(palette: Palette) -> str:
    """The grain tile for ``palette`` (Rulings 2302, 2321): dark specks on a light page,
    light ones on a dark page, whichever scheme the page shows; an SVG background would follow
    the device's."""
    dark_page = contrast(WHITE, palette.bg) > contrast(BLACK, palette.bg)
    return static(f"theming/textures/paper{'-dark' if dark_page else ''}.svg")

# (card radius, button radius)
RADII = {
    "square": ("4px", "4px"),
    "soft": ("10px", "10px"),
    "round": ("18px", "999px"),
}


# Backgrounds that links sit on in Django 5.2's organiser area: --body-bg,
# --darkened-bg, --selected-bg and --selected-row from admin/css/base.css
# (light) and admin/css/dark_mode.css (dark).
ADMIN_LIGHT_BACKGROUNDS = ("#ffffff", "#f8f8f8", "#e4e4e4", "#ffffcc")
ADMIN_DARK_BACKGROUNDS = ("#121212", "#212121", "#1b1b1b", "#00363a")


def admin_links(light: Palette, dark: Palette) -> tuple[str, str]:
    """(light, dark) link colours readable on every organiser-area background."""
    return (
        step_until(light.link, BLACK, ADMIN_LIGHT_BACKGROUNDS),
        step_until(dark.link, WHITE, ADMIN_DARK_BACKGROUNDS),
    )


def _declare(groups) -> str:
    """``[(colour, (name, ...)), ...]`` as ``name:colour;`` declarations."""
    return "".join(f"{name}:{colour};" for colour, names in groups for name in names)


def _admin_light(palette: Palette, link: str) -> str:
    return _declare([
        (palette.link, ("--primary", "--secondary", "--header-bg", "--button-bg",
                        "--default-button-bg")),
        (link, ("--link-fg", "--link-selected-fg")),
        (mix(BLACK, palette.link, 0.15), ("--breadcrumbs-bg", "--button-hover-bg",
                                          "--default-button-hover-bg")),
        (WHITE, ("--header-color", "--header-branding-color", "--header-link-color",
                 "--breadcrumbs-fg", "--breadcrumbs-link-fg", "--button-fg", "--primary-fg")),
        (palette.text, ("--link-hover-color",)),
    ])


def _admin_dark(palette: Palette, link: str) -> str:
    # The header keeps its light colours (white on the light link colour).
    return _declare([
        (link, ("--link-fg", "--link-selected-fg")),
        (palette.text, ("--link-hover-color",)),
        (palette.accent, ("--button-bg", "--default-button-bg", "--button-hover-bg",
                          "--default-button-hover-bg")),
        (palette.on_accent, ("--button-fg",)),
    ])


def _colours(palette: Palette, second: bool = False, glow: bool = False, paper: bool = False) -> str:
    """The palette's custom properties. The second colour's only when the club chose one
    (§8.2): without them site.css falls back to the club colour's. The glow's only with a soft
    glow, ``transparent`` for a scheme that has none (Ruling 1525), so it never shows the
    other scheme's. The grain's tile only on paper (Ruling 2321), so plain, tinted and glow
    pages stay byte for byte."""
    colours = (
        f"--bg:{palette.bg};--card:{palette.card};--text:{palette.text};"
        f"--muted:{palette.muted};--border:{palette.border};"
        f"--accent:{palette.accent};--on-accent:{palette.on_accent};"
        f"--accent-edge:{palette.edge};--link:{palette.link};"
        f"--header:{palette.header};--on-header:{palette.on_header};"
        f"--pattern:{palette.pattern};"
    )
    if second:
        colours += (
            f"--second:{palette.second};--on-second:{palette.on_second};"
            f"--second-edge:{palette.second_edge};"
        )
    if glow:
        colours += f"--glow-a:{palette.glow_a or 'transparent'};--glow-b:{palette.glow_b or 'transparent'};"
    if paper:
        colours += f"--grain:url({grain_url(palette)});"
    return colours


def _rgb(colour: str, alpha: str) -> str:
    """``#rrggbb`` at ``alpha`` opacity, written as site.css writes its own lines."""
    red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgb({red} {green} {blue} / {alpha})"


def _number(value: float) -> str:
    """At most four decimals, without trailing zeros; zero as 0 (Ruling 4222)."""
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _matrix(rows: list) -> str:
    """One feColorMatrix step: the three colour rows given, the alpha as it is. Each step's output
    is clamped to 0..1."""
    values = " ".join(_number(v) for row in rows + [[0, 0, 0, 1, 0]] for v in row)
    return f'<feColorMatrix type="matrix" values="{values}"/>'


def _duo_steps(palette: Palette, deep_share: float, ground: str, pale_share: float, dim: float) -> str:
    """tint.css's duotone in two steps (Ruling 4251b): the grey at contrast 1.1 in every channel,
    clamped as the cover's contrast() clamps it; then ``screen(deep, multiply(pale, grey))``, which
    is ``deep + (1 - deep) * pale * grey`` per channel, all of it times ``dim``."""
    deep = oklab_mix(palette.accent, BLACK, deep_share)
    pale = oklab_mix(palette.second or palette.accent, ground, pale_share)
    grey = [DUO_CONTRAST * w for w in GREY_WEIGHTS] + [0, (1 - DUO_CONTRAST) / 2]
    return _matrix([grey] * 3) + _matrix([[dim * (1 - d) * p, 0, 0, 0, dim * d] for d, p in zip(deep, pale)])


def _soft_steps(palette: Palette, dim: float) -> str:
    """tint.css's soft tint drawn as the cover draws it (Ruling 4251a): the club colour at .35 as
    a `color` blend over the picture, the browser's own blend, which keeps white white and black
    black; on dark pages over the picture dimmed first by ``dim``, the layer not. The picture's own
    alpha then cuts the colour off where the picture is transparent."""
    picture, dimmed = "SourceGraphic", ""
    if dim != 1:
        picture = "dim"
        dimmed = ('<feComponentTransfer in="SourceGraphic" result="dim">'
                  + "".join(f'<feFunc{c} type="linear" slope="{_number(dim)}"/>' for c in "RGB")
                  + "</feComponentTransfer>")
    return (f'{dimmed}<feFlood flood-color="{palette.accent}" flood-opacity="{_number(SOFT_SHARE)}"/>'
            f'<feBlend in2="{picture}" mode="color"/><feComposite in2="SourceAlpha" operator="in"/>')


def picture_filters(light: Palette, dark: Palette, tint: str) -> str:
    """The session pictures' two filters, ``pic-tint`` and ``pic-tint-dark``, in a hidden inline SVG
    (Ruling 4223), from each mode's own club colour and second colour; "" as taken. Both always:
    a filter that names a missing one is dropped. Not display:none, which drops the filters too."""
    if tint == "duo":
        steps = (_duo_steps(light, 0.65, WHITE, 0.25, 1.0), _duo_steps(dark, 0.45, "#cfccc6", 0.10, DUO_DIM))
    elif tint == "soft":
        steps = (_soft_steps(light, 1.0), _soft_steps(dark, PICTURE_DIM))
    else:
        return ""
    return PICTURE_SVG.format(light=PICTURE_FILTER.format(id="pic-tint", steps=steps[0]),
                              dark=PICTURE_FILTER.format(id="pic-tint-dark", steps=steps[1]))


@dataclass(frozen=True)
class Cover:
    large_url: str
    small_url: str
    width: int
    height: int
    small_width: int
    small_height: int
    position: str  # CSS object-position
    focus: str = "middle"  # the saved focus: top, middle or bottom
    style: str = "band"  # how it sits, as the home page shows it: band, tall or beside (Ruling 1430)
    tint: str = "none"  # its colours as the home page draws them: none, soft or duo (Ruling 1809)


@dataclass(frozen=True)
class Theme:
    club_name: str
    welcome_text: str
    light: Palette
    dark: Palette
    font_stack: str
    radius: str
    button_radius: str
    logo_url: str | None
    version: int = 0  # changes on every save and with a plan; keeps browsers from old icons
    cover: Cover | None = None
    header: str = "light"  # the band as the pages draw it: "light", "colour" or "second" (header_of)
    pattern: str = "none"  # the header band's pattern: "none", "dots", "waves" or "confetti"
    layout: str = "list"  # the home page's sessions: "list" or "cards" (picture cards)
    mode: str = "auto"  # "auto" follows the device; "light" or "dark" whatever it says (Ruling 538)
    font_faces: str = ""  # the @font-face rules of the text and heading families; empty for standard
    font_preload: str | None = None  # URL of the text font's latin file, for <link rel="preload">
    font: str = "standard"  # the saved text font; the drawn pictures write their facts in it
    second_colour: str = ""  # the chosen second colour as "#rrggbb", or "" for none
    heading_font: str = "standard"  # the headings' font choice, resolved: never "same"
    heading_stack: str = FONT_STACKS["standard"]  # --heading-font, only when it differs from font_stack
    heading_font_preload: str | None = None  # the heading family's latin file, if not the text font's
    # The club's own heading font, when chosen and stored (Ruling 5030): its address and the stored
    # name; the preload's type is the stored type then, else the bundled files' WOFF2.
    heading_file: str | None = None
    heading_file_name: str = ""
    heading_font_preload_type: str = "font/woff2"
    text_size: str = "standard"  # "standard" or "larger": the members' pages' root size
    logo_alone: bool = False  # the tick; the header shows the logo alone only with a logo_url
    logo_plate: bool = False  # a logo that sits on a white plate on dark pages (Rulings 3221-3224)
    contact_email: str = ""  # where families write with questions (Ruling 360); "" for none
    links: tuple[tuple[str, str], ...] = ()  # the club's links as (name, address), at most three
    notice: str = ""  # the club's notice as shown today (Ruling 506); "" for none or after its last day
    card_style: str = "soft"  # "soft", "outline" or "bold": how the cards stand out (Ruling 552)
    motion: str = "none"  # "none", "fade" or "rise": how the sessions appear when scrolling (Ruling 641)
    month_overview: bool = False  # a small calendar above the home page's list (Ruling 900)
    celebrate: bool = True  # the confirmation page's small celebration (Rulings 2806, 2822)
    glow: bool = False  # the soft glow behind the members' pages (Ruling 1505)
    # Paper's grain behind the members' pages (Rulings 2304, 2321). Not "paper": the glow's
    # comments and tests use that word for print.
    grain: bool = False
    # The header band's lower edge as the pages draw it (Rulings 1702, 1728): "straight", or
    # "curve", "slant" or "wave" with a coloured header, the club colour's or the second colour's
    # (Ruling 4051d). CSS only, never in css (Ruling 1703).
    edge: str = "straight"
    # The families' main buttons (Rulings 3901, 3921): "filled", "tinted", "outlined" or "bold",
    # the stored style; buttons.css draws all but filled (Ruling 3924).
    buttons: str = "filled"
    # The families' page titles and session names (Rulings 4336, 4337): "standard", "large" or
    # "capitals", the stored style; headings.css draws all but standard, on screen (Ruling 4327).
    # CSS only, never in css (Ruling 4337).
    heading_style: str = "standard"
    # The organiser area's (light, dark) palettes when they are not light and dark: without the
    # glow or the grain, which step the families' colours (Rulings 1508, 1540e, 2322).
    admin_palettes: tuple[Palette, Palette] | None = None
    welcome_style: str = "plain"  # "plain" or "headline": how the home page shows the welcome text (Ruling 2723)
    # The club colour as chosen, "#rrggbb": the palettes may draw it darker or lighter (Ruling 4123).
    accent_colour: str = DEFAULT_ACCENT
    # The session pictures' filters as the pages write them (Ruling 4223): an inline SVG with
    # pic-tint and pic-tint-dark, or "" as taken, so the pages stay byte for byte (Ruling 4234).
    picture_filters: str = ""

    @property
    def welcome_words(self) -> tuple[str, str, bool] | None:
        """The welcome text as a headline (Rulings 2703, 2723): (the first line, the rest, whether
        the first line is long), each part stripped and the rest keeping its own line breaks; a
        first line of more than 90 characters is long (Ruling 2705). None with the plain style,
        without a text, or when the text starts with a blank line: the text then shows plain.
        (The form strips the text, so only a row written elsewhere starts with one.)"""
        if self.welcome_style != "headline" or not self.welcome_text:
            return None
        text = self.welcome_text.replace("\r\n", "\n").replace("\r", "\n")
        lead, _break, rest = text.partition("\n")
        lead = lead.strip()
        if not lead:
            return None
        return lead, rest.strip(), len(lead) > 90

    @property
    def welcome_logo(self) -> bool:
        """The welcome card shows the logo: there is one, and the header does not already show
        it large, alone (Rulings 2905, 2925)."""
        return bool(self.logo_url) and not self.logo_alone

    @property
    def show_welcome_card(self) -> bool:
        """The home page has a welcome card (Rulings 438, 2925): for the welcome text; for the
        logo over a cover, unless the header shows it alone; or for a picture beside, which
        lives in the card. A logo with nothing else is in the header already."""
        return bool(
            self.welcome_text
            or (self.welcome_logo and self.cover is not None)
            or (self.cover is not None and self.cover.style == "beside")
        )

    @property
    def icon_url(self) -> str:
        return self.logo_url or f"/favicon.svg?v={self.version}"

    @property
    def theme_color_light(self) -> str:
        # The club colour, over the light band too (round 22); the band's own with the second
        # colour's, so the browser bar and the band agree (Ruling 4033).
        return self.light.header if self.header == "second" else self.light.accent

    @property
    def theme_color_dark(self) -> str:
        return self.dark.header

    @property
    def has_second(self) -> bool:
        return bool(self.second_colour)

    def _shape(self) -> str:
        # Only a heading font of its own: without it the CSS is as before round 28 (Ruling 314).
        heading = f"--heading-font:{self.heading_stack};" if self.heading_stack != self.font_stack else ""
        return (
            f"--font:{self.font_stack};{heading}--radius:{self.radius};"
            f"--radius-button:{self.button_radius};"
        )

    def _card_props(self, palette: Palette) -> str:
        """The cards' line and shadow in ``palette``'s colours (Rulings 555-557, 567-570), read
        by site.css's .card rule. Nothing for soft: the rule's own values are today's look.
        Outlined: a thin line of the text colour, 30 % in light and 28 % in dark, so it shows
        at least 1.5:1 against card and page. Bold: a 2px line in the text colour and a solid
        offset shadow in the outline shade, which keeps 3:1 against card and page."""
        if self.card_style == "outline":
            alpha = ".28" if palette == self.dark else ".30"
            return f"--card-line:1px solid {_rgb(palette.text, alpha)};--card-shadow:none;"
        if self.card_style == "bold":
            return f"--card-line:2px solid {palette.text};--card-shadow:4px 4px 0 {palette.edge};"
        return ""

    def button_colours(self, palette: Palette) -> tuple[str, str, str] | None:
        """The tinted and outlined buttons' (tint, hover, words) in ``palette``'s (Rulings 3928-3930,
        4142), worked out by ``button_tint`` against the cards, the page and any glow or grain.
        None for filled and bold, which draw with the palette's own colours."""
        if self.buttons not in ("tinted", "outlined"):
            return None
        return button_tint(palette, WHITE if palette == self.dark else BLACK, self.grain)

    def _button_props(self, palette: Palette) -> str:
        """``button_colours`` as the custom properties buttons.css reads. Nothing for filled and
        bold: their pages stay byte for byte."""
        colours = self.button_colours(palette)
        if colours is None:
            return ""
        tint, hover, ink = colours
        return f"--btn-tint:{tint};--btn-hover:{hover};--btn-ink:{ink};"

    @property
    def _text(self) -> str:
        # Nothing for Standard: the CSS stays as before round 30. With Larger text, Large and
        # Capitals add the rows' step-down; Standard headings nothing (Ruling 4373b).
        if self.text_size != "larger":
            return ""
        return LARGER_TEXT + LARGER_ROWS.get(self.heading_style, "")

    @property
    def _glow(self) -> str:
        # Nothing without a glow: plain and tinted stay byte for byte (Ruling 1524).
        return GLOW_CSS if self.glow else ""

    @property
    def _paper(self) -> str:
        # Nothing without paper: plain, tinted and glow stay byte for byte (Ruling 2325).
        return PAPER_CSS if self.grain else ""

    @property
    def _plate(self) -> str:
        # Nothing without a dark logo: every other theme stays byte for byte (Ruling 3224).
        return PLATE_CSS if self.logo_plate else ""

    @property
    def _own_wrap(self) -> str:
        # Nothing without the club's own file: every other theme stays byte for byte (Ruling 5060h).
        return OWN_FONT_WRAP_CSS if self.heading_file else ""

    def _plate_in(self, mode: str) -> str:
        # The dark logo's plate in ``mode``'s CSS: never on a light page (Ruling 3224).
        return self._plate if mode == "dark" else ""

    @property
    def coloured_header(self) -> bool:
        """The band in a colour, the club colour's or the second colour's: base.html marks it
        site-header-colour, whose logo site.css always sets on the white plate (Rulings 3224, 4032)."""
        return self.header != "light"

    def logo_on_plate(self, mode: str) -> bool:
        """Whether the pages draw the header's logo on its white plate in ``mode`` ("light" or
        "dark"), from the code they draw it with (Ruling 4151b): on a coloured band always, on
        a dark page also a logo that needs it (PLATE_CSS)."""
        return self.coloured_header or bool(self._plate_in(mode))

    @property
    def _notice(self) -> str:
        # Nothing without a notice today: every other theme stays byte for byte (Ruling 3702).
        # Nothing under the light header either, whose dark band is the cards' colour: there the
        # notice band keeps site.css's tint of the club colour (Ruling 3752a). The second colour's
        # band is a coloured header too (Ruling 4040).
        return NOTICE_DARK_CSS if self.notice and self.header != "light" else ""

    @property
    def css(self) -> SafeString:
        light, dark = self.light, self.dark
        return SafeString(
            f":root{{color-scheme:light dark;{_colours(light, self.has_second, self.glow, self.grain)}"
            f"{self._card_props(light)}{self._button_props(light)}{self._shape()}}}"
            f"{self._text}{self._glow}{self._paper}"
            f"@media (prefers-color-scheme: dark){{:root{{{_colours(dark, self.has_second, self.glow, self.grain)}"
            f"{self._card_props(dark)}{self._button_props(dark)}}}{self._plate_in('dark')}{self._notice}}}"
            f"{self.font_faces}{self._own_wrap}"
        )

    @property
    def page_css(self) -> SafeString:
        """The members' pages' own CSS: the mode's colours on screen (always light or always
        dark: one palette, and "only" keeps browsers from changing it, Rulings 529, 539), then in
        every mode the light colours on paper, last so they win there (Ruling 540)."""
        screen = self.css if self.mode == "auto" else self.css_for_mode(self.mode, only=True, text=True)
        light = self.light
        return SafeString(
            f"{screen}@media print{{:root{{color-scheme:light;{_colours(light, self.has_second, self.glow, self.grain)}"
            f"{self._card_props(light)}}}}}"
        )

    @property
    def admin_css(self) -> SafeString:
        """Club colours for the organiser area, via the admin's own variables.

        Django's admin sets its light and dark variables on ``:root`` and on
        ``html[data-theme=…]`` (set by its colour-theme toggle), so the light
        block matches both to win in every mode.
        """
        light, dark = self.admin_palettes or (self.light, self.dark)
        light_link, dark_link = admin_links(light, dark)
        dark = _admin_dark(dark, dark_link)
        return SafeString(
            f":root,html[data-theme]{{{_admin_light(light, light_link)}}}"
            f'@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{{dark}}}}}'
            f'html[data-theme="dark"]{{{dark}}}'
        )

    def css_for_mode(self, mode: str, only: bool = False, text: bool = False) -> SafeString:
        """One mode's variables. `only` also refuses browsers' own darkening of the page
        (Chrome's and Samsung Internet's "dark websites"), for a club that keeps its pages light.
        `text` adds the text size, the cards' style, the buttons' colours, the soft glow and the
        grain, for members' pages and the editor's previews: the programme and the poster size their
        text for paper and have no cards, no buttons, no glow and no grain, not even its tile (§8.1,
        Rulings 567, 1528, 2325, 3930)."""
        mode = "dark" if mode == "dark" else "light"
        palette = self.dark if mode == "dark" else self.light
        scheme = f"only {mode}" if only else mode
        cards = self._card_props(palette) + self._button_props(palette) if text else ""
        plate = self._plate_in(mode)
        notice = self._notice if mode == "dark" else ""  # nor the band's card colour (Ruling 3702)
        return SafeString(
            f":root{{color-scheme:{scheme};{_colours(palette, self.has_second, self.glow, self.grain and text)}"
            f"{cards}{self._shape()}}}{plate}{notice}"
            f"{self._text + self._glow + self._paper if text else ''}"
            f"{self.font_faces}{self._own_wrap}"
        )


def second_colour_of(value: str) -> str:
    """A stored second colour as the pages show it: "#rrggbb", or "" for none (blank, or
    a value written outside save() that is not a colour)."""
    value = (value or "").strip()
    try:
        return normalize_hex(value) if value else ""
    except ValueError:
        return ""


def notice_of(appearance: Appearance, now=None) -> str:
    """The notice as the pages show it today, or on the day of ``now``: the text on one line, or
    "" when there is none or its last day has passed in the club's time zone (Rulings 483, 506).
    Decided per call, never cached, so it goes at midnight without a save."""
    text = " ".join((appearance.notice_text or "").split())
    until = appearance.notice_until
    if text and (until is None or until >= timezone.localdate(now)):
        return text
    return ""


def cover_style_of(appearance: Appearance) -> str:
    """How the cover sits on the home page, decided once (Ruling 1430): the saved style if this
    version knows it, else the band; beside only with welcome text or a logo, else nothing
    would sit beside it (``Theme.show_welcome_card`` then draws the card for the picture)."""
    style = appearance.cover_style
    if style not in Appearance.CoverStyle.values:
        return "band"
    if style == "beside" and not (appearance.welcome_text or appearance.logo_type):
        return "band"
    return str(style)


def cover_tint_of(appearance: Appearance) -> str:
    """The cover's colours as the home page draws them (Ruling 1809): the stored tint if this
    version knows it, else as taken. Only a known value: it becomes a class name."""
    tint = appearance.cover_tint
    return str(tint) if tint in Appearance.CoverTint.values else "none"


def picture_tint_of(appearance: Appearance) -> str:
    """The session pictures' colours as the pages draw them (Ruling 4223): the stored tint if this
    version knows it, else as taken."""
    tint = appearance.session_tint
    return str(tint) if tint in Appearance.CoverTint.values else "none"


def welcome_style_of(appearance: Appearance) -> str:
    """How the home page shows the welcome text (Ruling 2723): the stored style if this version
    knows it, else plain. Only a known value: the page's markup follows it."""
    style = appearance.welcome_style
    return str(style) if style in Appearance.WelcomeStyle.values else "plain"


def header_of(appearance) -> str:
    """"light", "colour" or "second" as the pages draw the band, decided once (Rulings 4002,
    4022): "second" only with a second colour; without one, or with one that is not a colour, the
    club colour. A value this version does not know is light, as it always was. The stored value
    is never rewritten, so choosing a second colour again brings the band back."""
    if appearance.header == Appearance.Header.SECOND:
        return "second" if second_colour_of(appearance.second_colour) else "colour"
    return "colour" if appearance.header == Appearance.Header.COLOUR else "light"


def edge_of(appearance: Appearance) -> str:
    """The edge the pages draw, decided once (Ruling 1702): the stored shape with a coloured
    header, the club colour's or the second colour's (Ruling 4021), if this version knows it;
    straight with the light header, whose band is nearly the page's colour. Only a known value:
    it becomes a class name on every page."""
    if header_of(appearance) != "light" and appearance.edge in Appearance.Edge.values:
        return str(appearance.edge)
    return "straight"


def buttons_of(appearance: Appearance) -> str:
    """The main buttons' style as the pages draw it (Ruling 3922): the stored one, whatever else is
    chosen, if this version knows it, else filled. Only a known value: it becomes an attribute
    on every page."""
    style = appearance.buttons
    return str(style) if style in Appearance.ButtonStyle.values else "filled"


def heading_style_of(appearance: Appearance) -> str:
    """The headings' style as the pages draw it (Ruling 4337): the stored one if this version
    knows it, else standard. Only a known value: it becomes an attribute on every page."""
    style = appearance.heading_style
    return str(style) if style in Appearance.HeadingStyle.values else "standard"


def planned_version(base: int, stamp) -> int:
    """The theme's version: the saved one without a plan, byte for byte; with one, a number
    from it and the plan's ``(id, planned_at)``, so the icons, the favicon and the share
    picture drawn in the plan's colours are not served from a cache after it (Ruling 832)."""
    if stamp is None:
        return base
    plan_id, planned_at = stamp
    digest = hashlib.sha256(f"{base}:{plan_id}:{version_of(planned_at)}".encode()).hexdigest()
    return int(digest[:13], 16)


def theme_from(appearance: Appearance) -> Theme:
    try:
        normalize_hex(appearance.accent)
        accent = appearance.accent
    except ValueError:
        accent = DEFAULT_ACCENT  # a row written outside save()
    second = second_colour_of(appearance.second_colour)
    glow = appearance.background == Appearance.Background.GLOW
    paper = appearance.background == Appearance.Background.PAPER
    header = header_of(appearance)
    colours = {
        "tinted": appearance.background == Appearance.Background.TINTED,
        "coloured_header": header != "light",
        "second": second or None,
        "second_header": header == "second",  # the band in the second colour (Rulings 4028, 4029)
    }
    light, dark = build_palettes(accent, **colours, glow=glow, paper=paper)
    radius, button_radius = RADII.get(appearance.corners, RADII["soft"])
    base = version_of(appearance.updated_at)
    # Decided by the type: the cached appearance carries no logo bytes. The logo's and the
    # cover's bytes never change with a plan, and their views check exactly this version
    # (Ruling 832).
    logo_url = f"/brand/logo?v={base}" if appearance.logo_type else None
    cover = None
    if appearance.cover_width:
        cover = Cover(
            large_url=f"/brand/cover/large.jpg?v={base}",
            small_url=f"/brand/cover/small.jpg?v={base}",
            width=appearance.cover_width,
            height=appearance.cover_height,
            small_width=appearance.cover_small_width,
            small_height=appearance.cover_small_height,
            position=COVER_POSITIONS.get(appearance.cover_focus, COVER_POSITIONS["middle"]),
            focus=appearance.cover_focus,
            style=cover_style_of(appearance),
            tint=cover_tint_of(appearance),
        )
    face = FONT_FACES.get(appearance.font)
    # Resolved here too: the preview builds unsaved looks (§8.8). A value this version does
    # not know counts as "same".
    heading = normalise_heading(appearance.font, appearance.heading_font)
    heading_font = heading if heading in FONT_STACKS else appearance.font
    # The heading family's files, unless they are the text font's (Ruling 315).
    heading_face = FONT_FACES.get(heading_font)
    if heading_face == face:
        heading_face = None
    # The club's own file, when it is chosen and stored with a type the pages know (Ruling 5030):
    # the headings name it first and fall back to the text font, letter by letter. The text font
    # stays the resolved key, so the pictures and icons draw as before (Ruling 5032). The same
    # version as the logo's: its bytes never change with a plan.
    own_file = None
    if heading == Appearance.HeadingFont.OWN and appearance.heading_font_type in OWN_FONT_TYPES:
        own_file = f"/brand/heading-font?v={base}"
    font_stack = FONT_STACKS.get(appearance.font, FONT_STACKS["standard"])
    return Theme(
        club_name=club_name_of(appearance),
        welcome_text=appearance.welcome_text,
        welcome_style=welcome_style_of(appearance),
        light=light,
        dark=dark,
        font_stack=font_stack,
        radius=radius,
        button_radius=button_radius,
        logo_url=logo_url,
        version=planned_version(base, getattr(appearance, "plan_stamp", None)),
        cover=cover,
        header=header,
        # Only a known value: it becomes a class name on every page.
        pattern=appearance.pattern if appearance.pattern in Appearance.Pattern.values else "none",
        layout=appearance.layout if appearance.layout in Appearance.Layout.values else "list",
        mode=MODES.get(appearance.dark_mode, "auto"),  # an unknown value follows the device
        font_faces=(font_faces_css(*face) if face else "")
        + (font_faces_css(*heading_face) if heading_face else "")
        + (own_font_face_css(own_file) if own_file else ""),
        font_preload=font_url(face[1], "latin") if face else None,
        font=appearance.font,
        second_colour=second,
        heading_font=heading_font,
        heading_stack=f"{OWN_FAMILY}, {font_stack}" if own_file else FONT_STACKS.get(heading_font, FONT_STACKS["standard"]),
        heading_font_preload=own_file or (font_url(heading_face[1], "latin") if heading_face else None),
        heading_file=own_file,
        heading_file_name=appearance.heading_font_name if own_file else "",
        heading_font_preload_type=appearance.heading_font_type if own_file else "font/woff2",
        text_size="larger" if appearance.text_size == Appearance.TextSize.LARGER else "standard",
        logo_alone=bool(appearance.logo_alone),
        logo_plate=bool(logo_url and appearance.logo_dark_plate),
        contact_email=(appearance.contact_email or "").strip(),
        links=links_of(appearance.links),
        notice=notice_of(appearance),
        # Only a known value, as for the pattern (Ruling 567).
        card_style=appearance.card_style if appearance.card_style in Appearance.CardStyle.values else "soft",
        # Only a known value: it becomes an attribute on every page (Ruling 641).
        motion=appearance.motion if appearance.motion in Appearance.Motion.values else "none",
        month_overview=bool(appearance.month_overview),
        celebrate=bool(appearance.celebrate),
        glow=glow,
        grain=paper,
        admin_palettes=build_palettes(accent, **colours) if glow or paper else None,
        edge=edge_of(appearance),
        buttons=buttons_of(appearance),
        heading_style=heading_style_of(appearance),
        accent_colour=normalize_hex(accent),
        picture_filters=picture_filters(light, dark, picture_tint_of(appearance)),
    )


def current_theme() -> Theme:
    """The look the families see today: the club's own, or the plan for today's (Ruling 833).
    For their pages, the emails, the pictures, the icons, the poster and the programme."""
    return theme_from(planned(Appearance.load()))


def club_name() -> str:
    return club_name_of(Appearance.load())


def own_theme() -> Theme:
    """The club's own look, whatever is planned: for the organiser area (Ruling 833)."""
    return theme_from(Appearance.load())


def preview_theme(look: dict) -> Theme:
    """The families' look of today with ``look`` (a look code's sixteen values, the headings
    standard for a ``look3/`` code, the buttons filled too for a ``look2/`` one and the edge
    straight as well for a ``look1/`` one) on a copy, for a browser with a preview (Ruling 1022).
    The copy keeps ``updated_at`` and any plan's stamp, so the versions, and the icons they name,
    stay the families'; all sixteen values are replaced, so a plan's look is set aside. The cached
    appearance is never changed."""
    worn = copy.copy(planned(Appearance.load()))  # shallow is enough: theme_from reads strings
    for name in LOOK:
        setattr(worn, name, look[name])
    return theme_from(worn)
