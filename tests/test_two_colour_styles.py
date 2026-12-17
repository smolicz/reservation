"""Round 29: ready-made styles with two colours and two fonts (Rulings 329-336, 350, §7)."""
import re
from datetime import timedelta
from itertools import product
from pathlib import Path

import pytest
from django.utils import timezone, translation
from django.utils.functional import Promise

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN, labels, row_buttons
from tests.test_earlier_looks import page as editor_page
from tests.test_look_thumb import picture
from tests.test_second_colour import apart, oklch
from theming.models import Appearance, EarlierLook
from theming.palette import TEXT_MIN, UI_MIN, build_palettes, contrast
from theming.presets import PRESETS
from theming.thumbs import look_thumb

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
# The six styles as they were before this round, every old key (Ruling 330).
OLD = [
    {"key": "forest", "label": "Forest", "accent": "#1f6f5c",
     "background": "plain", "font": "standard", "corners": "soft", "header": "light"},
    {"key": "lake", "label": "Lake", "accent": "#1d5fa8",
     "background": "plain", "font": "modern", "corners": "soft", "header": "colour"},
    {"key": "berry", "label": "Berry", "accent": "#a23b72",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "colour"},
    {"key": "sunshine", "label": "Sunshine", "accent": "#f2b705",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "light"},
    {"key": "coral", "label": "Coral", "accent": "#e4572e",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "light"},
    {"key": "slate", "label": "Slate", "accent": "#3d4a5c",
     "background": "plain", "font": "classic", "corners": "square", "header": "colour"},
]
# The three new styles, as in §2 (header keys as in §7.1).
NEW = [
    {"key": "alpine", "label": "Alpine", "accent": "#1f4e8c", "second_colour": "#d52b1e",
     "background": "plain", "font": "modern", "heading_font": "classic", "corners": "soft",
     "header": "colour"},
    {"key": "meadow", "label": "Meadow", "accent": "#2e7d32", "second_colour": "#f4a300",
     "background": "tinted", "font": "standard", "heading_font": "rounded", "corners": "round",
     "header": "light"},
    {"key": "harbour", "label": "Harbour", "accent": "#0e6f7c", "second_colour": "#e4572e",
     "background": "plain", "font": "classic", "heading_font": "modern", "corners": "square",
     "header": "colour"},
]
NEW_KEYS = ["alpine", "meadow", "harbour"]


def style(key):
    return next(preset for preset in PRESETS if preset["key"] == key)


@pytest.fixture(autouse=True)
def appearance():
    return Appearance.load()


def english(preset):
    with translation.override("en"):
        return {**preset, "label": str(preset["label"])}


# --- the data (Rulings 329, 330) ------------------------------------------------------

def test_nine_styles_the_old_six_first():
    assert [p["key"] for p in PRESETS] == [
        "forest", "lake", "berry", "sunshine", "coral", "slate", "alpine", "meadow", "harbour"]


def test_every_style_sets_the_second_colour_and_the_heading_font():
    keys = {"key", "label", "accent", "second_colour", "background", "font", "heading_font",
            "corners", "header"}
    assert all(set(preset) == keys for preset in PRESETS)  # still no pattern, layout or dark mode


def test_the_old_six_keep_every_old_value_and_set_none_and_same():
    for preset, old in zip(PRESETS[:6], OLD, strict=True):
        assert english(preset) == {**old, "second_colour": "", "heading_font": "same"}


def test_the_new_three_are_as_in_the_spec():
    assert [english(preset) for preset in PRESETS[6:]] == NEW


def test_the_labels_are_translatable():
    assert all(isinstance(preset["label"], Promise) for preset in PRESETS)


# --- the colours are checked (Ruling 331, §7) -----------------------------------------

@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("key", NEW_KEYS)
def test_the_second_colour_keeps_round_27s_guarantees(key, tinted, coloured_header):
    preset = style(key)
    for palette in build_palettes(preset["accent"], tinted, coloured_header,
                                  second=preset["second_colour"]):
        assert palette.second == preset["second_colour"]  # shown as chosen, never nudged
        assert contrast(palette.on_second, palette.second) >= TEXT_MIN
        # The edge (the colour itself where it is strong enough) on the page and the card.
        assert contrast(palette.second_edge, palette.bg) >= UI_MIN
        assert contrast(palette.second_edge, palette.card) >= UI_MIN


@pytest.mark.parametrize("key", NEW_KEYS)
def test_the_second_colour_is_a_second_hue_not_a_shade(key):
    preset = style(key)
    assert apart(oklch(preset["accent"])[2], oklch(preset["second_colour"])[2]) >= 60


# --- the buttons and their pictures (Rulings 329, 333, 334, §7.2, §7.4; round 69's 2524) ---

def style_buttons(client):
    """The ready-made styles' buttons, whole, in the page's order (no earlier looks here)."""
    html = client.get(CHANGE_URL, **EN).content.decode()
    section = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    assert "Recently used" not in section
    return re.findall(r'<button type="button" class="appearance-preset".*?</button>', section, re.S)


def test_nine_buttons_the_new_three_last(admin_client):
    buttons = style_buttons(admin_client)
    assert len(buttons) == 9
    assert [re.search(r"</span>(\w+)\s*</button>", button).group(1) for button in buttons] == [
        "Forest", "Lake", "Berry", "Sunshine", "Coral", "Slate", "Alpine", "Meadow", "Harbour"]


def test_each_button_carries_its_style_in_the_forms_order(admin_client):
    for button, preset in zip(style_buttons(admin_client), PRESETS, strict=True):
        assert button.startswith(
            '<button type="button" class="appearance-preset"'
            f' data-accent="{preset["accent"]}" data-second_colour="{preset["second_colour"]}"'
            f' data-background="{preset["background"]}" data-font="{preset["font"]}"'
            f' data-heading_font="{preset["heading_font"]}" data-corners="{preset["corners"]}"'
            f' data-header="{preset["header"]}">'), preset["key"]


def test_the_old_six_buttons_are_unchanged(admin_client):
    # Byte for byte as before this round; since round 69 the look's picture in place of the
    # round dot (Ruling 2524), drawn from the old keys alone.
    for button, old in zip(style_buttons(admin_client), OLD):
        thumb = look_thumb({**old, "second_colour": "", "heading_font": "same"})
        assert button == (
            f'<button type="button" class="appearance-preset" data-accent="{old["accent"]}"'
            f' data-second_colour="" data-background="{old["background"]}" data-font="{old["font"]}"'
            f' data-heading_font="same" data-corners="{old["corners"]}" data-header="{old["header"]}">\n'
            f'      {picture(thumb)}{old["label"]}\n'
            "    </button>")


def test_a_two_colour_style_shows_both_colours(admin_client):
    # Round 69: the club colour's bar and the second colour's dot beside it (Ruling 2502), the
    # colour as chosen, never nudged.
    buttons = style_buttons(admin_client)
    for button, new in zip(buttons[6:], NEW, strict=True):
        assert picture(look_thumb(new)) + new["label"] in button
        assert f'--thumb-second:{new["second_colour"]};' in button
        assert '<span class="thumb-bar"></span><span class="thumb-dot"></span>' in button
    assert all("thumb-dot" not in button and "--thumb-second" not in button for button in buttons[:6])


def test_one_picture_rule_for_one_and_two_colours():
    # Since round 69 the look's picture in place of the round dot (Ruling 2524): one rule for
    # every style, its border kept for forced colours; the second colour only adds its dot.
    from tests.test_look_thumb import rule

    template = (ROOT / "theming/templates/admin/theming/appearance/change_form.html").read_text()
    assert "appearance-swatch" not in template
    assert "border:1px solid var(--body-quiet-color)" in rule(".look-thumb").split(";")
    assert "background:var(--thumb-second)" in rule(".thumb-dot").split(";")
    assert ".appearance-preset-row{display:flex;flex-wrap:wrap;gap:.5rem}" in template


# --- names in the earlier looks (Rulings 332, 350, §7.5) -------------------------------

ALPINE = {"accent": "#1f4e8c", "second_colour": "#d52b1e", "background": "plain", "font": "modern",
          "heading_font": "classic", "corners": "soft", "header": "colour", "pattern": "none",
          "layout": "list", "dark_mode": "auto"}


def test_a_look_equal_to_a_new_style_is_named_after_it(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**ALPINE, used_until=now)
    EarlierLook.objects.create(**{**ALPINE, "second_colour": ""}, used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**ALPINE, "heading_font": "modern"}, used_until=now - timedelta(hours=2))
    # Written outside save() in capitals: still Alpine, the colour is compared normalised.
    EarlierLook.objects.filter(used_until=now).update(second_colour="#D52B1E")
    assert labels(admin_client) == [
        "Alpine",
        "Modern · Headings: Classic · Club-colour header · No second colour",  # the red removed
        "Modern · Same font for headings · Club-colour header · Second colour #D52B1E",
    ]


def test_the_other_new_styles_are_named_too(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    for hours, preset in enumerate(PRESETS[6:]):
        look = {name: preset[name] for name in ALPINE if name in preset}
        EarlierLook.objects.create(**look, used_until=now - timedelta(hours=hours))
    assert labels(admin_client) == ["Alpine", "Meadow", "Harbour"]


def test_after_a_styles_name_only_what_styles_do_not_set(admin_client):
    # Ruling 350: the colours, fonts, background and corners are in the name; the pattern,
    # the layout and dark mode follow where the row differs in them.
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**ALPINE, used_until=now)
    EarlierLook.objects.create(**{**ALPINE, "pattern": "dots", "layout": "cards", "dark_mode": "off"},
                               used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**MODERN, "corners": "round", "background": "tinted"},
                               used_until=now - timedelta(hours=2))
    assert labels(admin_client) == [
        "Alpine · No pattern · List · Dark mode follows the device",
        "Alpine · Dots · Picture cards · Always light",
        "Modern · Same font for headings · Club-colour header · No second colour"
        " · Tinted background · Round corners · No pattern · List · Dark mode follows the device",
    ]


def test_a_button_named_after_a_style_restores_all_of_it(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**ALPINE, used_until=timezone.now())
    (button,) = row_buttons(editor_page(admin_client))
    for name, value in ALPINE.items():
        assert f'data-{name}="{value}"' in button


# --- the script (§7.3) -------------------------------------------------------------------

def test_the_script_takes_both_fields_from_any_button_and_says_so():
    script = (ROOT / "theming/static/theming/appearance-admin.js").read_text(encoding="utf-8")
    # No code change: the loop sets the heading font from data-heading_font, and the second
    # colour is set when the button carries none ("") or six digits.
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in script
    assert 'if (own === "" || sixDigits.test(own)) {\n          second.value = own;' in script
    # The comments no longer say that styles clear them.
    assert "styles clear it" not in script
    assert 'heading font to "same"' not in script
    assert "A ready-made style carries an empty second colour" not in script
    assert len(script.encode()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 915, 1425 and 1347 before)
