"""Round 84: a style for the buttons (Rulings 3901-3912; the builder check, 3921-3942, binds;
3950a- in §4)."""
import importlib
import re
from datetime import timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import record_earlier_look
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.plans import make_plan

ROOT = Path(__file__).resolve().parent.parent
LABEL = "Buttons"
HELP = "How the main buttons look on the families' pages."  # Ruling 3932: pinned, full stop included
CHOICES = [("filled", "Filled"), ("tinted", "Tinted"), ("outlined", "Outlined"), ("bold", "Bold")]
STYLES = ("tinted", "outlined", "bold")
# The default look, fifteen values (Ruling 3926); sixteen with round 88's headings (Ruling 4338).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


# --- the field (Rulings 3901, 3921, 3923, 3931, 3932, 3935; plan task 1) -----------------------

def test_the_field_is_a_choice_of_four_that_starts_filled():
    field = Appearance._meta.get_field("buttons")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "filled" == Appearance.ButtonStyle.FILLED
    assert Appearance.ButtonStyle.values == ["filled", "tinted", "outlined", "bold"]
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)


def test_the_words_have_the_rulings_msgids_and_contexts():
    """Ruling 3932: «Tinted» has its own context (the page background's «Tinted» is another
    thing); «Outlined» and «Bold» are the cards' words, each with a Translators comment."""
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class ButtonStyle"):source.index("class HeadingStyle")]  # round 88's after it
    assert 'FILLED = "filled", _("Filled")' in block
    assert 'TINTED = "tinted", pgettext_lazy("button style", "Tinted")' in block
    assert 'OUTLINED = "outlined", _("Outlined")' in block
    assert 'BOLD = "bold", _("Bold")' in block
    assert block.count("# Translators:") == 4
    assert 'f"' not in block and "f'" not in block  # gettext in an f-string is lost to makemessages
    assert '_("Buttons")' in source and f'_("{HELP}")' in source


def test_the_field_follows_the_edge_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("buttons") == names.index("edge") + 1


def test_the_buttons_are_the_fifteenth_value_of_a_look():
    """Round 88's headings' style is the sixteenth and last (Ruling 4336)."""
    assert len(LOOK) == 16 and LOOK[-2] == "buttons"
    assert LOOK[:14] == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                         "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode",
                         "edge")


def test_the_stored_looks_keep_it_without_choices():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("buttons")
        assert (field.max_length, field.choices, field.default) == (10, None, "filled"), model


def test_the_form_has_it_right_after_the_edge():
    """Ruling 3923.3: ten tests assert fields[:len(LOOK)] == LOOK."""
    fields = AppearanceForm.Meta.fields
    assert fields.index("buttons") == fields.index("edge") + 1
    assert fields.index("month_overview") == fields.index("buttons") + 2  # round 88's headings between
    assert tuple(fields[:len(LOOK)]) == LOOK


def test_the_migration_adds_the_field_to_the_four_models():
    migration = importlib.import_module("theming.migrations.0032_button_style").Migration
    assert migration.dependencies == [("theming", "0031_logo_height")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AddField", "appearance", "buttons"), ("AddField", "earlierlook", "buttons"),
        ("AddField", "plannedlook", "buttons"), ("AddField", "savedstyle", "buttons")]
    appearance = operations[0].field
    assert (appearance.default, appearance.max_length) == ("filled", 10)
    assert (appearance.verbose_name, appearance.help_text) == (LABEL, HELP)
    assert appearance.choices == CHOICES
    for operation in operations[1:]:
        assert (operation.field.default, operation.field.max_length, operation.field.choices) == (
            "filled", 10, None)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_read_as_filled():
    """Ruling 3926: the appearance, the earlier looks, the saved styles and the plans saved before
    this round have filled buttons."""
    old = migrate([("theming", "0031_logo_height")])
    try:
        today = timezone.localdate()
        old.get_model("theming", "Appearance").objects.create(pk=1, header="colour", card_style="bold")
        old.get_model("theming", "EarlierLook").objects.create(card_style="bold", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Winter", name_key="winter")
        old.get_model("theming", "PlannedLook").objects.create(name="Winter", starts_on=today, ends_on=today)
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    assert Appearance.objects.get().buttons == "filled"
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert list(model.objects.values_list("buttons", flat=True)) == ["filled"], model


@pytest.mark.django_db
def test_the_select_follows_the_cards_in_shapes_and_header(admin_client):
    """Ruling 3931: corners, cards, buttons, motion, …; the label and the help in the editor."""
    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    assert sections["Shapes and header"] == ["corners", "card_style", "buttons", "motion", "celebrate",
                                             "header", "pattern", "edge"]
    html = response.content.decode()
    select = re.search(r'<select name="buttons"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == CHOICES
    assert '<label class="required" for="id_buttons">Buttons:</label>' in html
    assert HELP in html


# --- the stored looks keep it (Rulings 3909, 3926) -----------------------------------------------

@pytest.mark.django_db
def test_the_editor_saves_the_buttons_and_a_style_keeps_them(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(buttons="outlined", save_style_as="Lines"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().buttons == "outlined"
    assert SavedStyle.objects.get().buttons == "outlined"
    # The replaced look, with its filled buttons, is an earlier look.
    assert list(EarlierLook.objects.values_list("buttons", flat=True)) == ["filled"]


@pytest.mark.django_db
def test_the_editor_refuses_an_unknown_style(admin_client):
    set_appearance(buttons="tinted")
    response = admin_client.post(CHANGE_URL, form_data(buttons="glossy"), **EN)
    assert response.status_code == 200
    assert "buttons" in response.context["adminform"].form.errors
    assert Appearance.objects.get().buttons == "tinted"


@pytest.mark.django_db
def test_a_plan_copies_the_styles_buttons():
    style = SavedStyle.objects.create(name="Bold", **{**DEFAULT, "card_style": "bold", "buttons": "bold"})
    today = timezone.localdate()
    plan = make_plan(style, today, today + timedelta(days=2))
    assert PlannedLook.objects.get(pk=plan.pk).buttons == "bold"


@pytest.mark.django_db
def test_an_earlier_look_keeps_the_buttons():
    record_earlier_look({**DEFAULT, "buttons": "tinted"}, {**DEFAULT, "buttons": "bold"}, timezone.now())
    assert list(EarlierLook.objects.values_list("buttons", flat=True)) == ["tinted"]


@pytest.mark.django_db
def test_an_unknown_stored_style_loads():
    """No choices on a stored look: a value a later version no longer offers still loads."""
    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "buttons": "glossy"})
    assert SavedStyle.objects.get(pk=style.pk).buttons == "glossy"


@pytest.mark.django_db
def test_the_saved_style_and_earlier_look_buttons_carry_it(admin_client):
    """Ruling 3923.8: data-buttons after data-edge on a saved style's and an earlier look's
    button; the ready-made ones carry none, so pressing one leaves the buttons alone (3941.1)."""
    set_appearance(**{**DEFAULT, "accent": "#a23b72", "header": "colour", "font": "modern"})
    SavedStyle.objects.create(name="Getönt", **{**DEFAULT, "buttons": "tinted"})
    EarlierLook.objects.create(**{**DEFAULT, "buttons": "bold"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    start = html.index('id="appearance-presets"')
    section = html[start:html.index("</section>", start)]
    ready = section[:section.index('id="appearance-styles-heading"')]
    own = section[section.index('id="appearance-styles-heading"'):section.index('id="appearance-earlier-heading"')]
    earlier = section[section.index('id="appearance-earlier-heading"'):]
    assert ready.count('class="appearance-preset"') == 9 and "data-buttons" not in ready
    assert 'data-edge="straight" data-buttons="tinted" data-heading_style=' in own  # round 88's after it
    assert 'data-edge="straight" data-buttons="bold" data-heading_style=' in earlier


# --- the look code, version 3 (Ruling 3926; plan task 2) ----------------------------------------

from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, round 61's and this round's.
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
LOOK3 = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
# Round 88 writes look4/, the headings' style after the buttons (Ruling 4338).
LOOK4 = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"
BOLD = {**DEFAULT, "card_style": "bold", "buttons": "bold"}
BOLD_CODE = "look4/1f6f5c/-/plain/standard/same/soft/bold/none/light/none/list/standard/auto/straight/bold/standard"


def test_codes_are_written_with_the_buttons_after_the_edge():
    """Re-pinned by Ruling 4338: look4/, the headings' style after the buttons."""
    assert look_code(DEFAULT) == LOOK4
    assert look_code(BOLD) == BOLD_CODE
    for style in ("filled", *STYLES):
        assert look_code({**DEFAULT, "buttons": style}).endswith(f"/auto/straight/{style}/standard")


def test_an_unknown_style_has_no_code():
    assert look_code({**DEFAULT, "buttons": "glossy"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, BOLD, {**DEFAULT, "buttons": "tinted"},
                                  {**DEFAULT, "header": "colour", "edge": "wave", "buttons": "outlined"}])
def test_the_buttons_round_trip(look):
    assert read_look_code(look_code(look)) == look


def test_a_look2_code_is_read_with_filled_buttons():
    assert read_look_code(LOOK2) == DEFAULT
    assert read_look_code(f"«{LOOK2.upper()}».") == DEFAULT
    assert list(read_look_code(LOOK2)) == list(LOOK)
    wavy = LOOK2.replace("/light/", "/colour/").replace("/straight", "/wave")
    assert read_look_code(wavy) == {**DEFAULT, "header": "colour", "edge": "wave"}
    assert look_code(read_look_code(LOOK2)) == LOOK4  # written again as look4 (Ruling 4338)


def test_a_look1_code_is_read_straight_and_filled():
    assert read_look_code(LOOK1) == DEFAULT
    assert look_code(read_look_code(LOOK1)) == LOOK4
    assert read_look_code(LOOK3) == DEFAULT  # this round's own code, with standard headings


@pytest.mark.parametrize("text", [
    LOOK1 + "/straight",  # look1 with fourteen values
    LOOK1.rsplit("/", 1)[0],  # look1 with twelve
    LOOK2 + "/filled",  # look2 with fifteen
    LOOK2.rsplit("/", 1)[0],  # look2 with thirteen
    LOOK3.rsplit("/", 1)[0],  # look3 with fourteen
    LOOK3 + "/bold",  # look3 with sixteen
    LOOK4.replace("look4/", "look5/"),  # a later version's (re-pinned by Ruling 4338)
    LOOK2.replace("look2/", "look5/"),
    LOOK3.replace("/filled", "/glossy"),
    LOOK3.replace("/filled", "/"),
    LOOK3.replace("look3/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


def test_the_count_message_names_every_version():
    """Re-pinned by Ruling 4338: sixteen values, four versions."""
    with pytest.raises(ValueError, match="sixteen values, or fewer after look1/, look2/ and look3/"):
        read_look_code(LOOK3 + "/bold")


@pytest.mark.django_db
def test_a_preview_link_made_before_still_opens_filled(client):
    """Ruling 3926: its signed code is look2/ (or look1/)."""
    from theming.look_preview import COOKIE, make_token, read_token

    set_appearance(buttons="bold", card_style="bold")
    for code in (LOOK2, LOOK1):
        token = make_token(code)[0]
        assert read_token(token).look == DEFAULT
        client.cookies[COOKIE] = token
        html = client.get("/", **EN).content.decode()
        assert "look-preview-band" in html and "data-buttons" not in html


def test_the_script_writes_and_reads_look3():
    """look-code.js as look_code.py (Ruling 3926), within its new cap; it writes look4/ since round
    88 (Ruling 4338) and still reads look3/ with this round's buttons."""
    script = ROOT / "theming/static/theming/look-code.js"
    text = script.read_text(encoding="utf-8")
    assert '"look4/" + names' in text and '"look2/"' not in text and '"look3/"' not in text
    assert 'if (v < 3) parts.push("filled"); // Ruling 3926' in text
    assert script.stat().st_size <= 3900  # Ruling 3926 raised the cap (3800 before)


# --- the colours (Rulings 3904, 3905, 3922, 3928-3930; plan task 3) ----------------------------

from theming.palette import (  # noqa: E402
    BLACK, PAPER_ALPHA, WHITE, _box, _oklch, build_palettes, button_surfaces, button_tint, contrast, mix,
)
from theming.theme import Theme, buttons_of, theme_from  # noqa: E402

# The builder check's colours (Ruling 3904: yellow, light green, mid grey, near-black) and the
# ready-made styles', with white, black and a few that stand out.
SWEEP = ["#f5c400", "#8fd14f", "#808080", "#111111", "#2563eb", "#1f6f5c", "#1d5fa8", "#a23b72",
         "#f2b705", "#e4572e", "#3d4a5c", "#1f4e8c", "#2e7d32", "#0e6f7c", "#ffffff", "#000000",
         "#ffff00", "#00ffff", "#ff00ff", "#66cc77", "#ccccbb"]
BACKGROUNDS = ("plain", "tinted", "glow", "paper")


def palettes(accent, background, header=False, second=None):
    light, dark = build_palettes(accent, tinted=background == "tinted", coloured_header=header,
                                 second=second, glow=background == "glow", paper=background == "paper")
    return ((light, BLACK), (dark, WHITE))


def test_the_theme_is_filled_by_default():
    assert Theme.__dataclass_fields__["buttons"].default == "filled"
    assert theme_from(Appearance()).buttons == "filled"


@pytest.mark.parametrize("style", ["filled", *STYLES])
def test_the_theme_wears_the_stored_style_whatever_else_is_chosen(style):
    """Ruling 3922: no dependency, unlike the edge; the stored value is the shown value."""
    for header in ("light", "colour"):
        for card_style in ("soft", "outline", "bold"):
            appearance = Appearance(buttons=style, header=header, card_style=card_style)
            assert buttons_of(appearance) == theme_from(appearance).buttons == style


@pytest.mark.parametrize("style", ["glossy", "", "BOLD", "bold ", None])
def test_an_unknown_value_is_filled(style):
    """Only a known value: it becomes an attribute on every page (Ruling 3922)."""
    assert theme_from(Appearance(buttons=style)).buttons == "filled"


def test_the_surfaces_are_the_ones_the_palettes_are_stepped_against():
    """Ruling 3930: the cards and the page; the glows' box corners, as _with_glow builds them;
    paper's strongest grain pixel, as _with_paper does."""
    (light, black), (dark, white) = palettes("#1f6f5c", "plain")
    assert button_surfaces(light, black) == [light.card, light.bg]
    (light, black), (dark, white) = palettes("#1f6f5c", "glow")
    assert light.glow_a and dark.glow_a
    for palette in (light, dark):
        corners = [*_box(palette.glow_a, palette.bg), *_box(palette.glow_b, palette.bg)]
        assert button_surfaces(palette, BLACK) == list(dict.fromkeys([palette.card, palette.bg, *corners]))
    (light, black), (dark, white) = palettes("#1f6f5c", "paper")
    assert button_surfaces(light, black, paper=True) == [light.card, light.bg, mix(BLACK, light.bg, PAPER_ALPHA[0])]
    assert button_surfaces(dark, white, paper=True) == [dark.card, dark.bg, mix(WHITE, dark.bg, PAPER_ALPHA[1])]


@pytest.mark.parametrize("accent", SWEEP)
@pytest.mark.parametrize("background", BACKGROUNDS)
def test_the_tint_and_its_words_always_pass(accent, background):
    """Ruling 3904, computed: the words 4.5:1 on the tint, its hover and every surface (the
    outlined button has no fill), the tint 1.1:1 from every surface, the hover a step deeper,
    and the outline (--accent-edge) 3:1 against every surface, in light and dark, with either
    header and with or without a second colour."""
    for header in (False, True):
        for second in (None, "#2e86ab"):
            for palette, towards in palettes(accent, background, header, second):
                surfaces = button_surfaces(palette, towards, paper=background == "paper")
                tint, hover, ink = button_tint(palette, towards, paper=background == "paper")
                where = (accent, background, header, second, towards)
                assert min(contrast(tint, surface) for surface in surfaces) >= 1.1, where
                assert min(contrast(ink, colour) for colour in (tint, hover, *surfaces)) >= 4.5, where
                assert contrast(hover, palette.card) > contrast(tint, palette.card), where
                assert min(contrast(palette.edge, surface) for surface in surfaces) >= 3.0, where


# The builder check's table (Ruling 3930), plain page, light header: (share, tint, ink) per mode.
# Since round 92 the dark tint is drawn in the club's hue (Rulings 4703, 4705), and the dark link is
# lifted in it (4701); before: #313221/#f5c400, #262c2f/#9b9b9b, #212d2f/#74a599, #2f2827/#e97856
# and #32383b/#ffffff. The light ones are as before; white's is now a grey drawn in OKLCH.
TABLE = {
    "#f5c400": (("#fbeaa3", "#7c6400"), ("#362900", "#f5c400")),
    "#808080": (("#e8e8e8", "#616161"), ("#2a2a2a", "#9d9d9d")),
    "#1f6f5c": (("#e0ebe8", "#1e6b58"), ("#0e2f26", "#6aa897")),
    "#e4572e": (("#fbe4de", "#a94022"), ("#511605", "#ec7e5e")),
    "#ffffff": (("#e8e8e8", "#606060"), ("#2a2a2a", "#ffffff")),  # light: a grey, as 16 % of the link was
}


@pytest.mark.parametrize("accent", TABLE)
def test_the_builder_checks_numbers(accent):
    for (palette, towards), (tint, ink) in zip(palettes(accent, "plain"), TABLE[accent]):
        assert button_tint(palette, towards)[::2] == (tint, ink)


def test_the_tint_is_the_club_colours_share_and_the_hover_eight_more():
    """On a light page as before; on a dark page the club's hue in OKLCH since round 92 (Ruling
    4703): a share of the card's blue-green grey took it away (10 % and 18 % before)."""
    (light, black), (dark, white) = palettes("#f5c400", "plain")
    tint, hover, _ink = button_tint(light, black)
    assert (tint, hover) == (mix(light.accent, light.card, .36), mix(light.accent, light.card, .44))
    tint, hover, _ink = button_tint(dark, white)
    assert (tint, hover) == ("#362900", "#423200")
    assert abs(_oklch(tint)[2] - _oklch(dark.accent)[2]) < 2 and _oklch(hover)[0] - _oklch(tint)[0] == pytest.approx(.04, abs=.003)


def test_whites_tint_is_a_grey():
    """Ruling 3930: no share of white stands out from a white card. Since round 92 (Ruling 4703)
    the tint is drawn in OKLCH without chroma, a grey, not the link's share: #e8e8e8 as before, its
    hover #dbdbdb (#dddddd before)."""
    (light, black), _dark = palettes("#ffffff", "plain")
    tint, hover, _ink = button_tint(light, black)
    assert (tint, hover) == ("#e8e8e8", "#dbdbdb")


from tests.test_card_style import all_css  # noqa: E402


def btn(css) -> dict:
    return dict(re.findall(r"(--btn-[a-z]+):([^;]+);", str(css)))


@pytest.mark.parametrize("style", ["tinted", "outlined"])
@pytest.mark.parametrize("background", BACKGROUNDS)
def test_the_theme_carries_the_colours_in_light_and_dark(style, background):
    """Ruling 3930: Theme._button_props, in css (both blocks), page_css and the members'
    css_for_mode, with the light and the dark palette's own colours."""
    theme = theme_from(Appearance(accent="#f5c400", background=background, buttons=style))
    paper = background == "paper"
    light = dict(zip(("--btn-tint", "--btn-hover", "--btn-ink"), button_tint(theme.light, BLACK, paper)))
    dark = dict(zip(("--btn-tint", "--btn-hover", "--btn-ink"), button_tint(theme.dark, WHITE, paper)))
    head, tail = str(theme.css).split("@media (prefers-color-scheme: dark)")
    assert btn(head) == light and btn(tail) == dark
    assert str(theme.css) in str(theme.page_css)
    assert btn(theme.css_for_mode("light", text=True)) == light
    assert btn(theme.css_for_mode("dark", only=True, text=True)) == dark
    always_dark = theme_from(Appearance(accent="#f5c400", background=background, buttons=style, dark_mode="on"))
    screen, printed = str(always_dark.page_css).split("@media print")
    assert btn(screen) == dark and btn(printed) == {}  # the sheet is screen-only (Ruling 3924)


@pytest.mark.parametrize("style", ["filled", "tinted", "outlined", "bold"])
def test_never_for_the_poster_and_the_programme(style):
    """Ruling 3930: css_for_mode without the text is the printed pages'; they have no buttons."""
    theme = theme_from(Appearance(accent="#a23b72", buttons=style))
    for mode in ("light", "dark"):
        assert "--btn-" not in theme.css_for_mode(mode)


@pytest.mark.parametrize("style", ["filled", "bold"])
def test_filled_and_bold_add_nothing_to_the_themes_css(style):
    """Ruling 3929: bold is the palette's own text and edge; filled is today's look."""
    for look in ({"accent": "#a23b72"}, {"accent": "#f5c400", "background": "paper"},
                 {"accent": "#1d5fa8", "background": "glow", "card_style": "bold"}):
        assert all_css({**look, "buttons": style}) == all_css(look)
        assert "--btn-" not in all_css({**look, "buttons": style})


# --- the page: the attribute and the sheet (Rulings 3924, 3925, 3925a; plan task 4) -------------

from django.conf import settings as django_settings  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.test import override_settings  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import PREVIEW_URL  # noqa: E402
from tests.test_card_style import rules  # noqa: E402
from theming.theme import current_theme  # noqa: E402

BASE_HTML = ROOT / "signups/templates/signups/base.html"
BUTTONS_CSS = ROOT / "signups/static/signups/buttons.css"
SHEET = f'<link rel="stylesheet" href="{static("signups/buttons.css")}">'
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
# base.html's two lines as round 83 left them: the filled pages are rendered from them too.
OLD_HTML = (
    '<html lang="{{ LANGUAGE_CODE }}"{% if preview_mode %} data-mode="{{ preview_mode }}"{% elif theme.mode != "auto" %}'
    ' data-mode="{{ theme.mode }}"{% endif %}{% if theme.motion != "none" %} data-motion="{{ theme.motion }}"{% endif %}>\n'
)
OLD_HEAD = (
    '  {% block scripts %}{% endblock %}{% if theme.edge and theme.edge != "straight" %}'
    "<link rel=\"stylesheet\" href=\"{% static 'signups/edge.css' %}\">{% endif %}{% block motion %}{% endblock %}\n"
)
FILLED_LOOKS = [
    {"buttons": "filled"},
    {"buttons": "filled", "card_style": "bold", "header": "colour", "edge": "wave", "motion": "rise"},
    {"buttons": "glossy", "background": "paper", "dark_mode": "on"},  # a value this version does not know
]


def line_of(source, start):
    begin = source.index(start)
    begin = source.rindex("\n", 0, begin) + 1
    return source[begin:source.index("\n", begin) + 1]


def old_base():
    """Templates whose signups/base.html is today's with the two lines of round 83."""
    source = BASE_HTML.read_text(encoding="utf-8")
    source = source.replace(line_of(source, "<html lang="), OLD_HTML)
    source = source.replace(line_of(source, "{% block scripts %}"), OLD_HEAD)
    engine = django_settings.TEMPLATES[0]
    loaders = [("django.template.loaders.locmem.Loader", {"signups/base.html": source}),
               "django.template.loaders.app_directories.Loader"]
    return override_settings(TEMPLATES=[{**engine, "APP_DIRS": False,
                                         "OPTIONS": {**engine["OPTIONS"], "loaders": loaders}}])


def get(client, url, status=200, **params):
    response = client.get(url, params, **EN)
    assert response.status_code == status, url
    return CSRF.sub("", response.content.decode())


def head(html):
    return html[:html.index("</head>")]


def html_tag(html):
    return re.search(r"<html [^>]*>", html).group(0)


def test_the_old_lines_are_still_round_83s_but_for_this_round():
    """The two lines the byte-for-byte test swaps back are today's but for the attribute and
    the link (so the test compares what this round changed, and nothing else)."""
    source = BASE_HTML.read_text(encoding="utf-8")
    attribute = '{% if theme.buttons and theme.buttons != "filled" %} data-buttons="{{ theme.buttons }}"{% endif %}'
    link = ("{% if theme.buttons and theme.buttons != \"filled\" %}"
            "<link rel=\"stylesheet\" href=\"{% static 'signups/buttons.css' %}\">{% endif %}")
    # Round 88's headings follow the buttons on both lines (Ruling 4350): taken out here.
    from tests.test_heading_style import ATTRIBUTE, LINK

    assert line_of(source, "<html lang=").replace(ATTRIBUTE, "") == OLD_HTML.replace(">\n", attribute + ">\n")
    assert line_of(source, "{% block scripts %}").replace(LINK, "") == OLD_HEAD.replace(
        "{% block motion %}", link + "{% block motion %}")


@pytest.mark.django_db
@pytest.mark.parametrize("look", FILLED_LOOKS)
def test_filled_leaves_every_page_byte_for_byte(admin_client, look):
    """Ruling 3924: no attribute, no link, no --btn-*: the families' pages, a 404, the editor's
    previews and the ended preview's page, as round 83's base.html renders them."""
    from theming.look_preview import make_token

    set_appearance(notice_text="Sommerpause", welcome_text="Willkommen", **look)
    session = make_session(title="Basteln", spotlight=True)
    signup = make_signup(session)
    ended = reverse("look_preview", args=[make_token(LOOK3, timezone.now() - timedelta(days=3))[0]])
    urls = {"/": 200, reverse("session_detail", args=[session.public_id]): 200, "/privacy/": 200, "/my/": 200,
            reverse("manage", args=[signup.token]): 200, "/nowhere/": 404, ended: 410}
    previews = [{"page": "home", "mode": "light", **look}, {"page": "session", "mode": "dark", **look}]

    def render():
        pages = [get(admin_client, url, status) for url, status in urls.items()]
        return pages + [get(admin_client, PREVIEW_URL, **params) for params in previews]

    now = render()
    with old_base():
        before = render()
    assert now == before
    for html in now:
        assert "data-buttons" not in html and "buttons.css" not in html and "--btn-" not in html


@pytest.mark.django_db
@pytest.mark.parametrize("style", STYLES)
def test_a_style_adds_the_attribute_and_the_sheet(client, style):
    set_appearance(buttons=style, motion="fade")
    session = make_session()
    for url in ("/", reverse("session_detail", args=[session.public_id]), "/privacy/", "/my/"):
        html = get(client, url)
        assert html_tag(html) == f'<html lang="en" data-motion="fade" data-buttons="{style}">'
        assert html.count(SHEET) == 1 and SHEET in head(html)
    assert SHEET in head(get(client, "/nowhere/", 404))


@pytest.mark.django_db
def test_the_sheet_comes_after_the_edge_and_before_the_motion(client):
    """Ruling 3924: after every sheet of the page's own block and the edge's, before motion.css."""
    set_appearance(layout="cards", month_overview=True, motion="fade", welcome_text="Hi",
                   header="colour", edge="wave", buttons="bold", card_style="bold")
    make_session(title="Soon", spotlight=True)
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', head(get(client, "/")))
    # Ruling 3953e: round 80's status.css and round 81's lines.css follow site.css; buttons.css stays
    # where Ruling 3924 put it, after the edge's.
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "welcome", "edge", "buttons",
                      "motion"]


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["home", "session"])
def test_the_editors_previews_show_the_style(admin_client, page):
    """Ruling 3938: the previews read it through _CHOICES; an unknown value keeps the saved one."""
    set_appearance(buttons="outlined")
    for params, style in (({"buttons": "tinted"}, "tinted"), ({"buttons": "glossy"}, "outlined"), ({}, "outlined"),
                          ({"buttons": "filled"}, None)):
        html = get(admin_client, PREVIEW_URL, page=page, mode="dark", **params)
        if style:
            assert f' data-buttons="{style}">' in html_tag(html) and SHEET in head(html), params
        else:
            assert "data-buttons" not in html and "buttons.css" not in html, params


@pytest.mark.django_db
def test_the_editor_opens_its_previews_with_the_style(admin_client):
    set_appearance(buttons="bold", card_style="bold")
    html = get(admin_client, CHANGE_URL)
    frames = re.findall(r'<iframe[^>]*src="([^"]+)"', html)
    assert len(frames) == 3 and all("buttons=bold" in src for src in frames)


@pytest.mark.django_db
def test_a_previewed_look_on_a_phone_wears_its_style(client):
    from theming.look_preview import COOKIE, make_token

    set_appearance()
    client.cookies[COOKIE] = make_token(LOOK3.replace("/filled", "/tinted"))[0]
    html = get(client, "/")
    assert "look-preview-band" in html and ' data-buttons="tinted">' in html_tag(html) and SHEET in head(html)
    assert "--btn-tint:" in html


@pytest.mark.django_db
def test_the_500_page_the_poster_and_the_programme_stay_filled(admin_client):
    """Ruling 3924: the 500 page links only site.css; the printable pages have no buttons."""
    page = (ROOT / "signups/templates/500.html").read_text(encoding="utf-8")
    assert "buttons.css" not in page and "data-buttons" not in page
    set_appearance(buttons="tinted")
    session = make_session()
    for url in (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/"):
        html = get(admin_client, url)
        assert "buttons.css" not in html and "data-buttons" not in html and "--btn-" not in html


@pytest.mark.django_db
def test_emails_the_manifest_and_the_pictures_ignore_the_style(client, settings):
    """Ruling 3902: an email's one link stays the club colour's; the same bytes with and without."""
    from signups import link_card, messages
    from signups.share_picture import share_picture_png
    from tests.test_email_html import DEFAULT_NOTE, fixed_signup

    settings.LANGUAGE_CODE = "en"
    session = make_session(title="Basteln")
    signup = fixed_signup()

    def made():
        theme = current_theme()
        return (messages.build_message(messages.CONFIRM, signup, note=DEFAULT_NOTE).html,
                client.get("/manifest.webmanifest").content,
                share_picture_png(session), link_card.draw(session, theme, None))

    set_appearance(buttons="filled")
    filled = made()
    for style in STYLES:
        # Not saved through the model: the same updated_at, so the same versions in the icons' URLs.
        Appearance.objects.filter(pk=1).update(buttons=style)
        cache.clear()
        assert current_theme().buttons == style
        assert made() == filled, style


# --- buttons.css (Rulings 3924, 3925, 3925a, 3927; plan task 4) ---------------------------------

def sheet():
    return BUTTONS_CSS.read_text(encoding="utf-8")


MAIN = ':is(main button[type="submit"], .button):not(.secondary, .danger)'
BAR = ".button.signup-bar:not(.secondary, .danger)"
HOVER = ':is(main button[type="submit"]:hover, .button:hover, .spotlight-card:hover .button):not(.secondary, .danger'


def declared(selector, context=("@media screen",)):
    found = [dict(declarations) for at, chosen, declarations in rules(sheet())
             if chosen == selector and at == tuple(context)]
    assert len(found) == 1, (selector, context, found)
    return found[0]


def test_the_sheet_stays_within_its_cap_of_2450_bytes():
    """2400 bytes, raised to 2450 by Ruling 3954a for the bar's colours in forced colours."""
    assert 0 < BUTTONS_CSS.stat().st_size <= 2450


def test_every_rule_is_on_screen_but_the_forced_colours_one():
    """Ruling 3924: print as today; Ruling 1746: no gate on forced-colors: none."""
    found = rules(sheet())
    assert found
    for context, selector, _declarations in found:
        if context == ("@media (forced-colors: active)",):
            assert selector in (f"[data-buttons] {MAIN}", f"[data-buttons] {BAR}"), selector
        else:
            assert context[0] == "@media screen", (context, selector)
    css = re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)
    assert "forced-colors: none" not in css and "print" not in css and "!important" not in css
    assert "transition" not in css and "animation" not in css and "transform" not in css


def test_each_style_on_the_main_buttons():
    """Ruling 3925a: tinted keeps its 1.5px border in the tint, so all four are one size."""
    assert declared(f'[data-buttons="tinted"] {MAIN}') == {
        "color": "var(--btn-ink)", "background": "var(--btn-tint)", "border-color": "var(--btn-tint)"}
    assert declared(f'[data-buttons="outlined"] {MAIN}') == {
        "color": "var(--btn-ink)", "background": "transparent", "border": "2px solid var(--accent-edge)"}
    # Bold's focus ring 5px out, clear of the 3px shadow it fused with (Ruling 3954b).
    assert declared(f'[data-buttons="bold"] {MAIN}') == {
        "border": "2px solid var(--text)", "box-shadow": "3px 3px 0 var(--accent-edge)", "outline-offset": "5px"}


def test_the_outlined_secondary_line_is_half_the_main_one():
    """Ruling 3927."""
    assert declared('[data-buttons="outlined"] .secondary') == {"border-width": "1px"}


def test_hover_only_where_a_pointer_hovers_and_never_for_filled():
    """Ruling 3925a: the tint a step deeper, the outline filled with the tint, the bold shadow 1px
    larger; the spotlight's button through its card, whose link covers it. The bar keeps its own
    shadow."""
    hover = ("@media screen", "@media (hover: hover)")
    assert declared(f'[data-buttons="tinted"] {HOVER})', hover) == {
        "background": "var(--btn-hover)", "border-color": "var(--btn-hover)"}
    assert declared(f'[data-buttons="outlined"] {HOVER})', hover) == {"background": "var(--btn-tint)"}
    assert declared(f'[data-buttons="bold"] {HOVER}, .signup-bar)', hover) == {
        "box-shadow": "4px 4px 0 var(--accent-edge)"}
    for context, selector, _declarations in rules(sheet()):
        assert (":hover" in selector) == (context == hover), selector
    assert "filled" not in re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)


PRESS = (':is(main button[type="submit"]:active, .button:active, .spotlight-card:active .button)'
         ':not(.secondary, .danger, .signup-bar)')


def test_the_bold_press_shrinks_the_shadow():
    """Ruling 3925a: site.css keeps the 1px press; the bold shadow follows it down. A mouse
    hovers while it presses, so the press is as specific as the hover and after it (Ruling
    3950h): Chromium showed the hover's 4px under a pressed mouse before."""
    selector = f'[data-buttons="bold"] {PRESS}'
    assert declared(selector) == {"box-shadow": "1px 1px 0 var(--accent-edge)"}
    hover = f'[data-buttons="bold"] {HOVER}, .signup-bar)'
    assert specificity(selector) == specificity(hover) == (0, 5, 0)
    assert sheet().index(selector) > sheet().index(hover)


def test_the_phone_bar_stays_a_bar():
    """Ruling 3925a: the outlined bar opaque, the bold bar its own shadow, the ring of a tinted
    or outlined bar in the words' colour (--on-accent would vanish on a pale fill). The bold bar
    keeps its own ring inside it too (Ruling 3954b): 5px out, --on-accent would vanish on the page."""
    assert declared('[data-buttons="outlined"] .button.signup-bar:not(.secondary, .danger)') == {
        "background": "var(--card)"}
    assert declared('[data-buttons="bold"] .button.signup-bar:not(.secondary, .danger)') == {
        "box-shadow": "0 -2px 12px rgb(0 0 0 / .12)", "outline-offset": "-.35rem"}
    bar_sheet = (ROOT / "signups/static/signups/signup-bar.css").read_text()
    assert bar_sheet.count("box-shadow: 0 -2px 12px rgb(0 0 0 / .12)") == 1
    assert ".signup-bar:focus-visible { outline: 3px solid var(--on-accent); outline-offset: -.35rem; }" in bar_sheet
    assert declared(':is([data-buttons="tinted"], [data-buttons="outlined"]) .signup-bar:focus-visible') == {
        "outline-color": "var(--btn-ink)"}


def test_forced_colours_draw_the_systems_button_with_a_line():
    """Ruling 3908 as 3925a words it: the browser's colours, a 2px line, no shadow."""
    assert declared(f"[data-buttons] {MAIN}", ("@media (forced-colors: active)",)) == {
        "border": "2px solid ButtonText", "box-shadow": "none"}


def test_forced_colours_give_the_bar_the_colours_filled_gives_it():
    """Ruling 3954a: the tinted and outlined colours (0,3,2) and the outlined bar's card (0,4,0)
    outweigh signup-bar.css's ButtonText on ButtonFace (0,1,0), so Chromium forced the bar's words
    to the link colour; the forced block puts them back, after the sheet's own bar rules and as
    heavy. signup-bar.css still says what Filled shows."""
    forced = ("@media (forced-colors: active)",)
    assert declared(f"[data-buttons] {BAR}", forced) == {"color": "ButtonText", "background": "ButtonFace"}
    assert specificity(f"[data-buttons] {BAR}") == (0, 4, 0) >= specificity(f'[data-buttons="tinted"] {MAIN}')
    assert sheet().index("@media (forced-colors: active)") > sheet().index(f'[data-buttons="outlined"] {BAR}')
    assert "  .signup-bar { color: ButtonText; background: ButtonFace; border: 2px solid ButtonText; }" in (
        ROOT / "signups/static/signups/signup-bar.css").read_text()


def specificity(selector):
    """Enough for this sheet: :is()/:not() count their most specific argument."""
    def one(part):
        ids = len(re.findall(r"#\w", part))
        classes = len(re.findall(r"\.[\w-]+|\[[^\]]+\]|:(?!is|not)[\w-]+", part))
        types = len(re.findall(r"(?:^|[\s(,>+~])([a-z][\w-]*)", part))
        return ids, classes, types
    total = [0, 0, 0]
    for inner in re.findall(r":(?:is|not)\(([^)]*)\)", selector):
        best = max(one(arg.strip()) for arg in inner.split(","))
        total = [a + b for a, b in zip(total, best)]
    rest = re.sub(r":(?:is|not)\([^)]*\)", "", selector)
    return tuple(a + b for a, b in zip(total, one(rest)))


def test_the_sheets_selectors_outweigh_the_pages_own():
    """Ruling 3925: (0,3,2) for the main buttons beats .signup-bar and .spotlight .button; the
    bar's own rules (0,4,0) beat that."""
    assert specificity(f'[data-buttons="tinted"] {MAIN}') == (0, 3, 2)
    assert specificity('[data-buttons="outlined"] .button.signup-bar:not(.secondary, .danger)') == (0, 4, 0)
    assert specificity(".spotlight .button") == (0, 2, 0) and specificity(".signup-bar") == (0, 1, 0)


@pytest.mark.django_db
def test_the_main_buttons_are_the_ones_the_sheet_names(client):
    """Ruling 3925: every main button the families' templates draw is a .button or a submit
    button inside main without .secondary or .danger; the language switch is outside main."""
    templates = ROOT / "signups/templates"
    primary = {
        # The waiting outcome's main button goes to other sessions (Ruling 4433).
        "signups/confirm_result.html": ['<a class="button" href="{% url \'session_calendar\'', '<a class="button" href="{% url \'home\' %}">'],
        "signups/csrf_failure.html": ['<a class="button" href="{{ reopen_url }}">'],
        "404.html": ['<a class="button" href="{% url \'home\' %}">'],
        "signups/_spotlight.html": ['<span class="button" aria-hidden="true">'],
        "signups/session_detail.html": ['<a class="button signup-bar" href="#signup">', '<button type="submit"{% if preview_mode %}'],
        "signups/my_signups.html": ['<button type="submit">'],
        "signups/manage.html": ['<button type="submit" name="action" value="rejoin">',
                                '<button type="submit" name="action" value="confirm">'],  # Ruling 4433
    }
    for name, tags in primary.items():
        text = (templates / name).read_text(encoding="utf-8")
        for tag in tags:
            assert tag in text, (name, tag)
    # The manage links of the confirm page are secondary in both outcomes now.
    assert '<a class="button" href="{{ manage_path }}">' not in (templates / "signups/confirm_result.html").read_text()
    assert '<a class="button" href="{% url \'home\' %}">' in (ROOT / "theming/templates/theming/look_ended.html").read_text()
    base = BASE_HTML.read_text(encoding="utf-8")
    assert base.index('<button type="submit" name="language"') > base.index("</main>")


# --- the editor: earlier looks, ready-made styles (Rulings 3909, 3923.7, 3932, 3941.1; plan task 5) ---

from hashlib import sha256  # noqa: E402

from tests.test_earlier_looks import MODERN, labels, row_buttons  # noqa: E402
from tests.test_earlier_looks import page as editor_page  # noqa: E402
from tests.test_two_colour_styles import ALPINE  # noqa: E402
from theming.admin import _DIFFERENCES, _NOT_IN_A_STYLE  # noqa: E402

BUTTON_LABELS = {"filled": "Filled buttons", "tinted": "Tinted buttons", "outlined": "Outlined buttons",
                 "bold": "Bold buttons"}


def test_the_earlier_look_labels_come_right_after_the_cards():
    assert list(_DIFFERENCES) == ["background", "heading_style", "corners", "card_style", "buttons", "motion",
                                  "pattern", "edge", "layout", "text_size", "dark_mode"]  # the headings: Ruling 4342
    with translation.override("en"):
        assert {value: str(label) for value, label in _DIFFERENCES["buttons"].items()} == BUTTON_LABELS
    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    for label in BUTTON_LABELS.values():
        assert f'pgettext_lazy("earlier look", "{label}")' in source  # Ruling 3932


def test_after_a_styles_name_the_buttons_may_follow_the_cards():
    """Ruling 3941.1: the ready-made styles do not set them, so their names do not say them."""
    assert _NOT_IN_A_STYLE == ("heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout",
                               "text_size", "dark_mode")  # the headings since round 88 (Ruling 4341)


@pytest.mark.django_db
def test_a_row_that_differs_in_the_buttons_says_so(admin_client):
    set_appearance(**{**MODERN, "buttons": "bold"})
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "buttons": "tinted"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round", "buttons": "outlined"},
                               used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Modern · Club-colour header · Soft corners · Tinted buttons",
                                    "Modern · Club-colour header · Round corners · Outlined buttons"]
    first, second = row_buttons(editor_page(admin_client))
    assert 'data-buttons="tinted"' in first and 'data-buttons="outlined"' in second
    # Where no row differs in them, nothing is said.
    EarlierLook.objects.filter(buttons="tinted").delete()
    set_appearance(**{**MODERN, "buttons": "outlined"})
    assert labels(admin_client) == ["Modern · Club-colour header · Round corners"]


@pytest.mark.django_db
def test_the_buttons_follow_the_cards_in_a_label(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "card_style": "bold", "buttons": "bold", "motion": "rise"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · Bold cards · Bold buttons · Rise"]


@pytest.mark.django_db
def test_after_a_styles_name_the_buttons_follow(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**ALPINE, "buttons": "tinted"}, used_until=now)
    EarlierLook.objects.create(**ALPINE, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Alpine · Tinted buttons", "Alpine · Filled buttons"]
    first, _second = row_buttons(editor_page(admin_client))
    for name, value in {**ALPINE, "buttons": "tinted"}.items():
        assert f'data-{name}="{value}"' in first


@pytest.mark.django_db
def test_an_unknown_button_style_in_history_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "buttons": "glossy"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · glossy"]


@pytest.mark.django_db
def test_an_own_styles_name_says_it_all(admin_client):
    """Ruling 393: a look equal to a saved style is its name alone, the buttons included."""
    set_appearance(**MODERN)
    SavedStyle.objects.create(name="Kräftig", **{**MODERN, "buttons": "bold", "card_style": "bold"})
    EarlierLook.objects.create(**{**MODERN, "buttons": "bold", "card_style": "bold"}, used_until=timezone.now())
    assert labels(admin_client) == ["Kräftig"]


# --- the editor's script (Ruling 3938) ------------------------------------------------------------

EDITOR_JS = ROOT / "theming/static/theming/appearance-admin.js"
LOOKS_LINE = ('const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", '
              '"layout", "text_size", "dark_mode"];')


def test_the_editor_script_sends_the_buttons_with_the_look():
    """The one array drives the preview's address, the change listeners and the saved-style and
    earlier-look buttons; nothing else in the file changes (17544 of 17550 bytes; round 87's name made it
    17560 of 17600, Ruling 4241; round 88's headings 17576, Ruling 4370a)."""
    data = EDITOR_JS.read_bytes()
    text = data.decode()
    assert LOOKS_LINE in text
    assert "// Ready-made styles set the heading font too and carry none of the other nine." in text
    assert len(data) == 17576 <= 17600  # Ruling 4370a (4241 before)
    assert sha256(data).hexdigest() == "9ef511ccd90c520fa5d8b73f19f310adaf542c9bc624c155f246f9817c000697"  # Ruling 4370a (4241 before)


# --- try a new look (Ruling 3939) -----------------------------------------------------------------

from collections import Counter  # noqa: E402

from tests.test_look_mix import CURRENT, GROUPS, OPTIONS, SEEDS, draws, needs_node, on_the_page  # noqa: E402

MIX_JS = ROOT / "theming/static/theming/look-mix.js"


def test_try_a_new_look_knows_the_buttons():
    text = MIX_JS.read_text(encoding="utf-8")
    assert 'shapes: ["corners", "card_style", "header", "pattern", "edge", "buttons"]' in text
    assert ('      look.buttons = half("buttons", "filled");\n'
            '      if (look.buttons == "bold" && look.card_style != "bold") look.buttons = "filled";') in text
    # Ruling 4051c: 8400 with a kept second colour's header (round 85's review); Ruling 4025: 8350 with the second
    # colour's header (round 85); Ruling 3953b: round 83's fixes took 8050, the
    # buttons' draw on top (Ruling 3939: +250 on 7800).
    assert MIX_JS.stat().st_size <= 8400


@needs_node
def test_the_buttons_are_in_the_shapes_section():
    assert GROUPS["shapes"][-1] == "buttons" and CURRENT["buttons"] == "filled"
    assert OPTIONS["buttons"] == ["filled", "tinted", "outlined", "bold"]


@needs_node
def test_the_draw_gives_bold_buttons_only_with_bold_cards():
    looks = draws(GROUPS)
    assert all(look["card_style"] == "bold" for look in looks if look["buttons"] == "bold")
    bold_cards = [look for look in looks if look["card_style"] == "bold"]
    assert any(look["buttons"] == "bold" for look in bold_cards)


@needs_node
def test_the_draw_keeps_the_buttons_filled_about_half_the_time():
    """Half the draws keep them filled; the other half picks one of the other three evenly, a bold
    one turning filled without the bold cards: so filled 1/2 + 1/6 x 2/3, tinted and outlined a
    sixth each, bold a sixth of the bold cards' third."""
    looks = draws(GROUPS)
    found = Counter(look["buttons"] for look in looks)
    assert set(found) == set(OPTIONS["buttons"])
    assert 0.53 * len(looks) < found["filled"] < 0.69 * len(looks), found
    for value in ("tinted", "outlined"):
        assert 0.11 * len(looks) < found[value] < 0.23 * len(looks), found
    assert 0.02 * len(looks) < found["bold"] < 0.1 * len(looks), found


@needs_node
def test_only_the_buttons_left_to_draw():
    """Every other shape held to the form's: a press brings tinted or outlined buttons, never bold
    with soft cards; with the bold cards bold too."""
    options = {**OPTIONS, "corners": ["soft"], "card_style": ["soft"], "header": ["light"], "pattern": ["none"],
               "edge": ["straight"]}
    looks = draws(["shapes"], options=options, seeds=SEEDS[:200])
    assert {look["buttons"] for look in looks} == {"tinted", "outlined"}
    current = {**CURRENT, "card_style": "bold"}
    looks = draws(["shapes"], current=current, options={**options, "card_style": ["bold"]}, seeds=SEEDS[:300])
    assert {look["buttons"] for look in looks} == {"tinted", "outlined", "bold"}


@needs_node
def test_a_kept_shapes_section_keeps_the_buttons():
    current = {**CURRENT, "card_style": "bold", "buttons": "bold"}
    for look in draws(["colours", "letters"], current=current, seeds=SEEDS[:200]):
        assert (look["card_style"], look["buttons"]) == ("bold", "bold")


@needs_node
def test_a_press_changes_the_buttons_and_back_puts_them_back():
    options = {**OPTIONS, "corners": ["soft"], "card_style": ["soft"], "header": ["light"], "pattern": ["none"],
               "edge": ["straight"]}
    begin, _kept, _kept_too, pressed, back = on_the_page(
        [["tick", "colours", True], ["tick", "letters", True], ["mix"], ["back"]], options=options)
    assert pressed["values"]["buttons"] in ("tinted", "outlined")
    assert ["buttons", "change", True] in pressed["events"]
    assert back["values"] == begin["values"] == CURRENT
    assert ["buttons", "change", True] in back["events"]


# --- the editor's pictures (Ruling 3933) ------------------------------------------------------------

from tests.test_look_thumb import BASE as THUMB_BASE  # noqa: E402
from tests.test_look_thumb import SHEET as THUMB_SHEET  # noqa: E402
from tests.test_look_thumb import classes, properties, rule  # noqa: E402
from theming.palette import BLACK, WHITE, build_palettes, button_tint  # noqa: E402
from theming.presets import PRESETS  # noqa: E402
from theming.thumbs import look_thumb, preset_thumbs  # noqa: E402


def test_a_filled_or_unknown_style_draws_the_picture_as_before():
    before = look_thumb({name: value for name, value in THUMB_BASE.items() if name != "buttons"})
    for value in ("filled", "glossy", "", None, "url(x)"):
        assert look_thumb({**THUMB_BASE, "buttons": value}) == before
    assert "thumb-button" not in before["classes"] and "fill" not in before["vars"]


@pytest.mark.parametrize("background", ["plain", "tinted", "glow", "paper"])
@pytest.mark.parametrize("dark_mode", ["auto", "on"])
def test_each_style_draws_the_bar_in_its_colours(background, dark_mode):
    look = {**THUMB_BASE, "accent": "#e4572e", "header": "colour", "background": background, "dark_mode": dark_mode}
    light, dark = build_palettes("#e4572e", tinted=background == "tinted", coloured_header=True,
                                 glow=background == "glow")
    palette, towards = (dark, WHITE) if dark_mode == "on" else (light, BLACK)
    # The tint from the page's own palette, paper's on paper (Ruling 3954c); the rest as before.
    on_paper = build_palettes("#e4572e", coloured_header=True, paper=True)[1 if dark_mode == "on" else 0]
    tint, _hover, _ink = button_tint(on_paper if background == "paper" else palette, towards, background == "paper")
    expected = {"tinted": {"fill": tint},
                "outlined": {"fill": palette.card, "ring": palette.edge},
                "bold": {"fill": palette.accent, "ring": palette.text, "drop": palette.edge}}
    for style, colours in expected.items():
        found = look_thumb({**look, "buttons": style})
        assert "thumb-button" in classes(found)
        drawn = properties(found)
        assert {name: drawn[name] for name in ("fill", "ring", "drop") if name in drawn} == colours
        assert drawn["accent"] == palette.accent  # the club colour itself as before


@pytest.mark.parametrize("header", ["light", "colour"])
def test_on_paper_the_pictures_tint_is_the_pages(header):
    """Ruling 3954c: where no share of the club colour stands out, the tint is the link's, and on
    paper the page's link is stepped for the grain; the picture takes the tint from that palette.
    Before, #00ff88 was drawn #dbede5 against the page's #e0ece7 (1,066 of 16,384 cases). Since round
    92 the tint is drawn in the club's hue instead (Ruling 4703): #a9fbc0, #e0ece7 before."""
    look = {**THUMB_BASE, "accent": "#00ff88", "background": "paper", "header": header}
    assert properties(look_thumb({**look, "buttons": "tinted"}))["fill"] == "#a9fbc0"
    light, _dark = build_palettes("#00ff88", coloured_header=header == "colour", paper=True)
    assert button_tint(light, BLACK, True)[0] == "#a9fbc0"
    # Only the tint: the picture's other colours are the plain palette's, as before.
    plain = properties(look_thumb({**look, "buttons": "filled"}))
    assert {name: value for name, value in properties(look_thumb({**look, "buttons": "tinted"})).items()
            if name != "fill"} == plain


def test_the_ready_made_pictures_are_filled():
    for preset, picture in zip(PRESETS, preset_thumbs(), strict=True):
        assert "buttons" not in preset
        assert "thumb-button" not in picture["classes"] and "--thumb-fill" not in picture["vars"]


def test_the_bar_rule_fits_the_sheets_cap():
    """The builder's Ruling 3950f: one rule in the bar's own colours, within the sheet's 3800 bytes."""
    assert rule(".thumb-button .thumb-bar") == (
        "background:var(--thumb-fill);box-shadow:inset 0 0 0 1px var(--thumb-ring,#0000),"
        "1px 1px var(--thumb-drop,#0000)")
    assert len(THUMB_SHEET.read_bytes()) <= 3800


# --- in Chromium (Rulings 3912, 3925a, 3927, 3929; plan task 6) ------------------------------------

from tests.test_organisers_pages_tidy import VISIT, in_chromium, needs_chromium, site  # noqa: E402
from tests.test_the_session_page import LONG  # noqa: E402
from theming.palette import contrast  # noqa: E402

# What a page shows of its main buttons: the session form's, the spotlight's and the bar's (the bar
# focused, as a keyboard reaches it), a secondary button put in for its line, the colours the theme
# gives and how far the page scrolls sideways.
MEASURE = r"""() => {
  const look = (el) => {
    if (!el || getComputedStyle(el).display === "none") return null;
    const s = getComputedStyle(el);
    return { bg: s.backgroundColor, color: s.color, line: s.borderTopWidth, lineColour: s.borderTopColor,
             shadow: s.boxShadow, height: el.getBoundingClientRect().height, ring: s.outlineColor,
             ringStyle: s.outlineStyle, ringWidth: s.outlineWidth, ringOffset: s.outlineOffset };
  };
  const root = getComputedStyle(document.documentElement);
  const vars = Object.fromEntries(["--btn-tint", "--btn-hover", "--btn-ink", "--card", "--bg", "--accent",
    "--on-accent", "--accent-edge", "--text"].map((name) => [name, root.getPropertyValue(name).trim()]));
  const extra = document.createElement("a");
  extra.className = "button secondary";
  extra.textContent = "Back";
  document.querySelector("main").append(extra);
  const out = { attr: document.documentElement.getAttribute("data-buttons"), vars,
                main: look(document.querySelector('main form button[type="submit"]')),
                spot: look(document.querySelector(".spotlight-card .button")), secondary: look(extra),
                sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth };
  extra.remove();
  const bar = document.querySelector(".signup-bar");
  if (look(bar)) { bar.focus(); out.bar = { ...look(bar), focused: bar.matches(":focus-visible") }; }
  const submit = document.querySelector('main form button[type="submit"]');
  if (submit) { submit.focus(); out.mainFocused = { ...look(submit), focused: submit.matches(":focus-visible") }; }
  return out;
}"""
LOOKS = {"light": {"background": "glow", "header": "colour", "dark_mode": "off"},
         "dark": {"background": "paper", "header": "light", "dark_mode": "on"}}


def hex_of(computed: str) -> str:
    """#rrggbb of an opaque rgb() Chromium reports."""
    r, g, b, *alpha = (float(part) for part in re.findall(r"[\d.]+", computed))
    assert not alpha or alpha == [1.0], computed
    return "#%02x%02x%02x" % (round(r), round(g), round(b))


def rgb(colour: str) -> str:
    r, g, b = bytes.fromhex(colour[1:])
    return f"rgb({r}, {g}, {b})"


def measure_the_styles(client) -> dict:
    """The four styles in light and dark: the session page at 390 and 1280 px and the home page
    with a spotlight at 390, all in one Chromium run; with each, the theme's palette and the
    colours button_tint computes for it."""
    # A long description puts the form below a phone's screen, so the bar shows and a keyboard
    # reaches it: round 79 hides it while the form is on screen (Ruling 3422, merged by 3953g).
    session = make_session(title="Basteln", spotlight=True, description=LONG)
    make_session(title="Tanzen", spotlight=True)
    urls = ["/", reverse("session_detail", args=[session.public_id])]
    found, sites, visits, keys = {}, {}, [], []
    for mode, look in LOOKS.items():
        for style in ("filled", *STYLES):
            set_appearance(accent="#e4572e", buttons=style, card_style="soft", **look)
            cache.clear()
            sites[(mode, style)] = site(client, urls)
            theme = current_theme()
            palette, towards = (theme.dark, WHITE) if mode == "dark" else (theme.light, BLACK)
            found[(mode, style)] = {"theme": (palette, *button_tint(palette, towards, theme.grain))}
            for url, width in ((urls[1], 390), (urls[1], 1280), (urls[0], 390)):
                visits.append({"site": f"{mode}-{style}", "url": url, "width": width, "measure": MEASURE})
                keys.append(((mode, style), "home" if url == "/" else "session", width))
    names = {f"{mode}-{style}": files for (mode, style), files in sites.items()}
    for (name, page_name, width), seen in zip(keys, in_chromium(names, visits), strict=True):
        found[name][(page_name, width)] = seen
    return found


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_the_four_styles_light_and_dark(client):
    found = measure_the_styles(client)
    for (mode, style), seen in found.items():
        palette, tint, hover, ink = seen["theme"]
        where = f"{mode}, {style}"
        for key in (("session", 390), ("session", 1280), ("home", 390)):
            page_seen = seen[key]
            assert page_seen["attr"] == (None if style == "filled" else style), (where, key)
            # The colours on the page are the ones computed (Ruling 3930), only where they are used.
            props = [page_seen["vars"][name] for name in ("--btn-tint", "--btn-hover", "--btn-ink")]
            assert props == ([tint, hover, ink] if style in ("tinted", "outlined") else ["", "", ""]), (where, key)
            for button in filter(None, (page_seen["main"], page_seen["spot"])):
                if style == "tinted":
                    assert (hex_of(button["bg"]), hex_of(button["color"]), hex_of(button["lineColour"])) == (
                        tint, ink, tint), (where, key)
                elif style == "outlined":
                    assert button["bg"] == "rgba(0, 0, 0, 0)" and hex_of(button["color"]) == ink, (where, key)
                    assert (button["line"], hex_of(button["lineColour"])) == ("2px", palette.edge), (where, key)
                elif style == "bold":
                    assert (hex_of(button["bg"]), hex_of(button["color"])) == (palette.accent, palette.on_accent)
                    assert (button["line"], hex_of(button["lineColour"])) == ("2px", palette.text), (where, key)
                    # In two columns the card's sticky button adds the card's band after the
                    # shadow, which stays first (Ruling 3452s).
                    band = f", {rgb(palette.card)} 0px 0px 0px 12px" if key == ("session", 1280) else ""
                    assert button["shadow"] == f"{rgb(palette.edge)} 3px 3px 0px 0px{band}", (where, key)
                else:  # the site's own 1.5px line, which Chromium draws 1px wide at this pixel ratio
                    assert (hex_of(button["bg"]), button["line"]) == (palette.accent, "1px"), (where, key)
            # No sideways scroll (Ruling 3912).
            assert page_seen["sideways"] == 0, (where, key)
        # The words against the fill and every surface the button sits on (Ruling 3929), the
        # outlined line at 3:1.
        if style in ("tinted", "outlined"):
            assert min(contrast(ink, colour) for colour in (tint, hover, palette.card, palette.bg)) >= 4.5, where
            assert min(contrast(tint, colour) for colour in (palette.card, palette.bg)) >= 1.1, where
        if style == "outlined":
            assert min(contrast(palette.edge, colour) for colour in (palette.card, palette.bg)) >= 3, where
        # Focused, bold's ring stands 5px out, clear of its 3px shadow; the others' 2px, as the
        # site draws it (Ruling 3954b).
        for width in (390, 1280):
            focused = seen[("session", width)]["mainFocused"]
            assert focused["focused"] and (focused["ringStyle"], focused["ringWidth"]) == ("solid", "3px"), (where, width)
            assert focused["ringOffset"] == ("5px" if style == "bold" else "2px"), (where, width)
        # The main button keeps its height: 52 px (3.25rem), the line drawn inside it.
        for width in (390, 1280):
            assert seen[("session", width)]["main"]["height"] == 52, (where, width)
        assert seen[("home", 390)]["spot"]["height"] >= 52, where
        # The bar at a phone's foot (Ruling 3925a): opaque, its ring showing on it when focused;
        # bold keeps the bar's own shadow. Wide screens have no bar.
        bar = seen[("session", 390)]["bar"]
        assert bar["focused"] and (bar["ringStyle"], bar["ringWidth"]) == ("solid", "3px"), where
        fill = hex_of(bar["bg"])  # opaque, or hex_of fails
        assert fill == {"filled": palette.accent, "tinted": tint, "outlined": palette.card,
                        "bold": palette.accent}[style], where
        ring = hex_of(bar["ring"])
        assert ring == (ink if style in ("tinted", "outlined") else palette.on_accent), where
        assert contrast(ring, fill) >= 3, (where, ring, fill)
        if style == "bold":
            assert bar["shadow"] == "rgba(0, 0, 0, 0.12) 0px -2px 12px 0px", where
        # The ring inside the bar in every style, where Filled draws it (-.35rem, which Chromium
        # snaps to whole pixels here): bold's 5px is not the bar's (Ruling 3954b).
        assert bar["ringOffset"] == found[(mode, "filled")][("session", 390)]["bar"]["ringOffset"] == "-5px", where
        assert bar["height"] >= 52, where
        assert seen[("session", 1280)].get("bar") is None, where
        # Outlined: the main line twice the secondary's (Ruling 3927); the others keep the
        # secondary as the filled page draws it.
        for width in (390, 1280):
            lines = (seen[("session", width)]["main"]["line"], seen[("session", width)]["secondary"]["line"])
            secondary = found[(mode, "filled")][("session", width)]["secondary"]["line"]
            assert lines == (("2px", "1px") if style == "outlined" else (lines[0], secondary)), (where, width)


# --- in forced colours, the phone's bar (Ruling 3954a) ----------------------------------------------

import json  # noqa: E402
import subprocess  # noqa: E402

# The suite's visit, each page in forced colours as a Windows contrast theme draws it, in the
# system's light or dark colours.
NEW_PAGE = "const page = await context.newPage();"
FORCED_VISIT = VISIT.replace(
    NEW_PAGE, NEW_PAGE + ' await page.emulateMedia({ forcedColors: "active", colorScheme: visit.scheme });')
# The bar as Chromium draws it, and what ButtonText and ButtonFace are in this theme.
BAR_FORCED = r"""() => {
  const bar = document.querySelector(".signup-bar");
  const s = getComputedStyle(bar);
  const probe = document.createElement("span");
  probe.style.cssText = "color: ButtonText; background: ButtonFace; forced-color-adjust: none";
  document.body.append(probe);
  const system = getComputedStyle(probe);
  const out = { forced: matchMedia("(forced-colors: active)").matches, shown: s.display !== "none",
                color: s.color, bg: s.backgroundColor, line: s.borderTopWidth, lineColour: s.borderTopColor,
                buttonText: system.color, buttonFace: system.backgroundColor };
  probe.remove();
  return out;
}"""


@needs_chromium
@pytest.mark.django_db
def test_in_forced_colours_the_bar_is_the_systems_button_in_every_style(client):
    """Ruling 3954a: at 390 px, in the system's light and dark colours, the bar's words and fill are
    ButtonText on ButtonFace in all four styles, as Filled shows them; before, tinted and outlined
    turned its words to the link colour."""
    session = make_session(title="Basteln", description=LONG)  # the form below the screen: the bar shows
    url = reverse("session_detail", args=[session.public_id])
    assert VISIT.count(NEW_PAGE) == FORCED_VISIT.count("forcedColors") == 1
    sites, visits = {}, []
    for mode, look in LOOKS.items():
        for style in ("filled", *STYLES):
            set_appearance(accent="#e4572e", buttons=style, card_style="soft", **look)
            cache.clear()
            sites[f"{mode}-{style}"] = site(client, [url])
            visits.append({"site": f"{mode}-{style}", "url": url, "width": 390, "scheme": mode, "measure": BAR_FORCED})
    out = subprocess.run(["node", "-e", FORCED_VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    seen = dict(zip(sites, json.loads(out.stdout), strict=True))
    for mode in LOOKS:
        filled = seen[f"{mode}-filled"]
        assert filled["forced"] and filled["shown"], mode
        assert (filled["color"], filled["bg"]) == (filled["buttonText"], filled["buttonFace"]), mode
        for style in STYLES:
            bar = seen[f"{mode}-{style}"]
            assert bar["forced"] and bar["shown"], (mode, style)
            assert (bar["color"], bar["bg"]) == (filled["color"], filled["bg"]), (mode, style, bar)
            assert (bar["line"], bar["lineColour"]) == ("2px", filled["buttonText"]), (mode, style)
