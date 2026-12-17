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
# The default look, fifteen values (Ruling 3926).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled"}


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
    block = source[source.index("class ButtonStyle"):source.index("class Layout")]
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
    assert len(LOOK) == 15 and LOOK[-1] == "buttons"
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
    assert fields.index("month_overview") == fields.index("buttons") + 1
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
    assert 'data-edge="straight" data-buttons="tinted">' in own
    assert 'data-edge="straight" data-buttons="bold">' in earlier


# --- the look code, version 3 (Ruling 3926; plan task 2) ----------------------------------------

from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, round 61's and this round's.
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
LOOK3 = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
BOLD = {**DEFAULT, "card_style": "bold", "buttons": "bold"}
BOLD_CODE = "look3/1f6f5c/-/plain/standard/same/soft/bold/none/light/none/list/standard/auto/straight/bold"


def test_codes_are_written_as_look3_with_the_buttons_last():
    assert look_code(DEFAULT) == LOOK3
    assert look_code(BOLD) == BOLD_CODE
    for style in ("filled", *STYLES):
        assert look_code({**DEFAULT, "buttons": style}).endswith(f"/auto/straight/{style}")


def test_an_unknown_style_has_no_code():
    assert look_code({**DEFAULT, "buttons": "glossy"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, BOLD, {**DEFAULT, "buttons": "tinted"},
                                  {**DEFAULT, "header": "colour", "edge": "wave", "buttons": "outlined"}])
def test_look3_round_trips(look):
    assert read_look_code(look_code(look)) == look


def test_a_look2_code_is_read_with_filled_buttons():
    assert read_look_code(LOOK2) == DEFAULT
    assert read_look_code(f"«{LOOK2.upper()}».") == DEFAULT
    assert list(read_look_code(LOOK2)) == list(LOOK)
    wavy = LOOK2.replace("/light/", "/colour/").replace("/straight", "/wave")
    assert read_look_code(wavy) == {**DEFAULT, "header": "colour", "edge": "wave"}
    assert look_code(read_look_code(LOOK2)) == LOOK3  # written again as look3


def test_a_look1_code_is_read_straight_and_filled():
    assert read_look_code(LOOK1) == DEFAULT
    assert look_code(read_look_code(LOOK1)) == LOOK3


@pytest.mark.parametrize("text", [
    LOOK1 + "/straight",  # look1 with fourteen values
    LOOK1.rsplit("/", 1)[0],  # look1 with twelve
    LOOK2 + "/filled",  # look2 with fifteen
    LOOK2.rsplit("/", 1)[0],  # look2 with thirteen
    LOOK3.rsplit("/", 1)[0],  # look3 with fourteen
    LOOK3 + "/bold",  # look3 with sixteen
    LOOK3.replace("look3/", "look4/"),  # a later version's
    LOOK2.replace("look2/", "look4/"),
    LOOK3.replace("/filled", "/glossy"),
    LOOK3.replace("/filled", "/"),
    LOOK3.replace("look3/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


def test_the_count_message_names_all_three_versions():
    with pytest.raises(ValueError, match="fifteen values, or fewer after look1/ and look2/"):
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
    """look-code.js as look_code.py (Ruling 3926), within its new cap."""
    script = ROOT / "theming/static/theming/look-code.js"
    text = script.read_text(encoding="utf-8")
    assert '"look3/" + names' in text and '"look2/"' not in text
    assert script.stat().st_size <= 3900  # Ruling 3926 raised the cap (3800 before)


# --- the colours (Rulings 3904, 3905, 3922, 3928-3930; plan task 3) ----------------------------

from theming.palette import (  # noqa: E402
    BLACK, PAPER_ALPHA, WHITE, _box, build_palettes, button_surfaces, button_tint, contrast, mix,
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
TABLE = {
    "#f5c400": (("#fbeaa3", "#7c6400"), ("#313221", "#f5c400")),
    "#808080": (("#e8e8e8", "#616161"), ("#262c2f", "#9b9b9b")),
    "#1f6f5c": (("#e0ebe8", "#1e6b58"), ("#212d2f", "#74a599")),
    "#e4572e": (("#fbe4de", "#a94022"), ("#2f2827", "#e97856")),
    "#ffffff": (("#e8e8e8", "#606060"), ("#32383b", "#ffffff")),  # light: 16 % of the link colour
}


@pytest.mark.parametrize("accent", TABLE)
def test_the_builder_checks_numbers(accent):
    for (palette, towards), (tint, ink) in zip(palettes(accent, "plain"), TABLE[accent]):
        assert button_tint(palette, towards)[::2] == (tint, ink)


def test_the_tint_is_the_club_colours_share_and_the_hover_eight_more():
    (light, black), (dark, white) = palettes("#f5c400", "plain")
    tint, hover, _ink = button_tint(light, black)
    assert (tint, hover) == (mix(light.accent, light.card, .36), mix(light.accent, light.card, .44))
    tint, hover, _ink = button_tint(dark, white)
    assert (tint, hover) == (mix(dark.accent, dark.card, .10), mix(dark.accent, dark.card, .18))


def test_white_falls_back_to_its_link_colour():
    """Ruling 3930: no share of white stands out from a white card; its readable link does."""
    (light, black), _dark = palettes("#ffffff", "plain")
    tint, hover, _ink = button_tint(light, black)
    assert (tint, hover) == (mix(light.link, light.card, .16), mix(light.link, light.card, .24))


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
    assert line_of(source, "<html lang=") == OLD_HTML.replace(">\n", attribute + ">\n")
    assert line_of(source, "{% block scripts %}") == OLD_HEAD.replace("{% block motion %}", link + "{% block motion %}")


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
    assert sheets == ["site", "cards", "spotlight", "month", "welcome", "edge", "buttons", "motion"]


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
HOVER = ':is(main button[type="submit"]:hover, .button:hover, .spotlight-card:hover .button):not(.secondary, .danger'


def declared(selector, context=("@media screen",)):
    found = [dict(declarations) for at, chosen, declarations in rules(sheet())
             if chosen == selector and at == tuple(context)]
    assert len(found) == 1, (selector, context, found)
    return found[0]


def test_the_sheet_stays_within_its_cap():
    assert 0 < BUTTONS_CSS.stat().st_size <= 2400


def test_every_rule_is_on_screen_but_the_forced_colours_one():
    """Ruling 3924: print as today; Ruling 1746: no gate on forced-colors: none."""
    found = rules(sheet())
    assert found
    for context, selector, _declarations in found:
        if context == ("@media (forced-colors: active)",):
            assert selector == f"[data-buttons] {MAIN}"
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
    assert declared(f'[data-buttons="bold"] {MAIN}') == {
        "border": "2px solid var(--text)", "box-shadow": "3px 3px 0 var(--accent-edge)"}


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


def test_the_bold_press_shrinks_the_shadow():
    """Ruling 3925a: site.css keeps the 1px press; the bold shadow follows it down."""
    selector = '[data-buttons="bold"] :is(main button[type="submit"], .button):not(.secondary, .danger, .signup-bar):active'
    assert declared(selector) == {"box-shadow": "1px 1px 0 var(--accent-edge)"}


def test_the_phone_bar_stays_a_bar():
    """Ruling 3925a: the outlined bar opaque, the bold bar its own shadow, the ring of a tinted
    or outlined bar in the words' colour (--on-accent would vanish on a pale fill)."""
    assert declared('[data-buttons="outlined"] .button.signup-bar:not(.secondary, .danger)') == {
        "background": "var(--card)"}
    assert declared('[data-buttons="bold"] .button.signup-bar:not(.secondary, .danger)') == {
        "box-shadow": "0 -2px 12px rgb(0 0 0 / .12)"}
    assert (ROOT / "signups/static/signups/signup-bar.css").read_text().count("box-shadow: 0 -2px 12px rgb(0 0 0 / .12)") == 1
    assert declared(':is([data-buttons="tinted"], [data-buttons="outlined"]) .signup-bar:focus-visible') == {
        "outline-color": "var(--btn-ink)"}


def test_forced_colours_draw_the_systems_button_with_a_line():
    """Ruling 3908 as 3925a words it: the browser's colours, a 2px line, no shadow."""
    assert declared(f"[data-buttons] {MAIN}", ("@media (forced-colors: active)",)) == {
        "border": "2px solid ButtonText", "box-shadow": "none"}


def test_the_sheets_selectors_outweigh_the_pages_own():
    """Ruling 3925: (0,3,2) for the main buttons beats .signup-bar and .spotlight .button; the
    bar's own rules (0,4,0) beat that."""
    def specificity(selector):
        # Enough for this sheet: :is()/:not() count their most specific argument.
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

    assert specificity(f'[data-buttons="tinted"] {MAIN}') == (0, 3, 2)
    assert specificity('[data-buttons="outlined"] .button.signup-bar:not(.secondary, .danger)') == (0, 4, 0)
    assert specificity(".spotlight .button") == (0, 2, 0) and specificity(".signup-bar") == (0, 1, 0)


@pytest.mark.django_db
def test_the_main_buttons_are_the_ones_the_sheet_names(client):
    """Ruling 3925: every main button the families' templates draw is a .button or a submit
    button inside main without .secondary or .danger; the language switch is outside main."""
    templates = ROOT / "signups/templates"
    primary = {
        "signups/confirm_result.html": ['<a class="button" href="{% url \'session_calendar\'', '<a class="button" href="{{ manage_path }}">'],
        "signups/csrf_failure.html": ['<a class="button" href="{{ reopen_url }}">'],
        "404.html": ['<a class="button" href="{% url \'home\' %}">'],
        "signups/_spotlight.html": ['<span class="button" aria-hidden="true">'],
        "signups/session_detail.html": ['<a class="button signup-bar" href="#signup">', '<button type="submit"{% if preview_mode %}'],
        "signups/my_signups.html": ['<button type="submit">'],
        "signups/manage.html": ['<button type="submit" name="action" value="rejoin">'],
    }
    for name, tags in primary.items():
        text = (templates / name).read_text(encoding="utf-8")
        for tag in tags:
            assert tag in text, (name, tag)
    assert '<a class="button" href="{% url \'home\' %}">' in (ROOT / "theming/templates/theming/look_ended.html").read_text()
    base = BASE_HTML.read_text(encoding="utf-8")
    assert base.index('<button type="submit" name="language"') > base.index("</main>")
