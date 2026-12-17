"""Round 41: a style for the cards (Rulings 552-576; §6 binds)."""
import importlib
import re
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook, SavedStyle

pytestmark = pytest.mark.django_db
HELP = "How the boxes on the families' pages stand out from the page."
# The look as test_earlier_looks keeps it, with this round's field.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


# --- the field (Rulings 552, 566) --------------------------------------------------------------

def test_the_field_offers_three_styles_soft_first():
    field = Appearance._meta.get_field("card_style")
    assert (field.max_length, field.default) == (10, "soft")
    assert Appearance.CardStyle.values == ["soft", "outline", "bold"]
    assert [value for value, _label in field.choices] == ["soft", "outline", "bold"]
    with translation.override("en"):
        assert str(field.verbose_name) == "Cards"
        assert str(field.help_text) == HELP
        assert [str(label) for label in Appearance.CardStyle.labels] == ["Soft shadow", "Outlined", "Bold"]
    assert Appearance.load().card_style == "soft"


def test_the_field_follows_the_corners_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("card_style") == names.index("corners") + 1


@pytest.mark.parametrize("model", [EarlierLook, SavedStyle])
def test_earlier_looks_and_saved_styles_have_the_field_without_choices(model):
    # Ruling 574: like their other fields, so a value a later version drops still loads.
    field = model._meta.get_field("card_style")
    assert (field.max_length, field.default) == (10, "soft") and not field.choices


def test_new_entries_are_soft_unless_told():
    assert EarlierLook.objects.create(used_until=timezone.now()).card_style == "soft"
    assert SavedStyle.objects.create(name="Summer").card_style == "soft"
    assert SavedStyle.objects.create(name="Bold one", card_style="bold").card_style == "bold"


# --- the migration (Rulings 553, 574) ----------------------------------------------------------

def test_the_migration_adds_the_field_to_the_three_models_and_nothing_else():
    migration = importlib.import_module("theming.migrations.0018_card_style").Migration
    assert migration.dependencies == [("theming", "0017_always_dark")]
    assert [(type(op).__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "appearance", "card_style"),
        ("AddField", "earlierlook", "card_style"),
        ("AddField", "savedstyle", "card_style"),
    ]
    assert all((op.field.default, op.field.max_length) == ("soft", 10) for op in migration.operations)
    appearance = migration.operations[0].field
    assert appearance.choices == [("soft", "Soft shadow"), ("outline", "Outlined"), ("bold", "Bold")]
    assert (appearance.verbose_name, appearance.help_text) == ("Cards", HELP)
    assert not any(op.field.choices for op in migration.operations[1:])


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_soft():
    """The real migration, backwards and forwards: the appearance, an old earlier look and an
    old saved style all come back with soft cards."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0017_always_dark")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, corners="round")
        old.get_model("theming", "EarlierLook").objects.create(corners="round", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Old", name_key="old", corners="round")
        migrate([("theming", "0018_card_style")])
        for model in (Appearance, EarlierLook, SavedStyle):
            assert list(model.objects.values_list("corners", "card_style")) == [("round", "soft")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the look (Ruling 553) ---------------------------------------------------------------------

def test_the_card_style_is_part_of_the_look_right_after_the_corners():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 61 added the edge, round 84 the buttons, round 88 the headings' style
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_an_earlier_look_keeps_its_card_style():
    now = timezone.now()
    record_earlier_look({**BASE, "card_style": "bold"}, BASE, now)
    assert list(EarlierLook.objects.values_list("card_style", flat=True)) == ["bold"]
    # Back to bold: the soft look is kept, the bold entry is current and dropped.
    record_earlier_look(BASE, {**BASE, "card_style": "bold"}, now)
    assert list(EarlierLook.objects.values_list("card_style", flat=True)) == ["soft"]


def test_a_card_style_change_alone_is_a_change_of_look():
    from theming.admin import _look_changed

    assert _look_changed(BASE, {**BASE, "card_style": "outline"})
    assert not _look_changed(BASE, dict(BASE))


# --- the editor saves it (Rulings 552, 566, 574; 576a) -----------------------------------------

def test_the_select_follows_the_corners_in_shapes_and_header(admin_client):
    """Round 94 reverses Ruling 566 (Rulings 4921, 4934): the cards' choice is a group of radio
    cards, as Corners is; it was a plain select because the scripts read ``.options``."""
    from tests.test_choice_cards import cards_of, field_names

    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    # Round 61 added the edge after the pattern (Ruling 1701), round 84 the buttons after the cards (Ruling 3931).
    assert sections["Shapes and header"] == ["corners", "card_style", "buttons", "motion", "celebrate", "header",
                                             "pattern", "edge"]  # round 72 (Ruling 2827)
    html = response.content.decode()
    names = field_names(html)
    assert names[names.index("corners"):names.index("corners") + 3] == ["corners", "card_style", "buttons"]  # Ruling 3931
    # Radio cards like Corners (Ruling 4934 reverses 566's plain select).
    assert cards_of(html, "card_style") == ([
        ("soft", "Soft shadow"), ("outline", "Outlined"), ("bold", "Bold")], "soft")
    assert HELP in html
    assert '<select name="card_style"' not in html and '<select name="corners"' not in html


@pytest.mark.parametrize("style", ["outline", "bold", "soft"])
def test_the_editor_saves_the_card_style(admin_client, style):
    set_appearance(card_style="outline" if style == "soft" else "soft")
    response = admin_client.post(CHANGE_URL, form_data(card_style=style), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().card_style == style


def test_an_unknown_card_style_is_refused(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(card_style="glass"), **EN)
    assert response.status_code == 200
    assert Appearance.objects.get().card_style == "soft"


def test_a_change_of_card_style_keeps_the_old_look_and_a_style_keeps_it(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(card_style="bold", save_style_as="Loud"), **EN)
    assert response.status_code == 302
    assert list(EarlierLook.objects.values_list("card_style", flat=True)) == ["soft"]
    assert SavedStyle.objects.get().card_style == "bold"



def test_saved_styles_and_earlier_looks_carry_it_and_ready_made_styles_do_not(admin_client):
    """Ruling 574: one click brings a style's or an earlier look's cards back; a ready-made
    style leaves the club's choice alone (Ruling 554), so its button has no such attribute."""
    from tests.test_earlier_looks import row_buttons
    from tests.test_own_styles import make_styles, style_row

    set_appearance(card_style="outline")
    make_styles("Loud", card_style="bold")
    EarlierLook.objects.create(**{**BASE, "card_style": "soft"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    (style,) = style_row(html)
    (earlier,) = row_buttons(html)
    assert 'data-corners="soft" data-card_style="bold" data-motion="none" data-header="light"' in style
    assert 'data-corners="soft" data-card_style="soft" data-motion="none" data-header="light"' in earlier
    ready_made = html[html.index('id="appearance-presets"'):html.index('<h3 id="appearance-styles-heading">')]
    assert ready_made.count('class="appearance-preset"') == 9
    assert "data-card_style" not in ready_made


# --- the theme's CSS (Rulings 555-557, 567-570) ------------------------------------------------

from datetime import datetime, timedelta  # noqa: E402
from hashlib import sha256  # noqa: E402
from pathlib import Path  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from tests.factories import make_session  # noqa: E402
from tests.test_always_dark import BEFORE, PRINT  # noqa: E402
from tests.test_dark_mode_choice import inline_css  # noqa: E402
from theming.palette import contrast, mix  # noqa: E402
from theming.presets import PRESETS  # noqa: E402
from theming.theme import Theme, _colours, current_theme, theme_from  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIGHT_OUTLINE = "--card-line:1px solid rgb(27 35 39 / .30);--card-shadow:none;"
DARK_OUTLINE = "--card-line:1px solid rgb(231 236 234 / .28);--card-shadow:none;"
LIGHT_BOLD = "--card-line:2px solid #1b2327;--card-shadow:4px 4px 0 #1f6f5c;"
DARK_BOLD = "--card-line:2px solid #e7ecea;--card-shadow:4px 4px 0 #499580;"  # #599486 before Ruling 4701
# A few looks that reach every part of the theme's CSS.
LOOKS = {
    "default": {},
    "berry": {"accent": "#a23b72", "background": "tinted", "font": "rounded", "corners": "round",
              "header": "colour", "pattern": "dots", "layout": "cards"},
    "alpine": {"accent": "#1f4e8c", "second_colour": "#d52b1e", "font": "modern",
               "heading_font": "classic", "header": "colour"},
    "sunny": {"accent": "#ffe066", "background": "tinted", "text_size": "larger", "corners": "square",
              "font": "legible"},
    "black": {"accent": "#111111"},
}
# sha256 of all_css() for each look, taken before this round: soft writes every byte as before.
# Berry and alpine re-pinned for Ruling 3701 (round 82): a diff of all_css() before and after shows
# only the dark --header and --pattern of their club-colour header changed. Default, berry and alpine
# re-pinned for Ruling 4701 (round 92, Ruling 4760c): only the dark --accent, --accent-edge and
# --link moved, and default's light-header dark --pattern, a tone of the link.
CSS_BEFORE = {
    "default": "ebde79a87d041c9a66e937c6a76769d120b6613075e1fd105df42aa43745c291",
    "berry": "0cda8b23c80f07d50b8021c1cc37a691d44ffffd808aad94de89a38e0a7ca799",
    "alpine": "81c8a632607ca2193f3de605aa6f580d4ca227aa67882ff0bef02d4c9699d030",
    "sunny": "84f2660e57c5a61e3355928bd7d2adc3e10dbcbf89e288f815f48899c27846e6",
    "black": "facd733c80672f5c38290ee894605e9a912f53fd0f5388236c2e741c9de224e6",
}
# The nine ready-made colours, a very light and a very dark one (Ruling 569).
COLOURS = [preset["accent"] for preset in PRESETS] + ["#ffe066", "#111111"]


def all_css(look: dict) -> str:
    """Every CSS the theme writes for ``look``, in each dark mode choice."""
    out = []
    for dark_mode in ("auto", "off", "on"):
        theme = theme_from(Appearance(**look, dark_mode=dark_mode))
        out += [theme.page_css, theme.css]
        out += [theme.css_for_mode(mode, only=only, text=text)
                for mode in ("light", "dark") for only in (False, True) for text in (False, True)]
    return "\n".join(out)


def expected_props(theme: Theme, palette) -> str:
    """The two properties as Rulings 567-570 word them, worked out here on their own."""
    if theme.card_style == "outline":
        red, green, blue = (int(palette.text[i:i + 2], 16) for i in (1, 3, 5))
        alpha = ".28" if palette == theme.dark else ".30"
        return f"--card-line:1px solid rgb({red} {green} {blue} / {alpha});--card-shadow:none;"
    if theme.card_style == "bold":
        return f"--card-line:2px solid {palette.text};--card-shadow:4px 4px 0 {palette.edge};"
    return ""


def test_the_theme_carries_the_card_style_soft_by_default():
    assert Theme.__dataclass_fields__["card_style"].default == "soft"
    set_appearance(card_style="bold")
    assert current_theme().card_style == "bold"


@pytest.mark.parametrize("stored, style", [
    ("soft", "soft"), ("outline", "outline"), ("bold", "bold"), ("glass", "soft"), ("", "soft"),
    ("BOLD", "soft"),
])
def test_an_unknown_value_is_soft(stored, style):
    # Ruling 567: like the pattern, only a known value.
    assert theme_from(Appearance(card_style=stored)).card_style == style


@pytest.mark.parametrize("name", LOOKS)
def test_soft_writes_the_css_byte_for_byte_as_before(name):
    for stored in ("soft", "glass"):
        css = all_css({**LOOKS[name], "card_style": stored})
        assert sha256(css.encode()).hexdigest() == CSS_BEFORE[name], stored
    assert "--card-" not in all_css(LOOKS[name])


def test_soft_writes_nothing_of_its_own():
    theme = theme_from(Appearance())
    assert theme._card_props(theme.light) == theme._card_props(theme.dark) == ""


def test_outlined_on_the_default_look(client):
    # Ruling 569: 30 % of the text colour in light, 28 % in dark; no shadow.
    set_appearance(card_style="outline")
    css = inline_css(client.get("/", **EN).content.decode())
    light, dark = "--pattern:#d7e5e2;", "--pattern:#233735;"  # #263736 before 4701
    assert css == (
        BEFORE["auto"][2].replace(light, light + LIGHT_OUTLINE).replace(dark, dark + DARK_OUTLINE)
        + PRINT.replace(light, light + LIGHT_OUTLINE)
    )


@pytest.mark.parametrize("stored", ["off", "on"])
def test_bold_on_the_default_look_light_and_dark(client, stored):
    # Ruling 570: the outline in the text colour, the shadow in the outline shade, which for
    # this club colour is the club colour itself.
    set_appearance(card_style="bold", dark_mode=stored)
    css = inline_css(client.get("/", **EN).content.decode())
    light, dark = "--pattern:#d7e5e2;", "--pattern:#233735;"  # #263736 before 4701
    if stored == "off":
        screen = BEFORE["off"][2].replace(light, light + LIGHT_BOLD)
    else:
        screen = current_theme().css_for_mode("dark", only=True, text=True)
        assert screen.startswith(":root{color-scheme:only dark;--bg:#121719;")
        assert dark + DARK_BOLD + "--font:" in screen
    assert css == screen + PRINT.replace(light, light + LIGHT_BOLD)


def test_bold_uses_the_darkened_shade_for_a_very_light_club_colour():
    theme = theme_from(Appearance(accent="#ffe066", card_style="bold"))
    edge = theme.light.edge
    assert edge != "#ffe066" and theme.light.accent != edge
    assert theme._card_props(theme.light) == f"--card-line:2px solid #1b2327;--card-shadow:4px 4px 0 {edge};"
    assert contrast(edge, theme.light.bg) >= 3 and contrast(edge, theme.light.card) >= 3
    # The club colour itself would vanish against the page (why Ruling 570 corrects 557).
    assert contrast("#ffe066", theme.light.bg) < 1.5


@pytest.mark.parametrize("dark_mode, light_blocks, dark_blocks", [
    ("auto", 2, 1), ("off", 2, 0), ("on", 1, 1),
])
@pytest.mark.parametrize("style", ["outline", "bold"])
@pytest.mark.parametrize("name", LOOKS)
def test_the_two_properties_follow_each_palettes_colours(name, style, dark_mode, light_blocks, dark_blocks):
    """Ruling 567: in the light root, the device-dark block, the one-mode root and the print
    fragment; the rest of the CSS is soft's, byte for byte."""
    look = {**LOOKS[name], "dark_mode": dark_mode}
    soft, theme = theme_from(Appearance(**look)), theme_from(Appearance(**look, card_style=style))
    light, dark = expected_props(theme, theme.light), expected_props(theme, theme.dark)
    assert theme._card_props(theme.light) == light and theme._card_props(theme.dark) == dark
    page = str(theme.page_css)
    assert page.count(_colours(theme.light, theme.has_second) + light) == light_blocks
    assert page.count(_colours(theme.dark, theme.has_second) + dark) == dark_blocks
    assert page.count("--card-line:") == page.count("--card-shadow:") == light_blocks + dark_blocks
    assert page.replace(light, "").replace(dark, "") == soft.page_css
    # On paper the light ones, last (Ruling 567: a dark phone prints the light line).
    assert page.endswith(light + "}}")


@pytest.mark.parametrize("style", ["outline", "bold"])
@pytest.mark.parametrize("name", LOOKS)
def test_one_mode_css_carries_them_only_for_members_pages(name, style):
    """The previews (text=True) follow; the programme and the poster (text=False) write
    nothing new (Ruling 567)."""
    soft = theme_from(Appearance(**LOOKS[name]))
    theme = theme_from(Appearance(**LOOKS[name], card_style=style))
    for mode, palette in (("light", theme.light), ("dark", theme.dark)):
        colours = _colours(palette, theme.has_second)
        for only in (False, True):
            assert theme.css_for_mode(mode, only=only) == soft.css_for_mode(mode, only=only)
            members = soft.css_for_mode(mode, only=only, text=True)
            assert theme.css_for_mode(mode, only=only, text=True) == members.replace(
                colours, colours + expected_props(theme, palette), 1)


def test_the_programme_and_the_poster_are_unchanged(admin_client):
    session = make_session()
    set_appearance(card_style="bold", dark_mode="on")
    theme = current_theme()
    for path in ("/admin/signups/session/programme/", f"/admin/signups/session/{session.pk}/poster/"):
        html = admin_client.get(path, **EN).content.decode()
        assert f"<style>{theme.css_for_mode('light')}</style>" in html, path
        assert "--card-" not in html, path


# --- they show (Ruling 569, 570) ---------------------------------------------------------------

LINE = re.compile(r"--card-line:(\d)px solid (?:rgb\((\d+) (\d+) (\d+) / (\.\d+)\)|(#[0-9a-f]{6}));")
SHADOW = re.compile(r"--card-shadow:(none|4px 4px 0 (#[0-9a-f]{6}));")


def line_colour(props: str, card: str) -> str:
    """The line as drawn: over the card's own background (border-box), so its colour is the
    text colour's share over the card."""
    match = LINE.search(props)
    if match.group(6):
        return match.group(6)
    red, green, blue = (int(match.group(n)) for n in (2, 3, 4))
    return mix("#%02x%02x%02x" % (red, green, blue), card, float(match.group(5)))


@pytest.mark.parametrize("header", ["light", "colour"])
@pytest.mark.parametrize("background", ["plain", "tinted"])
@pytest.mark.parametrize("accent", COLOURS)
def test_an_outlined_card_shows_against_card_and_page(accent, background, header):
    theme = theme_from(Appearance(accent=accent, background=background, header=header, card_style="outline"))
    for palette in (theme.light, theme.dark):
        props = theme._card_props(palette)
        assert SHADOW.search(props).group(1) == "none"
        line = line_colour(props, palette.card)
        assert contrast(line, palette.card) >= 1.5, (accent, palette.bg)
        assert contrast(line, palette.bg) >= 1.5, (accent, palette.bg)


def test_22_percent_would_not_show_on_every_page():
    """Why Ruling 569 corrects 556: the spec's 22 % falls under 1.5:1 on a tinted page."""
    lowest = min(
        contrast(mix(palette.text, palette.card, .22), palette.bg)
        for accent in COLOURS for background in ("plain", "tinted")
        for palette in [theme_from(Appearance(accent=accent, background=background)).light]
    )
    assert lowest < 1.5


@pytest.mark.parametrize("header", ["light", "colour"])
@pytest.mark.parametrize("background", ["plain", "tinted"])
@pytest.mark.parametrize("accent", COLOURS)
def test_a_bold_card_shows_its_line_and_its_shadow(accent, background, header):
    theme = theme_from(Appearance(accent=accent, background=background, header=header, card_style="bold"))
    for palette in (theme.light, theme.dark):
        props = theme._card_props(palette)
        assert LINE.search(props).group(1) == "2"
        line, shadow = line_colour(props, palette.card), SHADOW.search(props).group(2)
        assert contrast(line, palette.card) >= 4.5 and contrast(line, palette.bg) >= 4.5
        assert contrast(shadow, palette.card) >= 3 and contrast(shadow, palette.bg) >= 3, (accent, shadow)


# --- site.css and the other stylesheets (Rulings 555, 559, 561, 564, 571, 572) -----------------

SITE_CSS = ROOT / "signups/static/signups/site.css"
STYLESHEETS = [ROOT / f"signups/static/signups/{name}.css" for name in ("site", "cards", "spotlight")]
# The classes that make an element a card, or that only card elements carry (Ruling 572).
CARD = re.compile(r"\.(?:card|session-card|spotlight-card|welcome|subscribe|steps)(?![\w-])")
# What draws a card's edge: the shorthands and the width and style (a colour is free, Ruling 571).
EDGE = re.compile(r"^(?:box-shadow|border(?:-(?:top|right|bottom|left|block|inline)(?:-(?:start|end))?)?"
                  r"(?:-(?:width|style))?)$")


def rules(css: str):
    """(at-rules around it, selector, declarations) for every style rule in ``css``."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found, stack, start = [], [], 0
    for index, char in enumerate(css):
        if char == "{":
            stack.append(css[start:index].strip())
            start = index + 1
        elif char == "}":
            if stack:
                head = stack.pop()
                body = css[start:index]
                if not head.startswith("@") and "{" not in body:
                    declarations = [part.split(":", 1) for part in body.split(";") if ":" in part]
                    found.append((tuple(stack), head, [(name.strip(), value.strip())
                                                       for name, value in declarations]))
            start = index + 1
    return found


def subjects(selector: str) -> list[str]:
    """The last compound of each selector in the list, without :has() and :not()."""
    parts, depth, current = [], 0, ""
    for char in selector:
        depth += (char == "(") - (char == ")")
        if char == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    parts.append(current)
    found = []
    for part in parts:
        part = re.sub(r":(?:has|not)\((?:[^()]|\([^()]*\))*\)", "", part.strip())
        last = re.split(r"\s*[ >+~]\s*(?![^()]*\))", part)[-1]
        found.append(last)
    return found


def test_the_card_rule_reads_the_two_properties_with_todays_values():
    css = SITE_CSS.read_text(encoding="utf-8")
    [(context, _selector, declarations)] = [rule for rule in rules(css) if rule[1] == ".card" and not rule[0]]
    assert dict(declarations)["border"] == "var(--card-line, 1px solid var(--line))"
    assert dict(declarations)["box-shadow"] == "var(--card-shadow, var(--shadow))"
    assert dict(declarations)["border-radius"] == "var(--radius)"  # Ruling 558: the corners stay


def test_print_still_drops_the_cards_shadow():
    # Ruling 561: a bold card prints with its outline and no shadow.
    css = SITE_CSS.read_text(encoding="utf-8")
    assert [declarations for context, selector, declarations in rules(css)
            if context == ("@media print",) and selector == ".card"] == [[("box-shadow", "none")]]


def test_no_other_rule_draws_a_cards_edge():
    """Ruling 572: only the .card rule (with the properties) and print's no-shadow set a
    card's border or shadow; hover and focus change only its colour (Ruling 571)."""
    found = []
    for sheet in STYLESHEETS:
        for context, selector, declarations in rules(sheet.read_text(encoding="utf-8")):
            if not any(CARD.search(subject) and "::" not in subject for subject in subjects(selector)):
                continue
            for name, value in declarations:
                if EDGE.match(name):
                    found.append((sheet.name, context, selector, name, value))
    assert found == [
        ("site.css", (), ".card", "border", "var(--card-line, 1px solid var(--line))"),
        ("site.css", (), ".card", "box-shadow", "var(--card-shadow, var(--shadow))"),
        ("site.css", ("@media print",), ".card", "box-shadow", "none"),
    ]


def test_the_hover_rules_change_only_the_colour():
    found = {}
    for sheet in STYLESHEETS:
        for _context, selector, declarations in rules(sheet.read_text(encoding="utf-8")):
            if selector in (".session-card:hover, .session-card:focus-visible",
                            ".spotlight-card:hover, .spotlight-card:focus-within"):
                found[selector] = declarations
    assert list(found.values()) == [[("border-color", "var(--link)")]] * 2


def test_the_subjects_helper_finds_the_card():
    assert subjects(".session-cards .session-card") == [".session-card"]
    assert subjects(".welcome img, .steps li::before") == ["img", "li::before"]
    assert subjects("body:has(.card) main") == ["main"]
    assert subjects(":root:not([data-mode]) :is(.session-thumb, .card)") == [":is(.session-thumb, .card)"]


def test_site_css_stays_within_the_caps():
    size = SITE_CSS.stat().st_size
    assert size <= 20200  # Ruling 564: no cap rises
    assert size <= 20_200  # test_cover_home's own cap, raised by round 43 (Ruling 620)


# --- the pages, soft (Ruling 555) --------------------------------------------------------------

VARYING = [
    (re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"'), 'name="csrfmiddlewaretoken" value=""'),
    (re.compile(r"\?v=[0-9a-f]+"), "?v="),  # the save's time and the icons' version
    (re.compile(r"/card-[0-9a-f]+\.jpg"), "/card-.jpg"),  # the share picture's version
    (re.compile(r"<style>.*?</style>", re.S), "<style></style>"),
]
# sha256 of each page below as served before this round, with VARYING blanked.
PAGES_BEFORE = {
    # Re-taken after round 44 joined the time ranges (Ruling 729): only the joiners changed.
    # Re-taken for Ruling 1222 (round 56): a diff against the page before the round shows only
    # the footer's new ' <a href="/my/">My sign-ups</a>', right before Privacy, on all three.
    ("home", "list", "auto"): "e83a186eab2841ba73033ff76855c5cb0bd06a555b5ffcccc2635736b949b1f6",
    ("home", "cards", "on"): "f4381c5747241246926765960e3a0122f1652f0080439f0b202482a3e535710c",
    # Re-taken after round 43 changed the session page (its notices, links and form), and
    # after round 44 joined its time ranges and added the sign-up bar, its wrapper and sheet.
    ("session", "list", "off"): "3ce422c20506dccf6a15b18d1ea751bdc6378528dccc014919a67377465723bc",
}


def a_fixed_programme():
    """The same sessions on every run: far ahead, fixed ids, one in the spotlight."""
    starts = datetime(2030, 3, 14, 15, 0, tzinfo=ZoneInfo("Europe/Zurich"))
    make_session(title="Basteln", place="Raum 1", starts_at=starts, public_id="cardstyle01", max_people=10)
    make_session(title="Waldtag", place="Wald", starts_at=starts + timedelta(days=2),
                 public_id="cardstyle02", spotlight=True)
    make_session(title="Singen", place="Saal", starts_at=starts + timedelta(days=40), public_id="cardstyle03")


def masked(html: str) -> str:
    for pattern, blank in VARYING:
        html = pattern.sub(blank, html)
    return html


WELCOME_SHEET = '<link rel="stylesheet" href="/static/signups/welcome.css">'
PRINT_SHEET = '<link rel="stylesheet" href="/static/signups/home-print.css" media="print">'
SPOTLIGHT_DOT = re.compile('(<span class="spotlight-when" id="spotlight-when">[^<]*) ·\u00a0')


def before_round_74(html: str) -> str:
    """The home page (or its preview) as before round 74: the link to welcome.css, which comes
    with any welcome text (Ruling 2915), and the print sheet, which comes with a spotlight
    (Ruling 2929), taken out, and the no-break space after the dot of the spotlight's date
    line (Ruling 2930) a space again. Each found exactly once, so the hashes still say that
    nothing else changed."""
    assert html.count(WELCOME_SHEET) == html.count(PRINT_SHEET) == 1
    html = html.replace(WELCOME_SHEET, "").replace(PRINT_SHEET, "")
    html, found = SPOTLIGHT_DOT.subn(r"\1 · ", html)
    assert found == html.count('id="spotlight-when"') == 1
    return html


SIGNUP_BAR_DOT = re.compile('(<a class="button signup-bar" href="#signup">[^<]*) ·&nbsp;')


def session_page_before_round_74(html: str) -> str:
    """The session page as before round 74: the no-break space after the dot of the phone's
    sign-up bar (Rulings 2930, 2952f) a space again, found exactly once, so the hashes still say
    that nothing else changed."""
    html, found = SIGNUP_BAR_DOT.subn(r"\1 · ", html)
    assert found == html.count('class="button signup-bar"') == 1
    return html


STATUS_SHEET = '\n  <link rel="stylesheet" href="/static/signups/status.css">'
ICON = {name: (ROOT / f"signups/templates/signups/icons/{name}.svg").read_text(encoding="utf-8").strip()
        for name in ("alert", "users", "clock", "list-numbered")}
# Round 80's chips and their markup before (Ruling 3521): places free was chip-ok, few left
# chip-wait with the people icon, and a date chip's roomy state had no class.
CHIPS_BEFORE_80 = (
    ('<span class="chip chip-free">', '<span class="chip chip-ok">'),
    ('<span class="chip chip-few">' + ICON["alert"], '<span class="chip chip-wait">' + ICON["users"]),
    ('<span class="date-state chip-few">', '<span class="date-state chip-wait">'),
    ('<span class="date-state chip-free">', '<span class="date-state">'),
)


# A row's chips in «More sessions» (Ruling 3523): before round 80 a row there that was not an
# example showed none.
MORE_CHIPS = re.compile(r'\n        <span class="chips">.*?\n        </span>\n        ', re.S)


def before_round_80(html: str) -> str:
    """A family page (or its preview) as before round 80: the status chips' sheet, linked on a
    line of its own right after site.css, taken out, found exactly once; the chips of «More
    sessions» rows taken out (the pinned pages have no example there); and the chips' classes
    and icons as they were (Rulings 3521, 3523), so the hashes still say that nothing else
    changed."""
    assert html.count(STATUS_SHEET) == 1
    html = html.replace(STATUS_SHEET, "")
    start = html.find('<section class="more-sessions"')
    if start != -1:
        end = html.index("</section>", start)
        assert "chip-neutral" not in html[start:end]
        html = html[:start] + MORE_CHIPS.sub("", html[start:end]) + html[end:]
    for now, before in CHIPS_BEFORE_80:
        html = html.replace(now, before)
    return html


LINES_SHEET = '\n  <link rel="stylesheet" href="/static/signups/lines.css">'
ROOM_KEPT = "Raum\u00a01"  # a_fixed_programme()'s first place, kept together by nobreak
ERRORS_SCRIPT = '\n<script src="/static/signups/errors.js" defer></script>'  # a session page's, after steppers.js


def before_round_81(html: str, kept=(ROOM_KEPT,), session_page=False) -> str:
    """A page as before round 81: the link to lines.css, right after site.css on every themed
    page, taken out, and the no-break spaces nobreak puts in ``kept`` (here «Raum 1», the first
    session's place on its card and on its page) spaces again (Ruling 3605). Each found exactly
    once, so the hashes still say that nothing else changed. A session page, with its form to
    sign up, also loses the errors.js script (Ruling 3604): exactly once on each of the six
    pinned session pages, and none on the home pages and previews (Ruling 3654c)."""
    assert html.count(LINES_SHEET) == 1
    html = html.replace(LINES_SHEET, "")
    assert html.count(ERRORS_SCRIPT) == (1 if session_page else 0)
    html = html.replace(ERRORS_SCRIPT, "")
    assert "errors.js" not in html
    for words in kept:
        assert html.count(words) == 1, words
        html = html.replace(words, words.replace("\u00a0", " "))
    return html


# Round 79's session page: the two-column sheet, first in the page's scripts block on a line of
# its own, where the page has a sign-up card, the editor's preview included (Ruling 3421); the
# bar's script on a line of its own after the bar's sheet, where there is a bar (Ruling 3422).
# On every family page, the header, the footer and any notice or look-preview band carry the
# wide column after their class (Ruling 3424).
COLUMNS_SHEET = '<link rel="stylesheet" href="/static/signups/session-columns.css">\n'
BAR_SCRIPT = '<script src="/static/signups/signup-bar.js" defer></script>\n'
WIDE_COLUMN = ' style="--col:64rem"'


def before_round_79(html: str) -> str:
    """A family page (or its preview) as before round 79: the session page's two-column sheet
    and the sign-up bar's script taken out, each found exactly once on a page with a sign-up
    card or a bar and nowhere else, and the wide column's attribute taken off the header, the
    footer and the bands, found once on each, so the hashes still say that nothing else
    changed."""
    assert html.count(COLUMNS_SHEET) == ('<section class="card" id="signup"' in html)
    assert html.count(BAR_SCRIPT) == ('class="button signup-bar"' in html)
    bands = 2 + ('<section class="notice-band"' in html) + ('<div class="look-preview-band"' in html)
    assert html.count(WIDE_COLUMN) == bands
    assert re.search(r'<header class="site-header[^"]*"' + WIDE_COLUMN, html)
    assert '<footer class="site-footer"' + WIDE_COLUMN in html
    return html.replace(COLUMNS_SHEET, "").replace(BAR_SCRIPT, "").replace(WIDE_COLUMN, "")


# Round 90's chip on the session page (Rulings 4501, 4521): the home page's, under the facts and,
# while open, in the card in place of the grey hint «N places left». The one under the facts carries
# «is-open» in the open state, for the columns sheet to hide it beside the card (Ruling 4561c).
ROOM_CHIP = re.compile(r'<p class="room-chip(?: is-open)?">\n        <span class="chip [^"]+"><svg [^>]*>.*?</svg>'
                       r'([^<]*)</span>\n        </p>')
FACTS_CHIP_OPEN = '<p class="room-chip is-open">'


WAIT_CHIP = '<span class="chip chip-wait">'


def before_round_90(html: str, session_page=False) -> str:
    """A family page (or its preview) as before round 90: the violet chip's numbered list the
    clock again (Ruling 4504), wherever a full session shows it; on an open session's page with a
    maximum, the chip under the facts (with its «is-open», Ruling 4561c) taken out with its line,
    and the card's chip (without it) the grey hint again, each found exactly once; no other page has
    one. So the hashes still say that nothing else changed."""
    assert html.count(WAIT_CHIP) == html.count(WAIT_CHIP + ICON["list-numbered"])
    html = html.replace(WAIT_CHIP + ICON["list-numbered"], WAIT_CHIP + ICON["clock"])
    found = ROOM_CHIP.findall(html)
    assert html.count('class="room-chip') == len(found) == (2 if session_page else 0)
    if session_page:
        first = ROOM_CHIP.search(html)
        assert first.group(0).startswith(FACTS_CHIP_OPEN) and html.count(FACTS_CHIP_OPEN) == 1
        assert html[first.end()] == "\n" and html.find('<p class="add-to-calendar">', first.end()) == first.end() + 1
        html = html[:first.start()] + html[first.end() + 1:]
        html, changed = ROOM_CHIP.subn(r'<p class="hint">\1</p>', html)
        assert changed == 1
    return html


# Round 91's compact rows (Rulings 4601, 4607, 4631): their sheet, where list rows are.
ROWS_SHEET = '<link rel="stylesheet" href="/static/signups/rows.css">'


def before_round_91(html: str) -> str:
    """A family page (or its preview) as before round 91: the compact rows' sheet taken out. It is
    linked exactly once where there are list rows, on a home page in the list layout with sessions
    (first in its scripts line, where cards.css goes) and on a session page with «More sessions»
    (on a line of its own), and nowhere else, so the hashes still say that nothing else changed."""
    rows = '<ul class="session-list" role="list">' in html
    assert html.count(ROWS_SHEET) == rows
    if '<section class="more-sessions"' in html:
        assert html.count(ROWS_SHEET + "\n") == 1
        return html.replace(ROWS_SHEET + "\n", "")
    return html.replace(ROWS_SHEET, "")


@pytest.mark.parametrize("page, layout, dark_mode", list(PAGES_BEFORE))
def test_soft_renders_the_pages_byte_for_byte_as_before(client, settings, page, layout, dark_mode):
    settings.TIME_ZONE = "Europe/Zurich"
    a_fixed_programme()
    set_appearance(club_name="Spielgruppe", welcome_text="Willkommen!", notice_text="Sommerpause",
                   layout=layout, dark_mode=dark_mode, card_style="soft")
    url = "/" if page == "home" else "/s/cardstyle01/"
    html = masked(client.get(url, **EN).content.decode())
    assert 'class="card' in html and "Sommerpause" in html
    html = before_round_91(html)  # Rulings 4601, 4631
    html = before_round_90(html, session_page=page == "session")  # Rulings 4501, 4521, 4528
    if page == "home":
        html = before_round_74(html)
    else:
        html = session_page_before_round_74(html)  # Ruling 2952f
    html = before_round_80(html)  # Ruling 3521
    html = before_round_81(html, session_page=page == "session")
    html = before_round_79(html)  # Rulings 3421, 3422, 3424
    assert sha256(html.encode()).hexdigest() == PAGES_BEFORE[(page, layout, dark_mode)]


# --- the editor: previews, earlier looks, the script (Rulings 562, 563, 573, 575) --------------

from tests.test_earlier_looks import MODERN, labels  # noqa: E402

SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
SCRIPT_SHA256 = "de536ed65a8d6248fed70680d7e517d7e6863bed1be990c3e6b034ef5ac05f35"  # re-pinned by Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)


def test_the_preview_takes_the_three_values():
    from theming.admin import _CHOICES

    assert _CHOICES["card_style"] == ["soft", "outline", "bold"]


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("style", ["outline", "bold"])
def test_the_previews_follow_an_unsaved_card_style(admin_client, mode, style):
    from tests.test_preview_home import get as get_preview

    set_appearance()
    theme = theme_from(Appearance(card_style=style))
    palette = theme.dark if mode == "dark" else theme.light
    for page in ("home", "session"):
        css = inline_css(get_preview(admin_client, mode=mode, page=page, card_style=style))
        assert css == theme.css_for_mode(mode, text=True)
        assert css.count("--card-line:") == 1 and expected_props(theme, palette) in css


@pytest.mark.parametrize("asked", [None, "glass", "Bold"])
def test_a_preview_without_a_known_value_shows_the_saved_one(admin_client, asked):
    from tests.test_preview_home import get as get_preview

    set_appearance(card_style="outline")
    params = {} if asked is None else {"card_style": asked}
    css = inline_css(get_preview(admin_client, mode="light", **params))
    assert LIGHT_OUTLINE in css


def test_the_labels_are_msgids_with_the_earlier_look_context():
    from theming.admin import _DIFFERENCES

    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    for value, label in (("soft", "Soft cards"), ("outline", "Outlined cards"), ("bold", "Bold cards")):
        assert f'"{value}": pgettext_lazy("earlier look", "{label}"),' in source
    with translation.override("en"):
        assert {value: str(label) for value, label in _DIFFERENCES["card_style"].items()} == {
            "soft": "Soft cards", "outline": "Outlined cards", "bold": "Bold cards"}
    # In the look's order: after the corners, before the pattern.
    names = list(_DIFFERENCES)
    assert names.index("card_style") == names.index("corners") + 1 < names.index("pattern")


def test_no_ready_made_style_sets_the_card_style():
    from theming.admin import _NOT_IN_A_STYLE

    assert "card_style" in _NOT_IN_A_STYLE
    assert all("card_style" not in preset for preset in PRESETS)


def test_an_earlier_look_names_its_cards_when_they_differ(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "card_style": "bold"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "card_style": "outline", "corners": "round", "pattern": "waves"},
                               used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**BASE, "card_style": "bold"}, used_until=now - timedelta(hours=2))
    assert labels(admin_client) == [  # only what differs from the saved look (Ruling 4810, round 93)
        "Bold cards",
        "Outlined cards · Round corners · and 1 more setting",  # two settings, then the rest (Ruling 4863)
        "Forest · Bold cards",  # never part of a ready-made style: it follows the name
    ]


def test_the_cards_are_named_only_when_they_differ(admin_client):
    set_appearance(**{**MODERN, "card_style": "bold"})
    EarlierLook.objects.create(**{**MODERN, "card_style": "bold", "corners": "round"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Round corners"]  # Ruling 4810
    set_appearance(**{**MODERN, "card_style": "soft"})
    assert labels(admin_client) == ["Bold cards · Round corners"]


def test_the_script_follows_the_card_style_and_a_ready_made_style_keeps_it():
    script = SCRIPT.read_text(encoding="utf-8")
    # Ruling 562: after the heading font, with the parts no ready-made style carries.
    assert ('const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", '
            '"text_size", "dark_mode"];') in script
    assert "// Ready-made styles set the heading font too and carry none of the other nine." in script
    # A ready-made style's button has no data-card_style (test above), and the handler skips a
    # part a button does not carry, so the select keeps the club's choice (Ruling 554).
    handler = script[script.index("presets.querySelectorAll"):]
    assert ("const value = button.dataset[name];\n          if (value === undefined) {\n"
            "            continue;\n          }") in handler


def test_the_script_is_pinned_and_within_its_cap():
    data = SCRIPT.read_bytes()
    assert len(data) == 17556 and sha256(data).hexdigest() == SCRIPT_SHA256  # Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)
    assert len(data) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 575; Rulings 915, 1425, 1347 and 1807 raised the cap
