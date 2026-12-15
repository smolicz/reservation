"""Turns the stored appearance into CSS custom properties."""
from dataclasses import dataclass

from django.conf import settings
from django.utils.safestring import SafeString

from theming.models import Appearance
from theming.palette import Palette, build_palettes, normalize_hex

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


def _colours(palette: Palette) -> str:
    return (
        f"--bg:{palette.bg};--card:{palette.card};--text:{palette.text};"
        f"--muted:{palette.muted};--border:{palette.border};"
        f"--accent:{palette.accent};--on-accent:{palette.on_accent};"
        f"--link:{palette.link};"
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
