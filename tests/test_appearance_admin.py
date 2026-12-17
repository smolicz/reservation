import re
from html import unescape
from pathlib import Path
from itertools import product
from urllib.parse import parse_qs, urlsplit

import pytest
from django.contrib import admin
from django.contrib.auth.models import Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile

from theming.logo import MAX_LOGO_BYTES
from theming.models import Appearance
from theming.palette import BLACK, WHITE, build_palettes, contrast, mix, normalize_hex
from theming.presets import PRESETS
from theming.theme import (
    ADMIN_DARK_BACKGROUNDS, ADMIN_LIGHT_BACKGROUNDS, admin_links, current_theme,
)

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10
CHANGELIST_URL = "/admin/theming/appearance/"
CHANGE_URL = "/admin/theming/appearance/1/change/"
PREVIEW_URL = "/admin/theming/appearance/preview/"
ADJUSTED = "Your colour was made a little darker for links, so that text stays readable."


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


def form_data(**changes):
    data = {
        "accent": "#1f6f5c", "background": "plain", "font": "standard",
        "corners": "soft", "header": "light", "dark_mode": "auto", "club_name": "", "welcome_text": "",
        "pattern": "none", "layout": "list", "second_colour": "", "heading_font": "same",
        "text_size": "standard", "card_style": "soft", "motion": "none", "edge": "straight",
        "buttons": "filled",  # round 84 (Ruling 3921)
        "heading_style": "standard",  # round 88 (Ruling 4336)
    }
    data.update(changes)
    return data


def upload(content, name="logo.png"):
    return SimpleUploadedFile(name, content, content_type="image/png")


def style_of(response):
    return re.search(r"<style>(.*?)</style>", response.content.decode(), re.S).group(1)


def test_changelist_opens_the_single_row(admin_client):
    response = admin_client.get(CHANGELIST_URL)
    assert response.status_code == 302
    assert response["Location"] == CHANGE_URL
    assert Appearance.objects.count() == 1


def test_appearance_cannot_be_added_or_deleted(admin_client):
    Appearance.load()
    assert admin_client.get(CHANGELIST_URL + "add/").status_code == 403
    response = admin_client.post(CHANGELIST_URL + "1/delete/", {"post": "yes"})
    assert response.status_code == 403
    assert Appearance.objects.count() == 1
    index = admin_client.get("/admin/", **EN).content.decode()
    assert CHANGELIST_URL in index
    assert CHANGELIST_URL + "add/" not in index


def test_bright_colour_is_saved_normalised_and_explained(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(accent="#F2B705"), follow=True, **EN)
    assert response.status_code == 200
    assert Appearance.objects.get().accent == "#f2b705"
    assert ADJUSTED in response.content.decode()


def test_readable_colour_is_saved_without_explanation(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(accent="#1f6f5c"), follow=True, **EN)
    assert response.status_code == 200
    assert "made a little darker" not in response.content.decode()


def test_explanation_only_when_the_look_changes(admin_client):
    set_appearance(accent="#f2b705")
    response = admin_client.post(
        CHANGE_URL, form_data(accent="#f2b705", club_name="Verein"), follow=True, **EN
    )
    assert response.status_code == 200
    assert Appearance.objects.get().club_name == "Verein"
    assert ADJUSTED not in response.content.decode()
    response = admin_client.post(
        CHANGE_URL, form_data(accent="#f2b705", background="tinted"), follow=True, **EN
    )
    assert ADJUSTED in response.content.decode()


def test_save_buttons_also_on_top(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert html.count('name="_save"') == 2


def test_invalid_colour_is_refused(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(accent="red"), **EN)
    assert response.status_code == 200
    assert "Enter a colour as six hex digits" in response.content.decode()
    assert Appearance.objects.get().accent == "#1f6f5c"


def test_png_logo_is_stored(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(logo_upload=upload(PNG)))
    assert response.status_code == 302
    appearance = Appearance.objects.get()
    assert bytes(appearance.logo) == PNG
    assert appearance.logo_type == "image/png"


def test_svg_named_png_is_refused(admin_client):
    Appearance.load()
    response = admin_client.post(
        CHANGE_URL, form_data(logo_upload=upload(b"<svg onload=alert(1)>")), **EN
    )
    assert response.status_code == 200
    assert "Please choose a PNG, JPEG or WebP picture." in response.content.decode()
    appearance = Appearance.objects.get()
    assert appearance.logo is None and appearance.logo_type == ""


def test_too_large_logo_is_refused(admin_client):
    Appearance.load()
    too_big = PNG + b"0" * (MAX_LOGO_BYTES + 1 - len(PNG))
    response = admin_client.post(CHANGE_URL, form_data(logo_upload=upload(too_big)), **EN)
    assert response.status_code == 200
    assert "The logo can be at most 300 KB." in response.content.decode()
    assert Appearance.objects.get().logo is None


def test_logo_at_the_limit_is_accepted(admin_client):
    Appearance.load()
    just_fits = PNG + b"0" * (MAX_LOGO_BYTES - len(PNG))
    response = admin_client.post(CHANGE_URL, form_data(logo_upload=upload(just_fits)))
    assert response.status_code == 302
    assert len(Appearance.objects.get().logo) == MAX_LOGO_BYTES


def test_logo_can_be_removed(admin_client):
    set_appearance(logo=PNG, logo_type="image/png")
    page = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<img src="/brand/logo\?v=\d+" alt="Current logo" height="48">', page)
    assert 'name="remove_logo"' in page
    response = admin_client.post(CHANGE_URL, form_data(remove_logo="on"))
    assert response.status_code == 302
    appearance = Appearance.objects.get()
    assert appearance.logo is None and appearance.logo_type == ""


def test_new_logo_wins_over_remove(admin_client):
    set_appearance(logo=b"\xff\xd8\xff\xe0old", logo_type="image/jpeg")
    admin_client.post(CHANGE_URL, form_data(logo_upload=upload(PNG), remove_logo="on"))
    appearance = Appearance.objects.get()
    assert bytes(appearance.logo) == PNG and appearance.logo_type == "image/png"


def test_change_page_offers_presets_and_three_previews(admin_client):
    set_appearance(accent="#a23b72", font="rounded")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert 'name="remove_logo"' not in html  # nothing to remove yet
    for preset in PRESETS:
        assert str(preset["label"]) in html
    assert 'data-accent="#f2b705"' in html
    assert "Pages in dark mode use a lighter shade of this colour" in html
    assert "theming/appearance-admin.js" in html
    all_sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    assert len(all_sources) == 3
    sources = [src for src in all_sources if src.startswith(PREVIEW_URL + "?")]
    assert len(sources) == 2
    (email_source,) = [src for src in all_sources if src not in sources]
    assert email_source.startswith(PREVIEW_URL + "email/?")
    assert parse_qs(urlsplit(email_source).query)["accent"] == ["#a23b72"]
    queries = [parse_qs(urlsplit(src).query) for src in sources]
    assert sorted(q["mode"][0] for q in queries) == ["dark", "light"]
    assert all(q["accent"] == ["#a23b72"] and q["font"] == ["rounded"] for q in queries)
    assert 'title="Preview, light mode"' in html
    assert 'title="Preview, dark mode"' in html


def test_preview_shows_dark_mode_without_media_query(admin_client):
    response = admin_client.get(PREVIEW_URL, {"accent": "#1d5fa8", "mode": "dark", "page": "session"})
    assert response.status_code == 200
    assert response["X-Frame-Options"] == "SAMEORIGIN"
    css = style_of(response)
    dark = build_palettes("#1d5fa8")[1]
    assert css.startswith(":root{color-scheme:dark;")
    assert f"--link:{dark.link};" in css
    assert "prefers-color-scheme" not in css
    html = response.content.decode()
    assert "Spielnachmittag" in html and "Gemeinschaftsraum" in html and "CHF 5" in html
    assert Appearance.objects.get().accent == "#1f6f5c"  # nothing saved


def test_preview_uses_valid_choices(admin_client):
    response = admin_client.get(
        PREVIEW_URL,
        {"accent": "e4572e", "background": "tinted", "font": "classic", "corners": "round"},
    )
    css = style_of(response)
    light = build_palettes("#e4572e", tinted=True)[0]
    assert css.startswith(":root{color-scheme:light;")
    assert f"--bg:{light.bg};" in css
    assert "ui-serif" in css and "--radius-button:999px" in css


def test_preview_falls_back_to_saved_values(admin_client):
    set_appearance(accent="#3d4a5c", font="classic")
    response = admin_client.get(
        PREVIEW_URL,
        {"accent": "red;}</style><script>", "background": "</style>",
         "font": "x", "corners": "<b>", "mode": "<script>"},
    )
    assert response.status_code == 200
    html = response.content.decode()
    light = build_palettes("#3d4a5c")[0]
    assert f"--accent:{light.accent};" in style_of(response)
    assert "ui-serif" in style_of(response)
    assert "<script>" not in html and "red;}" not in html
    assert Appearance.objects.get().accent == "#3d4a5c"


def test_preview_is_for_organisers_only(client):
    response = client.get(PREVIEW_URL, {"mode": "dark"})
    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


def staff_client(client, *codenames):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="theming", codename__in=codenames)
    )
    client.force_login(user)
    return client


def test_preview_needs_a_staff_account(client):
    user = User.objects.create_user("member", password="unused")
    client.force_login(user)
    response = client.get(PREVIEW_URL)
    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


def test_staff_without_appearance_permission_is_refused(client):
    staff = staff_client(client)
    assert staff.get(PREVIEW_URL).status_code == 403
    assert staff.get(CHANGELIST_URL).status_code == 403
    assert Appearance.objects.count() == 0  # refused before the row is created


def test_view_only_staff_can_look_but_not_save(client):
    Appearance.load()
    staff = staff_client(client, "view_appearance")
    assert staff.get(CHANGELIST_URL)["Location"] == CHANGE_URL
    assert staff.get(CHANGE_URL, **EN).status_code == 200
    assert staff.get(PREVIEW_URL).status_code == 200
    response = staff.post(CHANGE_URL, form_data(accent="#f2b705"))
    assert response.status_code == 403
    assert Appearance.objects.get().accent == "#1f6f5c"


def test_organiser_area_carries_club_name_logo_and_colours(admin_client):
    set_appearance(club_name='<b>&"Verein', logo=PNG, logo_type="image/png")
    html = admin_client.get("/admin/", **EN).content.decode()
    theme = current_theme()
    assert "<title>Site administration | &lt;b&gt;&amp;&quot;Verein</title>" in html
    assert "&lt;b&gt;&amp;&quot;Verein</a>" in html
    assert "<b>&" not in html
    assert f'<img src="{theme.logo_url}" alt="" height="40">' in html
    assert f"--header-bg:{theme.light.link};" in html


def test_admin_css_keeps_the_header_light_in_dark_mode():
    theme = current_theme()
    css = str(theme.admin_css)
    light_block, dark_blocks = css.split("@media", 1)
    assert f"--header-bg:{theme.light.link};" in light_block
    assert "--header-branding-color:#ffffff;" in light_block
    # The toggle sets data-theme on <html>; Django's own light and dark rules
    # use html[data-theme=…], so ours must match it too to win.
    assert light_block.startswith(":root,html[data-theme]{")
    assert dark_blocks.startswith(' (prefers-color-scheme: dark){:root:not([data-theme="light"]){')
    assert 'html[data-theme="dark"]{' in dark_blocks
    assert "--header" not in dark_blocks
    light_link, dark_link = admin_links(theme.light, theme.dark)
    assert f"--link-fg:{light_link};--link-selected-fg:{light_link};" in light_block
    assert f"--link-fg:{dark_link};--link-selected-fg:{dark_link};" in dark_blocks
    assert f"--button-bg:{theme.dark.accent};" in dark_blocks
    assert f"--button-fg:{theme.dark.on_accent};" in dark_blocks


def test_buttons_not_in_club_colour_keep_white_text(admin_client):
    html = admin_client.get("/admin/", **EN).content.decode()
    assert "--button-fg:#ffffff;--object-tools-fg:#ffffff}" in html
    assert "#site-name a:link,#site-name a:visited{color:var(--header-branding-color)}" in html


def test_message_links_and_paginator_hover_stay_readable(admin_client):
    html = admin_client.get("/admin/", **EN).content.decode()
    # Links in messages take the message's own text colour (Django's dark
    # message backgrounds are too dark for the link colour).
    assert "ul.messagelist li a{color:inherit;text-decoration:underline}" in html
    # Django puts white text on --link-hover-color, which is light in dark mode.
    assert ".paginator a:focus,.paginator a:hover{color:var(--body-bg)}" in html


def test_presets_match_the_spec():
    assert [(p["key"], p["accent"], p["background"], p["font"], p["corners"]) for p in PRESETS] == [
        ("forest", "#1f6f5c", "plain", "standard", "soft"),
        ("lake", "#1d5fa8", "plain", "modern", "soft"),
        ("berry", "#a23b72", "tinted", "rounded", "round"),
        ("sunshine", "#f2b705", "tinted", "rounded", "round"),
        ("coral", "#e4572e", "tinted", "rounded", "round"),
        ("slate", "#3d4a5c", "plain", "classic", "square"),
        ("alpine", "#1f4e8c", "plain", "modern", "soft"),
        ("meadow", "#2e7d32", "tinted", "standard", "round"),
        ("harbour", "#0e6f7c", "plain", "classic", "square"),
    ]


@pytest.mark.parametrize("preset", PRESETS, ids=lambda p: p["key"])
def test_organiser_area_colours_are_readable(preset):
    light, dark = build_palettes(preset["accent"], tinted=preset["background"] == "tinted")
    assert contrast("#ffffff", light.link) >= 4.5
    assert contrast("#ffffff", mix(BLACK, light.link, 0.15)) >= 4.5
    assert contrast(dark.on_accent, dark.accent) >= 4.5


GRID = ["#%02x%02x%02x" % c for c in product(range(0, 256, 51), repeat=3)]


@pytest.mark.parametrize("accent", [p["accent"] for p in PRESETS] + GRID)
@pytest.mark.parametrize("tinted", [False, True])
def test_organiser_area_links_are_readable_on_every_admin_background(accent, tinted):
    light, dark = build_palettes(accent, tinted=tinted)
    light_link, dark_link = admin_links(light, dark)
    assert all(contrast(light_link, bg) >= 4.5 for bg in ADMIN_LIGHT_BACKGROUNDS)
    assert all(contrast(dark_link, bg) >= 4.5 for bg in ADMIN_DARK_BACKGROUNDS)


def test_admin_links_change_only_where_needed():
    light, dark = build_palettes("#1f6f5c")
    light_link, dark_link = admin_links(light, dark)
    assert light_link == light.link  # already readable on Django's light backgrounds
    assert contrast(dark.link, "#00363a") < 4.5  # Django's dark --selected-row
    assert dark_link in [mix(WHITE, dark.link, 0.02 * k) for k in range(1, 51)]


def admin_css_values(path):
    """The four link backgrounds from a Django admin stylesheet, per block."""
    css = (Path(admin.__file__).parent / "static/admin/css" / path).read_text(encoding="utf-8")
    names = ("--body-bg", "--darkened-bg", "--selected-bg", "--selected-row")
    blocks = []
    for body in re.findall(r"\{([^{}]*--body-bg:[^{}]*)\}", css):
        found = dict(re.findall(r"(--[a-z-]+):\s*(#[0-9a-fA-F]{3,6})\b", body))
        blocks.append(tuple(normalize_hex(found[name]) for name in names))
    return blocks


def test_admin_backgrounds_match_the_installed_django():
    """Links are checked against these; a Django upgrade that changes them
    must fail here rather than silently weaken the contrast guarantee."""
    assert admin_css_values("base.css") == [ADMIN_LIGHT_BACKGROUNDS]
    assert admin_css_values("dark_mode.css") == [ADMIN_DARK_BACKGROUNDS] * 2


def test_preview_is_a_picture_not_a_page_to_use(admin_client):
    html = admin_client.get(PREVIEW_URL, {"mode": "light"}).content.decode()
    assert 'name="language"' not in html
    # Its parts are marked for pointing at (round 65, Ruling 2129); inert stays last.
    assert re.search(r'<header class="site-header"[^>]* data-pick="header"[^>]* inert>', html)
    assert re.search(r'<main inert>', html)
    assert re.search(r'<footer class="site-footer" style="--col:64rem" inert>', html)  # Ruling 3424
    page = admin_client.get("/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "inert" not in page and 'name="language"' in page


def test_saved_message_and_breadcrumb_name_the_club(admin_client):
    set_appearance(club_name="Familienzentrum")
    response = admin_client.post(
        CHANGE_URL, form_data(club_name="Familienzentrum"), follow=True, HTTP_ACCEPT_LANGUAGE="de"
    )
    html = response.content.decode()
    assert re.search(r"Erscheinungsbild «<a [^>]*>Familienzentrum</a>» wurde", html)  # Ruling 894
    assert "Erscheinungsbild</a>\n&rsaquo; Familienzentrum\n</div>" in html
    assert ">Erscheinungsbild</a>»" not in html


# --- round 23: the header pattern (§8.8) --------------------------------------

PATTERN_HELP = ("A quiet pattern at the end of the header band, in a tone of its own colour. "
                "It fades out towards the club name.")
LEFT_OUT = "With this club colour the pattern would hardly show, so it is left out."


def pattern_help(html):
    """The help under the pattern select."""
    return re.search(r'<div class="help" id="id_pattern_helptext">\s*<div>(.*?)</div>\s*</div>', html, re.S).group(1)


def test_a_pattern_the_club_colour_drops_gets_a_note_under_the_field(admin_client):
    """Ruling 264: on the club-colour band a few saturated colours leave the pattern out
    of the light palette; the page says so under the field."""
    light = build_palettes("#cc00ff", coloured_header=True)[0]
    assert light.pattern == light.header  # left out
    set_appearance(accent="#cc00ff", header="colour", pattern="dots")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    help_text = pattern_help(html)
    assert help_text.startswith(PATTERN_HELP)
    assert f'<p class="appearance-pattern-note">{LEFT_OUT}</p>' in help_text
    assert html.count(LEFT_OUT) == 1
    # The help describes the cards' group (Ruling 4921), as it did the select.
    assert re.search(r'<div class="look-choices" id="id_pattern"[^>]*aria-describedby="id_pattern_helptext"', html)


@pytest.mark.parametrize("look", [
    {"accent": "#cc00ff", "header": "colour", "pattern": "none"},  # no pattern chosen
    {"accent": "#cc00ff", "header": "light", "pattern": "dots"},  # the light band keeps it
    {"accent": "#1f6f5c", "header": "colour", "pattern": "waves"},  # this colour keeps it
], ids=["no pattern", "light band", "other colour"])
def test_no_note_when_the_pattern_shows(admin_client, look):
    light = build_palettes(look["accent"], coloured_header=look["header"] == "colour")[0]
    if look["pattern"] != "none":
        assert light.pattern != light.header
    set_appearance(**look)
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert pattern_help(html) == PATTERN_HELP
    assert LEFT_OUT not in html and "appearance-pattern-note" not in html.split("</style>")[-1]


def test_the_note_follows_the_saved_look_not_a_failed_post(admin_client):
    """Server-side, on load: the note is about the saved look, whatever a refused form held."""
    set_appearance(accent="#cc00ff", header="colour", pattern="dots")
    response = admin_client.post(CHANGE_URL, form_data(accent="#cc00ff", header="colour", pattern="dots",
                                                       font="nonsense"), **EN)
    assert response.status_code == 200
    assert LEFT_OUT in pattern_help(response.content.decode())
    set_appearance(accent="#1f6f5c")
    response = admin_client.post(CHANGE_URL, form_data(accent="#cc00ff", header="colour", pattern="dots",
                                                       font="nonsense"), **EN)
    assert LEFT_OUT not in response.content.decode()


def test_the_pattern_select_follows_the_header_with_its_help(admin_client):
    from tests.test_choice_cards import cards_of, field_names

    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    names = field_names(html)
    start = names.index("header")
    # Round 36: the layout is "Home page" (Ruling 429); round 61's edge closes "Shapes and header"
    # (Ruling 1701).
    assert names[start:start + 4] == ["header", "pattern", "edge", "layout"]
    # Cards since round 94 (Ruling 4932), read as the select's options were.
    assert cards_of(html, "pattern") == ([
        ("none", "No pattern"), ("dots", "Dots"), ("waves", "Waves"), ("confetti", "Confetti"),
    ], "none")
    assert PATTERN_HELP in html


def test_the_form_names_the_pattern_right_after_the_header():
    from theming.forms import AppearanceForm

    fields = AppearanceForm.Meta.fields
    assert fields[fields.index("header") + 1] == "pattern"


def test_the_editor_saves_a_pattern_and_refuses_an_unknown_one(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(pattern="waves")).status_code == 302
    assert Appearance.objects.get().pattern == "waves"
    response = admin_client.post(CHANGE_URL, form_data(pattern="stripes"), **EN)
    assert response.status_code == 200 and "Select a valid choice." in response.content.decode()
    assert Appearance.objects.get().pattern == "waves"


def test_the_preview_follows_an_unsaved_pattern(admin_client):
    html = admin_client.get(PREVIEW_URL, {"pattern": "dots"}).content.decode()
    assert '<header class="site-header site-header-pattern-dots"' in html
    set_appearance(pattern="waves")
    html = admin_client.get(PREVIEW_URL, {"pattern": "</style>"}).content.decode()
    assert "site-header-pattern-waves" in html  # an invalid value keeps the saved one
    html = admin_client.get(PREVIEW_URL, {"pattern": "none"}).content.decode()
    assert "site-header-pattern" not in html
    dark = admin_client.get(PREVIEW_URL, {"pattern": "confetti", "header": "colour", "mode": "dark"})
    assert "site-header-colour site-header-pattern-confetti" in dark.content.decode()
    tone = build_palettes("#1f6f5c", coloured_header=True)[1].pattern
    assert f"--pattern:{tone};" in style_of(dark)
    assert Appearance.objects.get().pattern == "waves"  # nothing saved


def test_the_previews_open_with_the_saved_pattern(admin_client):
    set_appearance(pattern="confetti")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [src for src in sources if src.startswith(PREVIEW_URL + "?")]
    assert len(pages) == 2
    assert all(parse_qs(urlsplit(src).query)["pattern"] == ["confetti"] for src in pages)


def test_the_script_sends_the_pattern_and_presets_leave_it(admin_client):
    script = (Path(__file__).resolve().parent.parent
              / "theming/static/theming/appearance-admin.js").read_text()
    assert 'const names = ["accent", "background", "font", "corners", "header"];' in script
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in script
    # Ready-made styles carry no pattern, so a click keeps the chosen one (as with dark mode).
    assert all("pattern" not in preset for preset in PRESETS)
    set_appearance(pattern="dots")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    assert ready_made.count("data-header=") == len(PRESETS) and "data-pattern" not in ready_made
