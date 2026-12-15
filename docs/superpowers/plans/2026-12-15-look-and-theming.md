# Look, Feel and Club Theming Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let each club set its own accessible look in the organiser area, refresh the member pages, and add link previews, calendar files, a privacy page, a language switch and a printable attendance list.

**Architecture:** A new Django app `theming` owns the appearance settings (one database row), a pure-Python palette engine that guarantees WCAG 2.2 AA contrast, and a `Theme` object that renders CSS custom properties. Member templates in `signups` read those properties; the static stylesheet uses only variables. Organiser features hook into the existing Django admin.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS, a few lines of vanilla JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-15-look-and-theming-design.md` (read its "How it works" and "Settled after the builder check" sections; the palette rules there are binding).

## Global Constraints

- Run tests from the repo root as `. .venv/bin/activate && DEBUG=1 pytest -q`. The full suite must pass before every commit.
- No new runtime dependencies: `[project].dependencies` in `pyproject.toml` stays as it is.
- No page, stylesheet or script loads anything from another server. No `http://` or `https://` URL in static files or templates except links built from `settings.SITE_URL`.
- Every page works without JavaScript; scripts only enhance.
- `signups/static/signups/site.css` stays under 20 KB; `signups/static/signups/steppers.js` under 4 KB.
- Contrast: text pairs at least 4.5:1, control borders and focus outlines at least 3:1 (WCAG 2.2 formula), in light and dark mode, for every colour.
- CSS emitted by the app is built only from validated hex colours and fixed choices. Free text (club name, welcome text, session fields) is always HTML-escaped and never written into CSS.
- All user-facing text goes through Django translation (`{% translate %}`, `gettext`). Do not edit `locale/` before Task 8; Task 8 translates everything.
- Keep existing test hooks working: `data-error`, `data-late-warning`, `data-outcome`, the `website` honeypot, and every text existing tests assert on. Change an existing test only where the spec changes the behaviour it checks, and say so in your report.
- Commit messages: a `feat:`/`fix:`/`docs:` subject, and end with these two lines:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. A colour typed as `#ABC`, `1f6f5c`, ` #1F6F5C ` or `red` is normalised to `#rrggbb` or rejected with a clear message, never stored raw. (Task 1 and Task 2 tests.)
2. A logo that is an SVG or HTML file renamed to `.png`, or is over 300 KB, is refused; removing a logo works. (Task 3 tests.)
3. Preview query values such as `accent=red;}</style><script>` fall back to defaults; club names like `<b>&"` or starting with a space or emoji come out escaped in pages, meta tags and the SVG icon. (Task 2 and Task 3 tests.)
4. Session text with commas, semicolons, backslashes, newlines and long non-ASCII titles produces a valid calendar file: escaped, folded at 75 octets without splitting a UTF-8 character, CRLF line ends. (Task 6 tests.)
5. A session overbooked by organiser-added sign-ups (taken above the maximum) shows "22 of 20 places taken" with the bar capped at 100 %; a session without a maximum shows no bar. (Task 4 tests.)

---

### Task 1: Palette engine

**Files:**
- Create: `theming/__init__.py`, `theming/apps.py`, `theming/palette.py`
- Modify: `config/settings.py` (add `"theming"` as the **first** entry of `INSTALLED_APPS`, so its templates can override the admin's), `pyproject.toml` (`include = ["config*", "signups*", "modules*", "theming*"]`, and `theming = ["templates/**/*", "static/**/*"]` under package-data)
- Test: `tests/test_palette.py`

**Interfaces:**
- Produces, in `theming/palette.py`:
  - Constants `LIGHT_BG = "#f7f5f0"`, `LIGHT_CARD = "#ffffff"`, `LIGHT_TEXT = "#1b2327"`, `LIGHT_MUTED = "#56636a"`, `LIGHT_BORDER = "#7b878c"`, `DARK_BG = "#121719"`, `DARK_CARD = "#1b2225"`, `DARK_TEXT = "#e7ecea"`, `DARK_MUTED = "#a3b0b3"`, `DARK_BORDER = "#7d8a8e"`, `WHITE = "#ffffff"`, `INK = "#0b0f10"`, `BLACK = "#000000"`, `TEXT_MIN = 4.5`, `UI_MIN = 3.0`.
  - `normalize_hex(value: str) -> str` returns lowercase `#rrggbb`; accepts optional `#`, 3 or 6 hex digits, surrounding spaces, any case; raises `ValueError` otherwise.
  - `contrast(a: str, b: str) -> float` (WCAG 2.2 relative-luminance ratio).
  - `mix(a: str, b: str, amount: float) -> str`: `amount` is the share of `a`; per sRGB channel, `round()`.
  - `@dataclass(frozen=True) class Palette` with `bg, card, text, muted, border, accent, on_accent, link: str` and `adjusted: bool`.
  - `build_palettes(accent: str, tinted: bool = False) -> tuple[Palette, Palette]` returning `(light, dark)`.
- `theming/apps.py`: `ThemingConfig`, `name = "theming"`, `verbose_name = _("Website")`.

- [ ] **Step 1: Write the failing tests in `tests/test_palette.py`**

```python
from itertools import product

import pytest

from theming.palette import (
    DARK_BG, LIGHT_BG, INK, WHITE, TEXT_MIN, UI_MIN,
    build_palettes, contrast, mix, normalize_hex,
)

PRESET_COLOURS = ["#1f6f5c", "#1d5fa8", "#a23b72", "#f2b705", "#e4572e", "#3d4a5c"]
GRID = ["#%02x%02x%02x" % c for c in product(range(0, 256, 51), repeat=3)]


@pytest.mark.parametrize("raw,expected", [
    ("#1f6f5c", "#1f6f5c"), ("1F6F5C", "#1f6f5c"), ("  #1F6F5C ", "#1f6f5c"), ("#AbC", "#aabbcc"),
])
def test_normalize_hex_accepts(raw, expected):
    assert normalize_hex(raw) == expected


@pytest.mark.parametrize("raw", ["red", "#12345", "#1234567", "", "#ggg", "rgb(1,2,3)", "#12;}"])
def test_normalize_hex_rejects(raw):
    with pytest.raises(ValueError):
        normalize_hex(raw)


def test_contrast_matches_wcag_reference_values():
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast("#ffffff", "#ffffff") == pytest.approx(1.0)
    assert contrast("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)


def test_mix_endpoints_and_middle():
    assert mix("#000000", "#ffffff", 1.0) == "#000000"
    assert mix("#000000", "#ffffff", 0.0) == "#ffffff"
    assert mix("#000000", "#ffffff", 0.5) == "#808080"


@pytest.mark.parametrize("accent", PRESET_COLOURS + GRID)
@pytest.mark.parametrize("tinted", [False, True])
def test_every_colour_gives_readable_palettes(accent, tinted):
    for p in build_palettes(accent, tinted):
        for fg in (p.text, p.muted, p.link):
            assert contrast(fg, p.bg) >= TEXT_MIN and contrast(fg, p.card) >= TEXT_MIN
        assert contrast(p.on_accent, p.accent) >= TEXT_MIN
        assert contrast(p.border, p.card) >= UI_MIN and contrast(p.border, p.bg) >= UI_MIN


def test_plain_backgrounds_and_unchanged_light_buttons():
    light, dark = build_palettes("#1f6f5c")
    assert (light.bg, dark.bg) == (LIGHT_BG, DARK_BG)
    assert light.accent == "#1f6f5c" and light.on_accent == WHITE and light.adjusted is False


def test_sunshine_keeps_yellow_buttons_with_dark_text_and_darker_links():
    light, _ = build_palettes("#f2b705")
    assert light.accent == "#f2b705" and light.on_accent == INK
    assert light.link != "#f2b705" and light.adjusted is True


def test_tinted_background_carries_the_colour():
    light, dark = build_palettes("#a23b72", tinted=True)
    assert light.bg == mix("#a23b72", WHITE, 0.06) and dark.bg == mix("#a23b72", DARK_BG, 0.08)


def test_dark_mode_lightens_a_dark_colour():
    _, dark = build_palettes("#1f6f5c")
    assert dark.link != "#1f6f5c" and dark.accent == dark.link and dark.adjusted is True
```

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_palette.py -q`; expect an import error (no `theming` package).**

- [ ] **Step 3: Implement `theming/palette.py`, `theming/apps.py` and the settings/pyproject changes.**
Follow the spec's "The palette (exact rules)" literally: light button = A unless neither `WHITE` nor `INK` reaches 4.5:1, then `mix(BLACK, A, 0.02 * k)` for k = 1, 2, … until `WHITE` does (button text `WHITE`); light link = `mix(BLACK, A, 0.02 * k)` for k = 0, 1, … until 4.5:1 against both light bg and card; dark link = `mix(WHITE, A, 0.02 * k)` likewise against dark bg and card; dark button colour = dark link, its text the better of `WHITE`/`INK`. `adjusted` is true when the mode's link or button colour differs from A. Loops stop at k = 50 (pure black/white), which always passes.

- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed (the grid test runs 432 cases quickly).**

- [ ] **Step 5: Commit** (`feat: accessible palette engine for club colours`)

---

### Task 2: Appearance settings, theme and club name

**Files:**
- Create: `theming/models.py`, `theming/migrations/0001_initial.py` (via `makemigrations theming`), `theming/logo.py`, `theming/theme.py`, `theming/context.py`, `theming/views.py`, `theming/urls.py`, `theming/templates/theming/favicon.svg`
- Modify: `config/settings.py` (context processor `"theming.context.theme"` after `"signups.context.club"`), `config/urls.py` (`path("", include("theming.urls"))` before the signups include), `signups/context.py` and `signups/messages.py` (club name from `theming.theme.club_name()`), `signups/templates/signups/base.html` (head only: theme style, theme-color, icon)
- Test: `tests/test_theming.py`

**Interfaces:**
- Consumes: `build_palettes`, `normalize_hex`, `Palette` from Task 1.
- Produces:
  - `theming.models.Appearance` with `accent` (CharField 7, default `"#1f6f5c"`, validator rejecting what `normalize_hex` rejects), `background` (`"plain"`/`"tinted"`, default plain), `font` (`"standard"`/`"rounded"`/`"classic"`, default standard), `corners` (`"square"`/`"soft"`/`"round"`, default soft), `club_name` (CharField 100, blank), `welcome_text` (TextField, blank, max_length 1000), `logo` (BinaryField, null, editable=False), `logo_type` (CharField 20, blank, editable=False), `updated_at` (auto_now). Text choices are nested classes `Appearance.Background`, `.Font`, `.Corners`. `save()` normalises `accent`, forces `pk = 1`, and deletes the cache key. Classmethod `Appearance.load() -> Appearance` returns the cached row (cache key `"theming.appearance"`, 60 s), creating it with defaults when missing.
  - `theming.logo.MAX_LOGO_BYTES = 300 * 1024`; `sniff_image_type(data: bytes) -> str | None` returning `"image/png"`, `"image/jpeg"`, `"image/webp"` from the first bytes, else `None`.
  - `theming.theme.FONT_STACKS: dict[str, str]` — standard `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`; rounded `ui-rounded, "SF Pro Rounded", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`; classic `ui-serif, Georgia, Cambria, "Times New Roman", serif`.
  - `theming.theme.RADII: dict[str, tuple[str, str]]` — `(card radius, button radius)`: square `("4px", "4px")`, soft `("10px", "10px")`, round `("18px", "999px")`.
  - `@dataclass(frozen=True) class Theme` with `club_name: str`, `welcome_text: str`, `light: Palette`, `dark: Palette`, `font_stack: str`, `radius: str`, `button_radius: str`, `logo_url: str | None` (`/brand/logo?v=<updated_at timestamp>` or `None`); properties `icon_url` (logo_url or `/favicon.svg`), `theme_color_light` (= `light.accent`), `theme_color_dark` (= `dark.card`), `css` (SafeString: `:root{…light…}` then `@media (prefers-color-scheme: dark){:root{…dark…}}`), and method `css_for_mode(mode: str) -> SafeString` (`"light"` or `"dark"`, that mode's variables in one `:root{}` with `color-scheme: light|dark`).
  - CSS custom properties written: `--bg --card --text --muted --border --accent --on-accent --link --font --radius --radius-button`.
  - `theme_from(appearance: Appearance) -> Theme`; `current_theme() -> Theme` (from `Appearance.load()`); `club_name() -> str` (Appearance club name stripped, else `settings.CLUB_NAME`).
  - Context processor `theming.context.theme(request)` returns `{"theme": <Theme>, "theme_css": theme.css}`. `signups.context.club` returns `{"club_name": club_name()}`.
  - URLs (names): `favicon_svg` → `/favicon.svg`, `favicon_ico` → `/favicon.ico` (302 to `theme.icon_url`), `brand_logo` → `/brand/logo`.

- [ ] **Step 1: Write the failing tests in `tests/test_theming.py`** (use `pytestmark = pytest.mark.django_db` and an autouse fixture calling `cache.clear()`):
  - `test_load_creates_one_row_with_defaults`: `Appearance.load()` twice → `Appearance.objects.count() == 1`, accent `"#1f6f5c"`.
  - `test_save_normalises_colour_and_clears_cache`: set accent `"#ABC"`, save → `Appearance.load().accent == "#aabbcc"`.
  - `test_invalid_colour_fails_validation`: `Appearance(accent="red").full_clean()` raises `ValidationError` on `accent`.
  - `test_club_name_falls_back_to_setting(settings)`: `settings.CLUB_NAME = "Verein X"` → `club_name() == "Verein X"`; set Appearance club name `"Familienzentrum"` → `"Familienzentrum"` on pages (`"Familienzentrum" in client.get("/").content.decode()`) and in the confirmation email body (`services.request_signup` then `mail.outbox[0].body`).
  - `test_pages_carry_theme_variables(client)`: home page HTML contains `--accent:#1f6f5c`, `prefers-color-scheme: dark`, `name="theme-color"`, and `href="/favicon.svg"`.
  - `test_font_and_corners_reach_css`: Appearance font `"classic"`, corners `"round"` → `current_theme().css` contains `ui-serif` and `--radius-button:999px`.
  - `test_sniff_image_type`: PNG, JPEG, WebP magic bytes recognised; `b"<svg"` and `b"<html"` give `None`.
  - `test_logo_served_with_type_and_nosniff(client)`: store PNG bytes (`b"\x89PNG\r\n\x1a\n" + b"0" * 10`, type `"image/png"`) → `/brand/logo` 200, `Content-Type: image/png`, `X-Content-Type-Options: nosniff`; with no logo → 404.
  - `test_favicon_is_escaped_letter_on_club_colour(client)`: club name `"<b>&Co"` → `/favicon.svg` is `image/svg+xml`, contains `&lt;` and the accent hex, and no raw `<b>`; club name `" élan"` → letter `É`.
  - `test_club_name_html_is_escaped_on_pages(client)`: club name `'<script>x</script>'` → page contains `&lt;script&gt;` and not `<script>x`.
- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_theming.py -q`; expect import failures.**
- [ ] **Step 3: Implement the files listed above.** In `base.html` head add `<style>{{ theme_css }}</style>`, two `<meta name="theme-color">` tags with `media="(prefers-color-scheme: light|dark)"`, and `<link rel="icon" href="{{ theme.icon_url }}">`. Logo view: `Cache-Control: public, max-age=31536000, immutable`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'`. The favicon is a 64×64 rounded square filled with `light.accent` and the club name's first non-space character, upper-cased, in `light.on_accent`.
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed.**
- [ ] **Step 5: Commit** (`feat: appearance settings, theme variables and club name`)

---

### Task 3: Appearance page for organisers, live preview and organiser-area branding

**Files:**
- Create: `theming/admin.py`, `theming/forms.py`, `theming/presets.py`, `theming/templates/admin/theming/appearance/change_form.html`, `theming/templates/admin/base_site.html`, `theming/static/theming/appearance-admin.js`
- Modify: `theming/theme.py` (add `admin_css` property)
- Test: `tests/test_appearance_admin.py`

**Interfaces:**
- Consumes: `Appearance`, `Theme`, `theme_from`, `MAX_LOGO_BYTES`, `sniff_image_type` (Task 2).
- Produces:
  - `theming.presets.PRESETS: list[dict]`, each `{"key", "label" (lazy translated), "accent", "background", "font", "corners"}`, exactly the six from the spec in this order: forest, lake, berry, sunshine, coral, slate.
  - `theming.forms.AppearanceForm(ModelForm)` over `accent, background, font, corners, club_name, welcome_text` plus `logo_upload = FileField(required=False)` and `remove_logo = BooleanField(required=False)`. Errors: over the limit → "The logo can be at most 300 KB."; unknown type → "Please choose a PNG, JPEG or WebP picture."
  - `AppearanceAdmin`: the changelist redirects to the change page of the single row; no add, no delete; after saving, if `light.adjusted` → info message "Your colour was made a little darker for links, so that text stays readable." The accent field's help text says dark mode lightens the colour where needed.
  - Preview URL name `admin:theming_appearance_preview` at `/admin/theming/appearance/preview/`, staff-only via `admin_site.admin_view`, GET params `accent, background, font, corners, mode` (`light`/`dark`); invalid values fall back to the saved appearance's values, then to defaults. It renders `signups/session_detail.html` for an unsaved sample `Session` (title "Spielnachmittag", place "Gemeinschaftsraum", starts in 3 days 14:00–16:00, fee "CHF 5", `public_id = "preview"`), with `state="open"`, a fresh `SignupForm()`, `places_left=7`, and context overrides `theme=<preview Theme>` and `theme_css=theme.css_for_mode(mode)`.
  - `Theme.admin_css` (SafeString), mapping light mode: `--primary, --secondary, --header-bg, --button-bg, --default-button-bg, --link-fg, --link-selected-fg` = `light.link`; `--breadcrumbs-bg, --button-hover-bg, --default-button-hover-bg` = `mix(BLACK, light.link, 0.15)`; `--header-color, --header-branding-color, --header-link-color, --breadcrumbs-fg, --breadcrumbs-link-fg, --button-fg, --primary-fg` = `#ffffff`; `--link-hover-color` = `light.text`. Dark mode (inside `@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){…}}` and again under `html[data-theme="dark"]{…}`): `--link-fg, --link-selected-fg, --header-branding-color` = `dark.link`; `--button-bg, --default-button-bg, --button-hover-bg, --default-button-hover-bg` = `dark.accent`; `--button-fg` = `dark.on_accent`.
  - `admin/base_site.html` override: title and branding use `club_name`, the branding shows the logo (height 32 px, `alt=""`) when set, `extrastyle` adds `<style>{{ theme.admin_css }}</style>`; keep Django's colour-theme toggle include and empty `nav-global` block.
- [ ] **Step 1: Write the failing tests in `tests/test_appearance_admin.py`** (log in with `admin_client`):
  - changelist `/admin/theming/appearance/` redirects to `/admin/theming/appearance/1/change/`; no "add" link permitted (`has_add_permission` false) and delete returns 403.
  - posting the form with accent `"#F2B705"` saves `"#f2b705"` and the response (followed) shows the "made a little darker" message; posting `"#1f6f5c"` shows no such message.
  - uploading PNG bytes stores them with `logo_type == "image/png"`; uploading `b"<svg onload=alert(1)>"` named `logo.png` shows "Please choose a PNG, JPEG or WebP picture." and stores nothing; uploading `MAX_LOGO_BYTES + 1` bytes of PNG shows the size error; `remove_logo` clears `logo` and `logo_type`.
  - change page contains all six preset labels and two iframes whose `src` starts with the preview URL, one with `mode=light`, one with `mode=dark`.
  - preview with `accent=%231d5fa8&mode=dark` (as `admin_client`) is 200, contains `color-scheme: dark` and the dark palette's link colour for `#1d5fa8`, and no `prefers-color-scheme` media query; with `accent=red;}</style><script>` it contains the saved accent and no `<script>` from the parameter; the preview as an anonymous client redirects to the login page.
  - admin index shows the club name and contains `--header-bg:` followed by the light link colour; for every preset, `contrast("#ffffff", light.link) >= 4.5` and `contrast("#ffffff", mix(BLACK, light.link, 0.15)) >= 4.5` and `contrast(dark.on_accent, dark.accent) >= 4.5`.
- [ ] **Step 2: Run them; expect failures.**
- [ ] **Step 3: Implement.** The change form shows the presets as a row of buttons (colour swatch + label, `type="button"`, data attributes carrying the four values) and, beside or below the fields, the two preview iframes (light and dark, labelled). `appearance-admin.js`: clicking a preset fills the four fields; changing any of the four fields reloads both iframes with the values as query parameters, debounced 300 ms; adds an `<input type="color">` next to the hex text field, kept in sync both ways. Without JavaScript the form and the saved-state preview still work.
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed.**
- [ ] **Step 5: Commit** (`feat: appearance page with presets, live preview and organiser branding`)

---

### Task 4: Member page redesign

**Files:**
- Create: `signups/templates/signups/_date_tile.html`, `signups/templates/signups/_capacity.html`, `signups/templates/signups/icons/{check,mail,calendar,clock,pin,users,alert,circle-x}.svg`, `signups/static/signups/steppers.js`
- Modify: `signups/static/signups/site.css` (rewrite), `signups/templates/signups/base.html` (header, footer), `_session_facts.html`, `home.html`, `session_detail.html`, `signup_sent.html`, `confirm_result.html`, `manage.html`, `signups/views.py` (context for capacity and home), `signups/forms.py` (`data-stepper` attribute and labels for the buttons), `config/urls.py` (`path("i18n/", include("django.conf.urls.i18n"))`)
- Test: `tests/test_design.py`

**Interfaces:**
- Consumes: CSS variables and `theme` from Task 2 (`theme.logo_url`, `theme.welcome_text`).
- Produces:
  - `session_detail` context adds `places_taken: int | None` (confirmed adults + children; `None` without a maximum) and `capacity_percent: int | None` (0–100, capped).
  - `home` context: `sessions` becomes a list of `(session, places_left)` pairs (`places_left` is `None` without a maximum).
  - Template `_capacity.html` expects `session`, `places_taken`, `capacity_percent`; prints "%(taken)s of %(max)s places taken" (blocktranslate) and a decorative bar (`aria-hidden="true"`) whose fill is `capacity_percent`%.
  - Template `_date_tile.html` expects `when` (a datetime) and shows weekday (short), day number and month (short) inside `<time datetime="…">`, class `date-tile`.
  - Icons are included as `{% include "signups/icons/<name>.svg" %}`, each `aria-hidden="true" focusable="false"`, `stroke="currentColor"`.
  - Base layout: `<header class="site-header">` (logo when set, `alt=""`, height 40 px, then club name, linking home) and `<footer class="site-footer">` holding the club name and a language form posting to `{% url 'set_language' %}` with `next` = current path and one submit button per language (`name="language"`, values `de` and `en`, labels "Deutsch" and "English", the current one marked `aria-current="true"`).
  - Steppers: number inputs rendered with `data-stepper`, `data-less="…"` and `data-more="…"` (translated button labels "Fewer adults"/"More adults", "Fewer children"/"More children"). `steppers.js` (loaded with `defer`) wraps each such input with a − button before and a + button after (`type="button"`, at least 48 px, honouring `min`/`max`, firing `input` and `change` events).
  - Stylesheet: uses only the theme variables for theme colours, plus fixed status colours defined in `site.css` itself: light `--bad:#a3322b; --bad-bg:#fbeceb; --warn:#6b4e00; --warn-bg:#fdf3d8; --ok:#1e6b3a; --ok-bg:#e6f4ea`, dark `--bad:#f0a39d; --bad-bg:#3a201f; --warn:#f1d38a; --warn-bg:#3a3118; --ok:#8fd6a6; --ok-bg:#173222`. Inputs and outlined buttons use `--border`; focus outline `3px solid var(--link)`; touch targets at least 44 px; body text at least 16 px; transitions only inside `@media (prefers-reduced-motion: no-preference)`; `:root{color-scheme: light dark}`.
- [ ] **Step 1: Write the failing tests in `tests/test_design.py`:**
  - `test_layout_has_header_footer_and_language_switch`: home page contains `class="site-header"`, `class="site-footer"`, the `set_language` URL, buttons with `value="de"` and `value="en"`.
  - `test_language_switch_sets_cookie_and_returns(client)`: POST to `set_language` with `language=en`, `next=/` → redirect to `/`, then home is in English ("Upcoming sessions").
  - `test_session_page_has_date_tile_and_calendar_free_form`: contains `class="date-tile"` and `<time datetime="`.
  - `test_capacity_shows_taken_of_max`: max 20, confirmed signups totalling 13 → "13 of 20 places taken" and `--fill:65%` (or the style the template uses, asserted exactly as implemented).
  - `test_capacity_caps_when_overbooked`: max 20, confirmed 22 (organiser-added) → "22 of 20 places taken" and fill 100%.
  - `test_no_capacity_without_maximum`: no "places taken" text.
  - `test_home_shows_welcome_text_and_places`: Appearance welcome text `"Hallo <Familien>"` → escaped in page; a session with 5 places left shows "5 places left"; a full one shows "Full".
  - `test_manage_page_status_label`: confirmed → element with class `status-confirmed`; deregistered → `status-cancelled`; pending → `status-pending`.
  - `test_number_inputs_are_steppers`: session page contains `data-stepper` twice and `steppers.js` script tag with `defer`.
  - `test_static_budgets`: `site.css` < 20 000 bytes, `steppers.js` < 4 000 bytes.
  - `test_no_external_urls_in_static_or_templates`: no `http://` or `https://` in `signups/static/**`, `theming/static/**`, `signups/templates/signups/**` (except `{{ … }}` expressions).
  - `test_status_colours_meet_contrast`: parse the six light and six dark status variables from `site.css` and assert each text/background pair ≥ 4.5 with `theming.palette.contrast`.
- [ ] **Step 2: Run them; expect failures.**
- [ ] **Step 3: Implement the redesign** as described in the spec's "Member pages" section, keeping every existing test passing. Design brief: calm, warm, family-friendly; one column, max width about 34 rem; cards on `--card` with `--radius`; generous spacing; the date tile in the club colour (`--accent` background, `--on-accent` text); the primary button full-width with `--radius-button`; secondary actions as outlined buttons; the success, mail and status icons at the top of their pages.
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed.**
- [ ] **Step 5: Commit** (`feat: refreshed member pages with date tiles, capacity, steppers and language switch`)

---

### Task 5: Link previews and privacy page

**Files:**
- Create: `signups/templates/signups/privacy.html`
- Modify: `signups/templates/signups/base.html` (`{% block meta %}` with Open Graph tags; privacy link in the footer), `signups/templates/signups/session_detail.html` (override the meta block), `signups/views.py` (`privacy` view), `signups/urls.py` (`privacy/` named `privacy`), `signups/context.py` (add `site_url`), `config/settings.py` (`PRIVACY_CONTACT = os.environ.get("PRIVACY_CONTACT", "") or DEFAULT_FROM_EMAIL`, defined after `DEFAULT_FROM_EMAIL`)
- Test: `tests/test_previews_privacy.py`

**Interfaces:**
- Consumes: `theme.logo_url`, `theme.welcome_text`, `club_name`.
- Produces: context `site_url` (`settings.SITE_URL`); meta tags `og:site_name`, `og:type` (`website`), `og:title`, `og:description`, `og:url` (`site_url` + `request.path`), `og:image` (`site_url` + `theme.logo_url`, only with a logo), and `<meta name="description">` equal to `og:description`.
- [ ] **Step 1: Write the failing tests:**
  - home: `og:title` content is the club name; `og:description` is the welcome text (truncated to 200 characters) or "Upcoming sessions" when empty; `og:url` is `SITE_URL + "/"`; no `og:image` without logo; with a logo `og:image` is absolute and starts with `settings.SITE_URL`.
  - session page: `og:title` is the session title; `og:description` contains the formatted date, the time range and the place; a title with `"` and `<` is escaped inside the attribute.
  - `/privacy/` (200) mentions the retention days from `settings.SIGNUP_RETENTION_DAYS` (set to 90 in the test → "90"), the `PRIVACY_CONTACT` address, and the club name; every page's footer links to it.
- [ ] **Step 2: Run them; expect failures.**
- [ ] **Step 3: Implement.** Privacy text, in plain words: what is stored (name, email, numbers of adults and children, status, times); why (to organise the sessions and count places); who sees it (the club's organisers); when it is deleted (`SIGNUP_RETENTION_DAYS` days after the session ended); cookies (only technical: language choice and form security; no tracking); nothing is loaded from other servers; emails go out through the club's email provider; contact address.
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed.**
- [ ] **Step 5: Commit** (`feat: link previews and privacy page`)

---

### Task 6: Add to calendar

**Files:**
- Create: `signups/calendar.py`
- Modify: `signups/views.py` (`session_calendar` view), `signups/urls.py` (`s/<str:public_id>/calendar.ics` named `session_calendar`), `session_detail.html`, `confirm_result.html`, `manage.html` (an "Add to calendar" link with the calendar icon)
- Test: `tests/test_calendar.py`

**Interfaces:**
- Produces: `session_ics(session: Session, now: datetime | None = None) -> str` returning the whole file with CRLF line ends; view returns it as `text/calendar; charset=utf-8` with `Content-Disposition: attachment; filename="<public_id>.ics"`; unknown id → 404.
- File content: `BEGIN:VCALENDAR`, `VERSION:2.0`, `PRODID:-//reservation//sign-ups//EN`, `METHOD:PUBLISH`, one `VEVENT` with `UID:<public_id>@<host of SITE_URL>`, `DTSTAMP` (now, UTC), `DTSTART`/`DTEND` in UTC (`YYYYMMDDTHHMMSSZ`), `SUMMARY` (title), `LOCATION` (place), `DESCRIPTION` (fee line if any, the description, the session link, separated by `\n`), `URL` (session link), `STATUS:CONFIRMED` or `STATUS:CANCELLED`, `END:VEVENT`, `END:VCALENDAR`. Text values escape `\` `;` `,` and newlines per RFC 5545; lines longer than 75 octets are folded with CRLF + space, never inside a UTF-8 character.
- Links: shown on the session page while it is not cancelled; on the confirmed page when `ok`; on the manage page while the session is not cancelled.
- [ ] **Step 1: Write the failing tests:** required lines present; times in UTC for a Zurich-time session (`14:00` local in December → `T130000Z`); escaping of `Kaffee, Kuchen; Spiele\Basteln` and a two-line description; every physical line ≤ 75 octets and each decodes as UTF-8 on its own for a 120-character title of `ä`; `\r\n` line ends and no bare `\n`; cancelled session → `STATUS:CANCELLED`; view headers and 404; link presence and absence on the three pages as specified.
- [ ] **Step 2: Run them; expect failures.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed.**
- [ ] **Step 5: Commit** (`feat: add-to-calendar file for sessions`)

---

### Task 7: Printable attendance list

**Files:**
- Create: `signups/attendance.py`, `signups/templates/admin/signups/attendance.html`, `signups/templates/admin/signups/session/change_form.html`
- Modify: `signups/admin.py` (`SessionAdmin.get_urls` adds `path("<int:pk>/attendance/", self.admin_site.admin_view(attendance_view), name="signups_session_attendance")`)
- Test: `tests/test_attendance.py`

**Interfaces:**
- Produces: `attendance_view(request, pk: int) -> HttpResponse`; 404 for an unknown session; 403 when the user lacks `signups.view_session`. Context: `session`, `rows` (confirmed sign-ups sorted by name, case-insensitive), `adults`, `children`, `total`, `pending_count`, plus `admin.site.each_context(request)` and `title`.
- Page: session title, date and time, place; headcount; a table with columns Name, Adults, Children, Arrived (an empty box per row) and a totals row; "N sign-ups are still waiting for confirmation." when `pending_count` > 0 (use `blocktranslate count`); a `<button type="button" data-print>Print</button>` wired by a few lines of script in the template's `extrahead` block (no inline `onclick`), and a short hint that the browser's own print works too. `@media print` hides the admin header, breadcrumbs, the button and the hint, and prints black on white.
- Change form override adds an object-tools link "Print attendance list" (only when editing an existing session), keeping the default history link.
- [ ] **Step 1: Write the failing tests:** staff with permission gets 200, sorted names (`"anna"` before `"Bert"`), only confirmed rows, totals correct, pending line shown; a staff user without the permission gets 403; anonymous redirects to login; unknown pk 404; the session change page contains the link; the add page does not.
- [ ] **Step 2: Run them; expect failures.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed.**
- [ ] **Step 5: Commit** (`feat: printable attendance list for organisers`)

---

### Task 8: German translation and documentation

**Files:**
- Modify: `locale/de/LC_MESSAGES/django.po` and `.mo`, `README.md`, `.env.example`
- Test: `tests/test_translations.py`

- [ ] **Step 1: Add tests to `tests/test_translations.py`:**
  - `test_new_pages_are_german`: with `HTTP_ACCEPT_LANGUAGE="de"`, the session page contains "Zum Kalender hinzufügen" and "Datenschutz"; the privacy page contains "Datenschutz"; the home page footer contains "Sprache" or the German label used for the language form; none of "Add to calendar", "places taken", "Privacy" appear.
  - `test_appearance_admin_is_german(admin_client)`: the appearance change page in German contains "Erscheinungsbild".
- [ ] **Step 2: Run them; expect failures.**
- [ ] **Step 3: Run `DEBUG=1 python manage.py makemessages -l de --ignore ".venv/*" --ignore "tests/*" --no-location`, translate every new or changed entry into natural Swiss-standard German ("ss" not "ß", "Sie" for members; "Erscheinungsbild" for Appearance, "Zum Kalender hinzufügen" for Add to calendar, "Datenschutz" for Privacy), remove `#, fuzzy` marks after checking each, delete obsolete `#~` entries, then `DEBUG=1 python manage.py compilemessages -l de --ignore .venv`.**
- [ ] **Step 4: Update docs.** README: a "Your club's look" section under "Your first session" (where Appearance is, presets, colour guarantee, logo limits, welcome text, club name), the privacy page and the attendance list in the organiser description, `PRIVACY_CONTACT` in the settings table. `.env.example`: commented `# PRIVACY_CONTACT=` line.
- [ ] **Step 5: Run `DEBUG=1 pytest -q`; expect all passed. Commit** (`feat: German translation for the new pages; docs`)
