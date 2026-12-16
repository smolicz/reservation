"""Fonts that look the same on every device: five choices, self-hosted faces."""
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.core.cache import cache
from django.templatetags.static import static
from django.urls import reverse
from django.utils import translation

from signups import messages
from signups.messages import EMAIL_FONTS
from tests.factories import make_session
from tests.test_appearance_admin import CHANGE_URL, EN, form_data
from theming.forms import AppearanceForm
from theming.models import Appearance
from theming.presets import PRESETS
from theming.theme import FONT_FACES, FONT_STACKS, current_theme, theme_from

pytestmark = pytest.mark.django_db
FONT_DIR = Path(__file__).resolve().parent.parent / "theming/static/theming/fonts"
FACES = ["rounded", "classic", "modern", "legible"]
WEIGHTS = {"rounded": "200 1000", "classic": "200 900", "modern": "300 900", "legible": "200 800"}
NAMES = {"rounded": "Nunito", "classic": "Literata", "modern": "Figtree",
         "legible": "Atkinson Hyperlegible Next"}
LATIN = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,"
         "U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
LATIN_EXT = ("U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,"
             "U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,"
             "U+2113,U+2C60-2C7F,U+A720-A7FF")


def set_font(value):
    appearance = Appearance.load()
    appearance.font = value
    appearance.save()
    cache.clear()
    return current_theme()


def inline_css(html):
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1)


def rules(css):
    return re.findall(r"@font-face\{[^}]*\}", css)


# 1. files and licences

@pytest.mark.parametrize("font", FACES)
def test_every_file_exists_is_a_small_woff2_and_has_a_licence(font):
    theme = set_font(font)
    urls = re.findall(r"url\(([^)]+)\)", theme.font_faces)
    assert len(urls) == 2
    for url in urls:
        path = FONT_DIR / url.rsplit("/", 1)[1]
        assert path.parent == FONT_DIR and path.is_file()
        data = path.read_bytes()
        assert data[:4] == b"wOF2" and len(data) < 60_000
    stem = FONT_FACES[font][1]
    assert (FONT_DIR / f"{stem}-OFL.txt").is_file()
    assert "SIL OPEN FONT LICENSE" in (FONT_DIR / f"{stem}-OFL.txt").read_text().upper()


def test_no_italic_or_optical_size_files():
    names = sorted(p.name for p in FONT_DIR.glob("*.woff2"))
    assert len(names) == 8 and not [n for n in names if "italic" in n or "opsz" in n]


# 2. model, form

def test_the_form_offers_five_choices_with_help():
    assert [v for v, _label in Appearance.Font.choices] == [
        "standard", "rounded", "classic", "modern", "legible"]
    labels = dict(Appearance.Font.choices)
    help_text = AppearanceForm.Meta.help_texts["font"]
    with translation.override("en"):  # German is the default language
        assert str(labels["modern"]) == "Modern" and str(labels["legible"]) == "Easy to read"
        assert str(help_text) == (
            "Standard uses each device's own letters. The others come with the site, "
            "so every family sees the same letters.")
    assert not Appearance._meta.get_field("font").help_text


@pytest.mark.parametrize("font", ["modern", "legible"])
def test_the_admin_saves_the_new_choices(admin_client, font):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(font=font), **EN)
    assert response.status_code == 302
    assert Appearance.load().font == font


# 3. theme

@pytest.mark.parametrize("font", FACES)
def test_each_choice_puts_its_family_first_and_declares_two_faces(font):
    theme = set_font(font)
    name = NAMES[font]
    assert theme.font_stack.startswith(f'"{name}", ')
    assert f"--font:{theme.font_stack};" in theme.css
    for css in (theme.css, theme.css_for_mode("dark"), theme.css_for_mode("light", only=True)):
        found = rules(css)
        assert len(found) == 2
        stem = FONT_FACES[font][1]
        latin = static(f"theming/fonts/{stem}-latin-wght-normal.woff2")
        ext = static(f"theming/fonts/{stem}-latin-ext-wght-normal.woff2")
        by_url = {u: r for r in found for u in (latin, ext) if f"url({u})" in r}
        assert set(by_url) == {latin, ext}
        for url, ranges in ((latin, LATIN), (ext, LATIN_EXT)):
            assert by_url[url] == (
                f'@font-face{{font-family:"{name}";font-style:normal;font-display:swap;'
                f'font-weight:{WEIGHTS[font]};src:url({url}) format("woff2");'
                f'unicode-range:{ranges}}}')
    assert theme.font_preload == latin
    assert theme.css.endswith("}") and theme.css.index("@font-face") > theme.css.index("@media")


@pytest.mark.parametrize("value", ["standard", "comic-sans"])
def test_standard_and_unknown_values_have_no_faces(value):
    appearance = Appearance.load()
    appearance.font = value
    theme = theme_from(appearance)
    assert theme.font_faces == "" and theme.font_preload is None
    assert "@font-face" not in theme.css and "@font-face" not in theme.css_for_mode("dark")
    assert theme.font_stack == FONT_STACKS["standard"]


@pytest.mark.parametrize("font", list(FONT_STACKS))
def test_css_still_starts_with_the_colour_scheme(font):
    theme = set_font(font)
    assert theme.css.startswith(":root{color-scheme")
    assert theme.css_for_mode("light").startswith(":root{color-scheme:light;")
    assert theme.css_for_mode("light", only=True).startswith(":root{color-scheme:only light;")


# 4. preload

PRELOAD = '<link rel="preload" href="{}" as="font" type="font/woff2" crossorigin>'


@pytest.mark.parametrize("font", FACES)
def test_the_page_preloads_the_latin_file_before_the_style(client, font):
    theme = set_font(font)
    html = client.get("/").content.decode()
    link = PRELOAD.format(theme.font_preload)
    assert html.count(link) == 1
    assert html.index(link) < html.index("<style>")
    assert theme.font_preload in inline_css(html)  # the same URL byte for byte


def test_standard_pages_have_no_preload(client):
    set_font("standard")
    assert 'rel="preload"' not in client.get("/").content.decode()


@pytest.mark.parametrize("font", ["standard", "legible"])
def test_the_poster_carries_the_faces_and_preload(admin_client, font):
    theme = set_font(font)
    html = admin_client.get(reverse("admin:signups_session_poster", args=[make_session().pk])).content.decode()
    if font == "standard":
        assert "@font-face" not in html and 'rel="preload"' not in html
        return
    link = PRELOAD.format(theme.font_preload)
    assert html.count(link) == 1 and html.index(link) < html.index("<style>")
    assert len(rules(inline_css(html))) == 2


# 5. presets

def test_lake_is_modern_and_the_others_keep_their_fonts():
    assert {p["key"]: p["font"] for p in PRESETS} == {
        "forest": "standard", "lake": "modern", "berry": "rounded",
        "sunshine": "rounded", "coral": "rounded", "slate": "classic"}


# 6. emails and consistency

def test_the_tables_agree():
    assert Appearance.Font.values == list(FONT_STACKS)
    assert set(FONT_FACES) | {"standard"} == set(FONT_STACKS)
    assert set(EMAIL_FONTS) == set(FONT_STACKS.values())


def test_the_email_lookup_is_strict():
    assert EMAIL_FONTS[FONT_STACKS["modern"]].startswith('"Segoe UI"')
    assert EMAIL_FONTS[FONT_STACKS["legible"]].startswith("Verdana,")


@pytest.mark.parametrize("font", list(FONT_STACKS))
def test_emails_name_no_self_hosted_face(font):
    from tests.test_email_html import fixed_signup
    set_font(font)
    message = messages.build_message(messages.CONFIRM, fixed_signup())
    for part in (message.html, message.body, message.subject):
        for name in ("Nunito", "Literata", "Figtree", "Atkinson"):
            assert name not in part
    assert "@font-face" not in message.html and "/static/" not in message.html


# 7. whitenoise

def test_font_files_are_immutable_and_site_css_is_not():
    test = settings.WHITENOISE_IMMUTABLE_FILE_TEST
    root = settings.STATIC_ROOT
    font_url = static("theming/fonts/nunito-latin-wght-normal.woff2")
    assert test(f"{root}/theming/fonts/nunito-latin-wght-normal.woff2", font_url)
    assert not test(f"{root}/signups/site.css", static("signups/site.css"))
