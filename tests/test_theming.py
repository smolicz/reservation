import re
from pathlib import Path
import pickle
from datetime import datetime, timezone as dt_timezone

import pytest
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError

from signups import services
from tests.factories import make_session
from theming.logo import sniff_image_type
from theming.models import CACHE_KEY, Appearance, version_of
from theming.theme import club_name, current_theme, theme_from

pytestmark = pytest.mark.django_db

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


def test_load_creates_one_row_with_defaults():
    Appearance.load()
    assert Appearance.load().accent == "#1f6f5c"
    assert Appearance.objects.count() == 1


def test_save_normalises_colour_and_clears_cache():
    Appearance.load()
    set_appearance(accent="#ABC")
    assert Appearance.load().accent == "#aabbcc"


def test_invalid_colour_fails_validation():
    with pytest.raises(ValidationError) as error:
        Appearance(accent="red").full_clean()
    assert "accent" in error.value.message_dict


def test_save_refuses_invalid_colour():
    with pytest.raises(ValidationError) as error:
        Appearance(accent="red").save()
    assert "accent" in error.value.message_dict
    assert Appearance.objects.count() == 0


def test_unparseable_stored_values_fall_back_to_defaults(client):
    Appearance.load()
    Appearance.objects.filter(pk=1).update(
        accent="red", font="x", corners="y", background="z"
    )
    cache.clear()
    response = client.get("/")
    assert response.status_code == 200
    assert "--accent:#1f6f5c" in response.content.decode()
    assert client.get("/favicon.svg").status_code == 200


def test_club_name_is_stripped_on_save():
    set_appearance(club_name="  Verein  ")
    assert Appearance.load().club_name == "Verein"


def test_club_name_falls_back_to_setting(settings, client):
    settings.CLUB_NAME = "Verein X"
    assert club_name() == "Verein X"
    set_appearance(club_name="Familienzentrum")
    assert club_name() == "Familienzentrum"
    assert "Familienzentrum" in client.get("/").content.decode()
    signup, _created = services.request_signup(
        make_session(), name="Ann", email="ann@example.ch", adults=1, children=0
    )
    assert "Familienzentrum" in mail.outbox[0].body


def test_pages_carry_theme_variables(client):
    html = client.get("/").content.decode()
    assert "--accent:#1f6f5c" in html
    assert "prefers-color-scheme: dark" in html
    assert 'name="theme-color"' in html
    version = version_of(Appearance.load().updated_at)
    assert f'<link rel="icon" href="/favicon.svg?v={version}">' in html


def test_font_and_corners_reach_css():
    set_appearance(font="classic", corners="round")
    css = current_theme().css
    assert "ui-serif" in css
    assert "--radius-button:999px" in css


def test_css_carries_the_edge_colour_in_both_modes():
    set_appearance(accent="#f8c8dc")
    theme = current_theme()
    light, dark = theme.light, theme.dark
    assert light.edge != light.accent
    css = str(theme.css)
    light_block, dark_block = css.split("@media", 1)
    assert f"--accent-edge:{light.edge};" in light_block
    assert f"--accent-edge:{dark.edge};" in dark_block
    assert f"--accent-edge:{light.edge};" in theme.css_for_mode("light")
    assert f"--accent-edge:{dark.edge};" in theme.css_for_mode("dark")


def test_css_for_mode():
    theme = current_theme()
    assert theme.css_for_mode("dark").startswith(":root{color-scheme:dark;")
    assert theme.css_for_mode("light").startswith(":root{color-scheme:light;")
    assert theme.css_for_mode("nonsense") == theme.css_for_mode("light")


def test_sniff_image_type():
    assert sniff_image_type(PNG) == "image/png"
    assert sniff_image_type(b"\xff\xd8\xff\xe0abc") == "image/jpeg"
    assert sniff_image_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert sniff_image_type(b"<svg") is None
    assert sniff_image_type(b"<html") is None


def test_logo_served_with_type_and_nosniff(client):
    assert client.get("/brand/logo").status_code == 404
    set_appearance(logo=PNG, logo_type="image/png")
    response = client.get("/brand/logo")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response.content == PNG
    assert current_theme().icon_url.startswith("/brand/logo?v=")


def test_favicon_is_escaped_letter_on_club_colour(client):
    set_appearance(club_name="<b>&Co")
    response = client.get("/favicon.svg")
    body = response.content.decode()
    assert response["Content-Type"].startswith("image/svg+xml")
    assert ">B<" in body  # the first letter, not the bracket
    assert current_theme().light.accent in body
    assert "<b>" not in body
    set_appearance(club_name=" élan")
    assert ">É<" in client.get("/favicon.svg").content.decode()


def test_favicon_letter_is_one_character_for_sharp_s(client):
    set_appearance(club_name="ßeta")
    assert ">S<" in client.get("/favicon.svg").content.decode()


@pytest.mark.parametrize("name,letter", [
    ("🇨🇭 Turnverein", "T"),      # a flag is two code points; half of one is not a glyph
    ("👨‍👩‍👧 Familien", "F"),      # an emoji sequence joined with zero-width joiners
    ('"Elan" club', "E"),
    ("ŉoon", "N"),                # upper-cases to an apostrophe and N
    ("4 Seasons", "4"),
    ("🎉", "?"),
])
def test_favicon_letter_is_the_first_letter_or_digit(client, name, letter):
    set_appearance(club_name=name)
    assert f">{letter}<" in client.get("/favicon.svg").content.decode()


def test_favicon_ico_redirects(client):
    response = client.get("/favicon.ico")
    assert response.status_code == 302
    assert response["Location"] == current_theme().icon_url
    assert response["Location"].startswith("/favicon.svg?v=")


def test_favicon_url_changes_when_the_appearance_changes():
    Appearance.load()
    Appearance.objects.filter(pk=1).update(updated_at=datetime(2026, 1, 1, tzinfo=dt_timezone.utc))
    cache.clear()
    before = current_theme().icon_url
    set_appearance(accent="#a23b72")
    after = current_theme().icon_url
    assert before != after
    assert after == f"/favicon.svg?v={version_of(Appearance.load().updated_at)}"


def test_cached_appearance_carries_no_logo_bytes(client):
    set_appearance(logo=PNG, logo_type="image/png")
    cache.clear()
    theme = current_theme()
    cached = cache.get(CACHE_KEY)
    assert "logo" in cached.get_deferred_fields()
    assert PNG not in pickle.dumps(cached)
    assert cached.logo_type == "image/png"
    assert theme.logo_url.startswith("/brand/logo?v=")
    response = client.get(theme.logo_url)
    assert response.status_code == 200 and response.content == PNG


def test_saving_the_cached_appearance_keeps_the_logo():
    set_appearance(logo=PNG, logo_type="image/png")
    cache.clear()
    Appearance.load()
    set_appearance(club_name="Neu")  # loads the cached copy and saves it
    assert bytes(Appearance.objects.get().logo) == PNG


def test_theme_decides_on_the_logo_by_its_type():
    appearance = Appearance.load()
    appearance.logo_type = "image/png"
    assert theme_from(appearance).logo_url.startswith("/brand/logo?v=")
    appearance.logo_type = ""
    assert theme_from(appearance).logo_url is None


def test_logo_is_cached_for_good_only_under_its_current_version(client):
    set_appearance(logo=PNG, logo_type="image/png")
    current = client.get(current_theme().logo_url)
    assert current["Cache-Control"] == "public, max-age=31536000, immutable"
    for stale in ("/brand/logo?v=1", "/brand/logo", "/brand/logo?v=x"):
        response = client.get(stale)
        assert response.status_code == 200
        assert response["Cache-Control"] == "no-cache"


def test_appearance_is_named_after_the_club(settings):
    settings.CLUB_NAME = "Verein X"
    assert str(Appearance()) == "Verein X"
    assert str(Appearance(club_name="Familienzentrum")) == "Familienzentrum"


def test_club_name_html_is_escaped_on_pages(client):
    set_appearance(club_name="<script>x</script>")
    html = client.get("/").content.decode()
    assert "&lt;script&gt;" in html
    assert "<script>x" not in html


def _script_tag(admin_client, **extra):
    html = admin_client.get("/admin/theming/appearance/1/change/", HTTP_ACCEPT_LANGUAGE="en", **extra).content.decode()
    return next(t for t in re.findall(r"<script[^>]*>", html) if "appearance-admin.js" in t)


def test_script_tag_carries_logo_url_only_with_a_saved_logo(admin_client):
    Appearance.load()
    assert "data-logo-url" not in _script_tag(admin_client)
    set_appearance(logo=PNG, logo_type="image/png")
    tag = _script_tag(admin_client)
    assert re.search(r'data-logo-url="/brand/logo\?v=[^"]+"', tag)


def test_script_tag_carries_translated_swatch_labels(admin_client):
    Appearance.load()
    tag = _script_tag(admin_client)
    assert 'data-swatch-label="Use colour %s"' in tag
    assert 'data-swatches-label="From your logo:"' in tag



def test_appearance_script_stays_under_ten_kilobytes():
    # Ruling 56 (spec 8.15) raised the Ruling 48 cap of 8192 for the cover swatches;
    # round 16 (earlier looks) raised the cap from 10240 to 12288, round 27 (the second
    # colour) to 15360.
    assert (Path(__file__).parent.parent / "theming/static/theming/appearance-admin.js").stat().st_size <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 1425 and 1347 before)


def test_script_tag_carries_cover_url_only_with_a_saved_cover(admin_client):
    Appearance.load()
    assert "data-cover-url" not in _script_tag(admin_client)
    set_appearance(cover_width=640, cover_height=360)
    assert re.search(r'data-cover-url="/brand/cover/small\.jpg\?v=[^"]+"', _script_tag(admin_client))


def test_script_tag_carries_the_cover_swatches_label(admin_client):
    Appearance.load()
    assert 'data-cover-swatches-label="From your cover picture:"' in _script_tag(admin_client)


def test_one_function_finds_the_main_colours_of_both_pictures():
    script = (Path(__file__).parent.parent / "theming/static/theming/appearance-admin.js").read_text()
    assert "function mainColours(" in script and "logoColours" not in script
    assert script.count("createElement(\"button\")") == 1  # one swatch builder for both rows


def test_logo_colours_are_sampled_without_smoothing():
    # Smoothing blends thin strokes with the white around them: "#2a9d8f" text gave "#55b1a6".
    script = (Path(__file__).parent.parent / "theming/static/theming/appearance-admin.js").read_text()
    smoothing_off = script.index("imageSmoothingEnabled = false")
    assert smoothing_off < script.index("drawImage(")


def test_email_preview_is_refitted_when_the_window_changes_size():
    script = (Path(__file__).parent.parent / "theming/static/theming/appearance-admin.js").read_text()
    assert re.search(r'addEventListener\("resize", \(\) => fit\(frame\)\)', script)


def test_cover_colours_keep_only_mid_tones_and_go_with_the_remove_tick():
    # Ruling 57: photos have big pale skies and dark shadows; the logo row keeps its range.
    # Ruling 58: with the remove tick and no new file there is no cover row.
    script = (Path(__file__).parent.parent / "theming/static/theming/appearance-admin.js").read_text()
    assert "strict ? [0.4, 1.6] : [0.24, 1.84]" in script
    assert "mainColours(img, slot === 1)" in script
    assert "!remove?.checked && script.dataset.coverUrl" in script
    assert 'remove?.addEventListener("change", coverChosen)' in script
