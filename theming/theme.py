"""Turns the stored appearance into CSS custom properties."""
from dataclasses import dataclass

from django.conf import settings
from django.utils.safestring import SafeString

from theming.models import Appearance
from theming.palette import (
    BLACK, WHITE, Palette, build_palettes, mix, normalize_hex, step_until,
)

DEFAULT_ACCENT = "#1f6f5c"

FONT_STACKS = {
    "standard": 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "rounded": 'ui-rounded, "SF Pro Rounded", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "classic": 'ui-serif, Georgia, Cambria, "Times New Roman", serif',
}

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


def _colours(palette: Palette) -> str:
    return (
        f"--bg:{palette.bg};--card:{palette.card};--text:{palette.text};"
        f"--muted:{palette.muted};--border:{palette.border};"
        f"--accent:{palette.accent};--on-accent:{palette.on_accent};"
        f"--accent-edge:{palette.edge};--link:{palette.link};"
    )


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

    @property
    def icon_url(self) -> str:
        return self.logo_url or "/favicon.svg"

    @property
    def theme_color_light(self) -> str:
        return self.light.accent

    @property
    def theme_color_dark(self) -> str:
        return self.dark.card

    def _shape(self) -> str:
        return (
            f"--font:{self.font_stack};--radius:{self.radius};"
            f"--radius-button:{self.button_radius};"
        )

    @property
    def css(self) -> SafeString:
        return SafeString(
            f":root{{color-scheme:light dark;{_colours(self.light)}{self._shape()}}}"
            f"@media (prefers-color-scheme: dark){{:root{{{_colours(self.dark)}}}}}"
        )

    @property
    def admin_css(self) -> SafeString:
        """Club colours for the organiser area, via the admin's own variables.

        Django's admin sets its light and dark variables on ``:root`` and on
        ``html[data-theme=…]`` (set by its colour-theme toggle), so the light
        block matches both to win in every mode.
        """
        light_link, dark_link = admin_links(self.light, self.dark)
        dark = _admin_dark(self.dark, dark_link)
        return SafeString(
            f":root,html[data-theme]{{{_admin_light(self.light, light_link)}}}"
            f'@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{{dark}}}}}'
            f'html[data-theme="dark"]{{{dark}}}'
        )

    def css_for_mode(self, mode: str) -> SafeString:
        mode = "dark" if mode == "dark" else "light"
        palette = self.dark if mode == "dark" else self.light
        return SafeString(
            f":root{{color-scheme:{mode};{_colours(palette)}{self._shape()}}}"
        )


def theme_from(appearance: Appearance) -> Theme:
    try:
        normalize_hex(appearance.accent)
        accent = appearance.accent
    except ValueError:
        accent = DEFAULT_ACCENT  # a row written outside save()
    light, dark = build_palettes(
        accent, tinted=appearance.background == Appearance.Background.TINTED
    )
    radius, button_radius = RADII.get(appearance.corners, RADII["soft"])
    logo_url = None
    if appearance.logo:
        logo_url = f"/brand/logo?v={int(appearance.updated_at.timestamp())}"
    return Theme(
        club_name=club_name_of(appearance),
        welcome_text=appearance.welcome_text,
        light=light,
        dark=dark,
        font_stack=FONT_STACKS.get(appearance.font, FONT_STACKS["standard"]),
        radius=radius,
        button_radius=button_radius,
        logo_url=logo_url,
    )


def club_name_of(appearance: Appearance) -> str:
    return appearance.club_name.strip() or settings.CLUB_NAME


def current_theme() -> Theme:
    return theme_from(Appearance.load())


def club_name() -> str:
    return club_name_of(Appearance.load())
