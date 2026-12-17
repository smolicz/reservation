"""Round 23: a quiet pattern in the header band of the members' pages (§8.2–§8.7)."""
import importlib
import re
from io import StringIO
from pathlib import Path

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone, translation

from signups import messages
from tests.factories import make_session
from tests.test_email_html import fixed_signup
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook
from theming.theme import current_theme, theme_from

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
KINDS = ("dots", "waves", "confetti")
# Ruling 262: on a phone a long club name reaches the pattern; the help says what happens.
HELP = ("A quiet pattern at the end of the header band, in a tone of its own colour. "
        "It fades out towards the club name.")
OLD = {"accent": "#1f6f5c", "background": "plain", "font": "standard", "corners": "soft",
       "header": "light", "pattern": "waves", "layout": "list", "dark_mode": "auto",
       "second_colour": "", "heading_font": "same", "text_size": "standard", "card_style": "soft", "motion": "none",
       "edge": "straight", "buttons": "filled", "heading_style": "standard"}


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


def header_tag(html):
    return re.search(r"<header [^>]*>", html).group(0)


def pattern_block():
    css = SITE_CSS.read_text(encoding="utf-8")
    return css.split("/* ---- Header pattern ---- */", 1)[1].split("/* ---- Print ---- */", 1)[0]


# --- model, migration, look -------------------------------------------------

def test_the_field_offers_three_patterns_and_defaults_to_none():
    field = Appearance._meta.get_field("pattern")
    assert field.default == "none" and Appearance.load().pattern == "none"
    assert Appearance.Pattern.values == ["none", "dots", "waves", "confetti"]
    with translation.override("en"):
        assert [str(label) for label in Appearance.Pattern.labels] == [
            "No pattern", "Dots", "Waves", "Confetti",
        ]
        assert str(field.verbose_name) == "Pattern"
        assert str(field.help_text) == HELP


def test_earlier_looks_keep_any_pattern_value():
    field = EarlierLook._meta.get_field("pattern")
    assert field.default == "none" and not field.choices and field.max_length == 10


def test_the_migration_only_adds_the_two_fields():
    migration = importlib.import_module("theming.migrations.0007_pattern").Migration
    assert migration.dependencies == [("theming", "0006_earlierlook")]
    assert [(op.__class__.__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "appearance", "pattern"), ("AddField", "earlierlook", "pattern"),
    ]


def test_the_new_help_text_has_its_own_migration():
    """Ruling 262: a help-text change only, so round 25's layout migration becomes 0009."""
    migration = importlib.import_module("theming.migrations.0008_alter_appearance_pattern").Migration
    assert migration.dependencies == [("theming", "0007_pattern")]
    [operation] = migration.operations
    assert (operation.__class__.__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "pattern",
    )
    assert operation.field.help_text == HELP
    assert operation.field.default == "none" and operation.field.max_length == 10


def test_the_models_need_no_further_migration():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_the_pattern_is_part_of_the_look_after_the_header():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 25 added the layout, round 27 the second colour, round 28 the heading font, round 30 the text size, round 61 the edge, round 84 the buttons, round 88 the headings' style


def test_an_earlier_look_keeps_its_pattern():
    now = timezone.now()
    record_earlier_look(OLD, {**OLD, "pattern": "dots"}, now)
    assert EarlierLook.objects.get().pattern == "waves"
    # A change of pattern alone makes the old look an entry of its own.
    record_earlier_look({**OLD, "pattern": "dots"}, OLD, now)
    assert list(EarlierLook.objects.values_list("pattern", flat=True)) == ["dots"]


# --- theme -----------------------------------------------------------------

def test_the_css_carries_the_pattern_tone_for_both_schemes():
    set_appearance(pattern="dots", header="colour")
    theme = current_theme()
    light_block, dark_block = str(theme.css).split("@media", 1)
    assert f"--pattern:{theme.light.pattern};" in light_block
    assert f"--pattern:{theme.dark.pattern};" in dark_block
    for mode, palette in (("light", theme.light), ("dark", theme.dark)):
        assert f"--pattern:{palette.pattern};" in str(theme.css_for_mode(mode))


def test_the_css_carries_the_tone_even_without_a_pattern():
    theme = current_theme()
    assert theme.pattern == "none"
    assert f"--pattern:{theme.light.pattern};" in str(theme.css)


@pytest.mark.parametrize("stored,expected", [
    ("none", "none"), ("dots", "dots"), ("waves", "waves"), ("confetti", "confetti"),
    ("stripes", "none"), ("", "none"), ('" onload="', "none"),
])
def test_the_theme_takes_only_a_known_pattern(stored, expected):
    Appearance.load()
    Appearance.objects.update(pattern=stored)  # written outside the form
    assert theme_from(Appearance.objects.get()).pattern == expected


# --- the page --------------------------------------------------------------

def pages():
    session = make_session()
    return [reverse("home"), reverse("session_detail", args=[session.public_id]), "/nope/"]


def test_the_band_carries_no_pattern_class_by_default(client):
    for page in pages():
        html = client.get(page, **EN).content.decode()
        assert "site-header-pattern" not in html, page


@pytest.mark.parametrize("kind", KINDS)
def test_the_band_carries_the_chosen_pattern(client, kind):
    urls = pages()
    set_appearance(pattern=kind)
    for page in urls:
        html = client.get(page, **EN).content.decode()
        assert header_tag(html).startswith(f'<header class="site-header site-header-pattern-{kind}"'), page


def test_both_header_styles_carry_the_pattern(client):
    set_appearance(pattern="confetti", header="colour")
    html = client.get(reverse("home"), **EN).content.decode()
    assert header_tag(html) == (  # with the wide column since round 79 (Ruling 3424)
        '<header class="site-header site-header-colour site-header-pattern-confetti" style="--col:64rem">'
    )


def test_an_unknown_stored_pattern_adds_no_class(client):
    Appearance.load()
    Appearance.objects.update(pattern='"><script>')
    cache.clear()
    html = client.get(reverse("home"), **EN).content.decode()
    assert "site-header-pattern" not in html and "<script>" not in html


def test_an_always_light_club_carries_its_light_tone(client):
    set_appearance(pattern="waves", dark_mode="off")
    html = client.get(reverse("home"), **EN).content.decode()
    assert str(current_theme().css_for_mode("light", only=True)) in html
    assert f"--pattern:{current_theme().light.pattern};" in html


# --- the style sheet -------------------------------------------------------

def test_the_pattern_block_comes_before_the_print_section():
    css = SITE_CSS.read_text(encoding="utf-8")
    assert css.count("/* ---- Header pattern ---- */") == 1
    assert css.index("/* ---- Header pattern ---- */") < css.index("/* ---- Print ---- */")


def test_the_pattern_is_drawn_only_where_masks_work():
    block = pattern_block()
    supports = "@supports ((mask-image: url(x)) or (-webkit-mask-image: url(x))) {"
    assert block.count("@supports") == 1 and supports in block
    inside = block.split(supports, 1)[1]
    # Nothing outside @supports draws: a browser without masks keeps the plain band.
    assert "background" not in block.split(supports, 1)[0]
    assert "background: var(--pattern)" in inside
    assert "content: \"\"" in inside


def test_the_pattern_sits_in_an_end_strip_and_fades_towards_the_name():
    block = pattern_block()
    assert "position: relative; isolation: isolate" in block
    assert re.search(r"\.brand \{ position: relative; \}", block)
    # On the physical right, as the fade is drawn "to right" (Ruling 263).
    assert "position: absolute; inset-block: 0; right: 0; width: min(45%, 28rem)" in block
    assert "inset-inline" not in block
    fade = "linear-gradient(to right, transparent 0, #000 60%)"
    for kind in KINDS:
        rule = re.search(r"\.site-header-pattern-" + kind + r"::before \{([^{}]*)\}", block).group(1)
        tile = f'url("../theming/patterns/{kind}.svg")'
        assert f"-webkit-mask-image: {tile}, {fade};" in rule
        assert f"mask-image: {tile}, {fade};" in rule
        assert rule.index("-webkit-mask-image") < rule.index(" mask-image")
        assert (ROOT / f"theming/static/theming/patterns/{kind}.svg").is_file()


def test_both_mask_forms_with_the_standard_one_last():
    block = pattern_block()
    for prefixed, standard in (
        ("-webkit-mask-composite: source-in;", "mask-composite: intersect;"),
        ("-webkit-mask-repeat: repeat, no-repeat;", "mask-repeat: repeat, no-repeat;"),
    ):
        assert prefixed in block
        assert block.index(prefixed) < block.index(" " + standard)


def test_no_pattern_in_print_or_forced_colours():
    block = pattern_block()
    rule = "@media (forced-colors: active), print {\n  .site-header::before { content: none; display: none; }\n}"
    assert rule in block
    assert block.index("@supports") < block.index(rule)


def test_the_pattern_does_not_move():
    block = pattern_block()
    assert "animation" not in block and "transition" not in block


def test_the_style_sheet_lists_the_pattern_variable():
    head = SITE_CSS.read_text(encoding="utf-8").split("*/", 1)[0]
    assert "--pattern" in head


# --- elsewhere: unchanged --------------------------------------------------

def test_emails_posters_and_the_organiser_area_carry_no_pattern(admin_client):
    set_appearance(pattern="dots", header="colour")
    message = messages.build_message(messages.CONFIRM, fixed_signup())
    for part in (message.html, message.body):
        assert "pattern" not in part and "site-header" not in part
    session = make_session()
    poster = admin_client.get(reverse("admin:signups_session_poster", args=[session.pk]), **EN)
    assert poster.status_code == 200
    assert "site-header" not in poster.content.decode()
    assert "patterns/" not in poster.content.decode()
    index = admin_client.get("/admin/", **EN).content.decode()
    assert "site-header" not in index and "patterns/" not in index
    assert "--pattern" not in str(current_theme().admin_css)


def test_the_500_page_defines_the_default_tone():
    from theming.palette import build_palettes
    from theming.theme import DEFAULT_ACCENT

    source = (ROOT / "signups/templates/500.html").read_text(encoding="utf-8")
    assert f"--pattern:{build_palettes(DEFAULT_ACCENT)[0].pattern};" in source
