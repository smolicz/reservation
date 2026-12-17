"""Round 42: motion when scrolling (Rulings 583-596; §4, Rulings 641-654, binds)."""
import importlib
import re
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook, SavedStyle
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
HELP = "How the sessions appear as families scroll. Phones and computers set to reduce motion never move."
# The look as test_card_style keeps it, with this round's field.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


# --- the field (Rulings 583, 644) --------------------------------------------------------------

def test_the_field_offers_no_motion_fade_and_rise_none_first():
    field = Appearance._meta.get_field("motion")
    assert (field.max_length, field.default) == (10, "none")
    assert Appearance.Motion.values == ["none", "fade", "rise"]
    assert [value for value, _label in field.choices] == ["none", "fade", "rise"]
    with translation.override("en"):
        assert str(field.verbose_name) == "Motion when scrolling"
        assert str(field.help_text) == HELP
        # Ruling 644: "No motion", never a project msgid "None" (the admin's own "-").
        assert [str(label) for label in Appearance.Motion.labels] == ["No motion", "Fade in", "Rise"]
    assert Appearance.load().motion == "none"


def test_the_choices_carry_notes_for_translators():
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class Motion("):source.index("class Header(")]
    assert block.count("# Translators:") == 2
    assert block.index("# Translators:") < block.index('FADE = "fade"')
    assert block.rindex("# Translators:") < block.index('RISE = "rise"')


def test_the_field_follows_the_card_style_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("motion") == names.index("card_style") + 1


@pytest.mark.parametrize("model", [EarlierLook, SavedStyle])
def test_earlier_looks_and_saved_styles_have_the_field_without_choices(model):
    # Ruling 584: like their other fields, so a value a later version drops still loads.
    field = model._meta.get_field("motion")
    assert (field.max_length, field.default) == (10, "none") and not field.choices


def test_new_entries_have_no_motion_unless_told():
    assert EarlierLook.objects.create(used_until=timezone.now()).motion == "none"
    assert SavedStyle.objects.create(name="Summer").motion == "none"
    assert SavedStyle.objects.create(name="Lively", motion="rise").motion == "rise"


# --- the migration (Ruling 654) ----------------------------------------------------------------

def test_the_migration_adds_the_field_to_the_three_models_and_nothing_else():
    migration = importlib.import_module("theming.migrations.0019_motion").Migration
    assert migration.dependencies == [("theming", "0018_card_style")]
    assert [(type(op).__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "appearance", "motion"),
        ("AddField", "earlierlook", "motion"),
        ("AddField", "savedstyle", "motion"),
    ]
    assert all((op.field.default, op.field.max_length) == ("none", 10) for op in migration.operations)
    appearance = migration.operations[0].field
    assert appearance.choices == [("none", "No motion"), ("fade", "Fade in"), ("rise", "Rise")]
    assert (appearance.verbose_name, appearance.help_text) == ("Motion when scrolling", HELP)
    assert not any(op.field.choices for op in migration.operations[1:])


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_no_motion():
    """The real migration, backwards and forwards: the appearance, an old earlier look and an
    old saved style all come back without motion."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0018_card_style")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, card_style="bold")
        old.get_model("theming", "EarlierLook").objects.create(card_style="bold", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Old", name_key="old", card_style="bold")
        migrate([("theming", "0019_motion")])
        for model in (Appearance, EarlierLook, SavedStyle):
            assert list(model.objects.values_list("card_style", "motion")) == [("bold", "none")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the look (Ruling 584) ---------------------------------------------------------------------

def test_the_motion_is_part_of_the_look_right_after_the_card_style():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 61 added the edge, round 84 the buttons, round 88 the headings' style
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_an_earlier_look_keeps_its_motion():
    now = timezone.now()
    record_earlier_look({**BASE, "motion": "rise"}, BASE, now)
    assert list(EarlierLook.objects.values_list("motion", flat=True)) == ["rise"]
    # Back to rise: the still look is kept, the rising entry is current and dropped.
    record_earlier_look(BASE, {**BASE, "motion": "rise"}, now)
    assert list(EarlierLook.objects.values_list("motion", flat=True)) == ["none"]


def test_a_change_of_motion_alone_is_a_change_of_look():
    from theming.admin import _look_changed

    assert _look_changed(BASE, {**BASE, "motion": "fade"})
    assert not _look_changed(BASE, dict(BASE))


# --- the theme carries it (Ruling 641) ---------------------------------------------------------

def test_the_theme_carries_the_motion_none_by_default():
    assert Theme.__dataclass_fields__["motion"].default == "none"
    assert current_theme().motion == "none"
    set_appearance(motion="rise")
    assert current_theme().motion == "rise"


@pytest.mark.parametrize("stored, motion", [
    ("none", "none"), ("fade", "fade"), ("rise", "rise"), ("slide", "none"), ("", "none"),
    ("RISE", "none"), (None, "none"),
])
def test_an_unknown_value_is_no_motion(stored, motion):
    # Only a known value: it becomes an attribute on every page.
    assert theme_from(Appearance(motion=stored)).motion == motion


# --- the editor saves it (Rulings 583, 584; 654a) ----------------------------------------------

def test_the_select_follows_the_card_style_in_shapes_and_header(admin_client):
    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    # Round 61 added the edge after the pattern (Ruling 1701), round 84 the buttons after the cards (Ruling 3931).
    assert sections["Shapes and header"] == ["corners", "card_style", "buttons", "motion", "celebrate", "header",
                                             "pattern", "edge"]  # round 72 (Ruling 2827)
    html = response.content.decode()
    # Each name once: the cards' radios share theirs (round 94, Ruling 4932).
    names = list(dict.fromkeys(re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)))
    assert names[names.index("card_style"):names.index("card_style") + 4] == ["card_style", "buttons", "motion",
                                                                              "celebrate"]
    # A plain select still: the motion is no card (Ruling 4901 names the nine).
    select = re.search(r'<select name="motion"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("none", "No motion"), ("fade", "Fade in"), ("rise", "Rise")]
    assert '<option value="none" selected>' in select
    assert HELP in html
    # The radios between the cards and the header are the cards' and the buttons' (Ruling 4934).
    between = html.split('name="card_style"', 1)[1].split('name="header"', 1)[0]
    assert set(re.findall(r'type="radio" name="(\w+)"', between)) == {"card_style", "buttons"}


@pytest.mark.parametrize("motion", ["fade", "rise", "none"])
def test_the_editor_saves_the_motion(admin_client, motion):
    set_appearance(motion="rise" if motion == "none" else "none")
    response = admin_client.post(CHANGE_URL, form_data(motion=motion), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().motion == motion


def test_an_unknown_motion_is_refused(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(motion="slide"), **EN)
    assert response.status_code == 200
    assert Appearance.objects.get().motion == "none"


def test_a_change_of_motion_keeps_the_old_look_and_a_style_keeps_it(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(motion="rise", save_style_as="Lively"), **EN)
    assert response.status_code == 302
    assert list(EarlierLook.objects.values_list("motion", flat=True)) == ["none"]
    assert SavedStyle.objects.get().motion == "rise"


def test_saved_styles_and_earlier_looks_carry_it_and_ready_made_styles_do_not(admin_client):
    """Ruling 584: one click brings a style's or an earlier look's motion back; a ready-made
    style leaves the club's choice alone, so its button has no such attribute."""
    from tests.test_earlier_looks import row_buttons
    from tests.test_own_styles import make_styles, style_row

    set_appearance(motion="fade")
    make_styles("Lively", motion="rise")
    EarlierLook.objects.create(**{**BASE, "motion": "none"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    (style,) = style_row(html)
    (earlier,) = row_buttons(html)
    assert 'data-card_style="soft" data-motion="rise" data-header="light"' in style
    assert 'data-card_style="soft" data-motion="none" data-header="light"' in earlier
    ready_made = html[html.index('id="appearance-presets"'):html.index('<h3 id="appearance-styles-heading">')]
    assert ready_made.count('class="appearance-preset"') == 9
    assert "data-motion" not in ready_made


# --- the pages: with no motion, byte for byte as before (Rulings 585, 593) ---------------------

from dataclasses import replace  # noqa: E402
from hashlib import sha256  # noqa: E402

from django.contrib.staticfiles import finders  # noqa: E402
from django.template.loader import get_template  # noqa: E402
from django.templatetags.static import static  # noqa: E402

from tests.factories import make_session  # noqa: E402
from tests.test_card_style import (  # noqa: E402
    CSS_BEFORE, LOOKS, PAGES_BEFORE, a_fixed_programme, all_css, before_round_74, before_round_79, before_round_80,
    before_round_81, before_round_90, before_round_91, masked, rules, session_page_before_round_74,
)
from tests.test_club_notice import member_pages  # noqa: E402

PREVIEW = "/admin/theming/appearance/preview/"
LINK = f'<link rel="stylesheet" href="{static("signups/motion.css")}">'
# sha256 of each page as served before this round, with test_card_style's VARYING blanked:
# round 41's three and, taken at round 41's last commit, three more.
PAGES_NONE = {
    **PAGES_BEFORE,
    # Re-taken after rounds 43 and 44 changed these pages (and Ruling 656 the always-dark preview),
    # each checked by a diff against the page without round 42. Re-taken for Ruling 1222 (round
    # 56): a diff against the page before the round shows only the footer's new «My sign-ups» link.
    ("session", "cards", "auto"): "4982602e18cda7497696ecbf3e72c88b7c5a85a7e369249284fa3d352382eef6",
    # The two previews re-taken for round 65 (Rulings 2123, 2127): a diff against each page before
    # the round shows only pick.css and pick.js after site.css, and the data-pick and
    # data-pick-label of the body, the header, the club name, the welcome card, the headings and
    # the session rows. The real pages above are unchanged.
    # Re-taken for round 65's review (Rulings 2161, 2163): a diff against each page before shows
    # only the marks on the notice band, the spotlight's heading and the spotlight's card.
    ("preview", "list", "auto"): "e13255d14f5c26d068f3c40fa7854b4db8aa9689f99cb95465c615da6e26e610",
    ("preview", "cards", "on"): "9f27ba3e2721a6a3a296938a2da5e6fed6c6320d446e9bfc60b00d3f654ba562",
}


def link_tag(name):
    return f'<link rel="stylesheet" href="{static(f"signups/{name}")}">'


def fixed_page(client, admin_client, page, layout, dark_mode, motion):
    """One of PAGES_NONE's pages from a_fixed_programme(), with this motion saved."""
    set_appearance(club_name="Spielgruppe", welcome_text="Willkommen!", notice_text="Sommerpause",
                   layout=layout, dark_mode=dark_mode, motion=motion)
    if page == "preview":
        response = admin_client.get(PREVIEW, {"mode": "light"}, **EN)
    else:
        response = client.get("/" if page == "home" else "/s/cardstyle01/", **EN)
    assert response.status_code == 200
    return masked(response.content.decode())


def with_attribute(html, motion):
    """``html`` with data-motion last on <html> (Ruling 643)."""
    tag = re.search(r"<html[^>]*>", html).group(0)
    return html.replace(tag, f'{tag[:-1]} data-motion="{motion}">', 1)


@pytest.mark.parametrize("stored", ["none", "slide"])
@pytest.mark.parametrize("page, layout, dark_mode", list(PAGES_NONE))
def test_no_motion_renders_the_pages_byte_for_byte_as_before(client, admin_client, settings, page, layout,
                                                              dark_mode, stored):
    settings.TIME_ZONE = "Europe/Zurich"
    a_fixed_programme()
    html = fixed_page(client, admin_client, page, layout, dark_mode, stored)
    html = before_round_91(html)  # Rulings 4601, 4631
    html = before_round_90(html, session_page=page == "session")  # Rulings 4501, 4521, 4528
    if page != "session":
        html = before_round_74(html)  # Rulings 2915, 2930
    else:
        html = session_page_before_round_74(html)  # Ruling 2952f
    html = before_round_80(html)  # Ruling 3521
    html = before_round_81(html, session_page=page == "session")  # Rulings 3605, 3654c
    html = before_round_79(html)  # Rulings 3421, 3422, 3424
    assert sha256(html.encode()).hexdigest() == PAGES_NONE[(page, layout, dark_mode)]
    assert "data-motion" not in html and "motion.css" not in html


@pytest.mark.parametrize("motion", ["fade", "rise"])
@pytest.mark.parametrize("page, layout, dark_mode", [key for key in PAGES_NONE if key[0] != "preview"])
def test_fade_and_rise_add_exactly_the_attribute_and_the_link(client, admin_client, settings, page, layout,
                                                              dark_mode, motion):
    """Ruling 642: the link is the last thing in the head, after site.css and the cards' and the
    spotlight's sheets; Ruling 643: the attribute comes after data-mode."""
    settings.TIME_ZONE = "Europe/Zurich"
    a_fixed_programme()
    still = fixed_page(client, admin_client, page, layout, dark_mode, "none")
    moving = fixed_page(client, admin_client, page, layout, dark_mode, motion)
    assert moving == with_attribute(still, motion).replace("\n</head>", f"{LINK}\n</head>", 1)
    head = moving.split("</head>", 1)[0]
    assert head.count(LINK) == 1 and moving.count("motion.css") == 1
    for sheet in ("site.css", "cards.css", "spotlight.css"):
        if link_tag(sheet) in head:
            assert head.index(link_tag(sheet)) < head.index(LINK), sheet
    assert ("cards.css" in head) == (page == "home" and layout == "cards")
    assert ("spotlight.css" in head) == (page == "home")
    if dark_mode == "on":
        assert '<html lang="en" data-mode="dark" data-motion="' in moving
    elif dark_mode == "auto":
        assert f'<html lang="en" data-motion="{motion}">' in moving


@pytest.mark.parametrize("motion", ["fade", "rise"])
def test_the_theme_css_is_the_same_whatever_the_motion(motion):
    for name, look in LOOKS.items():
        assert sha256(all_css({**look, "motion": motion}).encode()).hexdigest() == CSS_BEFORE[name], name


# --- the other pages: the attribute, never the sheet (Rulings 585, 642, 646, 647) --------------

def test_every_other_members_page_has_the_attribute_and_no_sheet(client):
    set_appearance(motion="rise")
    pages = member_pages(client)
    for name, html in pages.items():
        assert re.search(r'<html lang="en"[^>]* data-motion="rise">', html), name
        assert html.count("data-motion") == 1, name
        if name not in ("home", "session"):
            assert "motion.css" not in html, name
    assert LINK in pages["home"] and LINK in pages["session"]


def test_without_motion_no_page_has_either(client):
    for name, html in member_pages(client).items():
        assert "data-motion" not in html and "motion.css" not in html, name


@pytest.mark.parametrize("page", ["home", "session"])
@pytest.mark.parametrize("motion", ["fade", "rise"])
def test_a_preview_has_the_attribute_but_never_the_sheet(admin_client, page, motion):
    """Ruling 646: an inert preview never scrolls, so rows below its fold would stay faint."""
    make_session(title="Gym", spotlight=True)
    make_session(title="Swim")
    set_appearance(motion=motion)
    html = admin_client.get(PREVIEW, {"mode": "dark", "page": page}, **EN).content.decode()
    assert f'<html lang="en" data-mode="dark" data-motion="{motion}">' in html
    assert "motion.css" not in html


def test_the_500_page_never_has_it():
    set_appearance(motion="rise")
    with translation.override("en"):
        html = get_template("500.html").render()
    assert "motion" not in html


def test_the_programme_and_the_poster_never_have_it(admin_client):
    session = make_session()
    set_appearance(motion="rise")
    for path in ("/admin/signups/session/programme/", f"/admin/signups/session/{session.pk}/poster/"):
        response = admin_client.get(path, **EN)
        assert response.status_code == 200, path
        html = response.content.decode()
        assert "data-motion" not in html and "motion.css" not in html, path


def test_no_email_has_it(settings):
    from signups import messages
    from tests.test_email_html import DEFAULT_NOTE, KINDS, fixed_signup

    settings.LANGUAGE_CODE = "en"
    set_appearance(motion="rise")
    signup = fixed_signup()
    for kind in KINDS:
        message = messages.build_message(kind, signup, note=DEFAULT_NOTE)
        assert "data-motion" not in message.html and "motion.css" not in message.html, kind


def test_the_share_picture_is_drawn_without_it():
    from signups import link_card
    from signups.pictures import card_version

    session = make_session()
    theme = current_theme()
    version = card_version(session, theme)
    rising = replace(theme, motion="rise")
    assert card_version(session, rising) == version
    assert link_card.card_bytes(session, rising, version) == link_card.card_bytes(session, theme, version)


# --- the sheet (Rulings 586-589, 593, 652) -----------------------------------------------------

MOTION_CSS = ROOT / "signups/static/signups/motion.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
SHEETS = [ROOT / f"signups/static/signups/{name}.css" for name in ("site", "cards", "spotlight", "motion")]
MOVING = (".session-list > li", ".spotlight", ".subscribe")
MEDIA = "@media screen and (prefers-reduced-motion: no-preference)"
SUPPORTS = "@supports (animation-timeline: view())"


def sheet() -> str:
    """The sheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", MOTION_CSS.read_text(encoding="utf-8"), flags=re.S)


def tree(css: str) -> list:
    """The sheet as nested (prelude, children) for a block and (selector, declarations) for a
    rule, each declaration a (name, value) pair, in source order."""
    def parse(index):
        nodes, text = [], ""
        while index < len(css):
            char = css[index]
            if char == "{":
                prelude = " ".join(text.split())
                end = index + 1
                if prelude.startswith("@"):
                    children, end = parse(end)
                    nodes.append((prelude, children))
                else:
                    close = css.index("}", end)
                    declarations = [tuple(part.strip() for part in item.split(":", 1))
                                    for item in css[end:close].split(";") if item.strip()]
                    nodes.append((prelude, declarations))
                    end = close + 1
                index, text = end, ""
                continue
            if char == "}":
                assert not text.strip(), text
                return nodes, index + 1
            text += char
            index += 1
        assert not text.strip(), text
        return nodes, index
    return parse(0)[0]


def inside() -> list:
    """What the one @supports block in the one @media block holds."""
    [(media, children)] = tree(sheet())
    assert media == MEDIA
    [(supports, inner)] = children
    assert supports == SUPPORTS
    return inner


def test_the_sheet_is_found_and_within_its_cap():
    assert finders.find("signups/motion.css") == str(MOTION_CSS)
    assert len(MOTION_CSS.read_bytes()) <= 1200
    assert "http://" not in sheet() and "https://" not in sheet()


def test_everything_sits_in_one_screen_media_block_and_one_supports_block():
    # Reduced motion, print and a browser without view timelines: nothing moves, nothing is faint.
    assert inside()
    assert sheet().count("@media") == 1 and sheet().count("@supports") == 1


def test_the_keyframes_start_faint_and_never_hidden():
    keyframes = {prelude: frames for prelude, frames in inside() if prelude.startswith("@keyframes")}
    assert keyframes == {
        "@keyframes motion-fade": [("from", [("opacity", ".15")]), ("to", [("opacity", "1")])],
        "@keyframes motion-rise": [("from", [("opacity", ".15"), ("translate", "0 1.25rem")]),
                                   ("to", [("opacity", "1"), ("translate", "0 0")])],
    }


def test_only_the_listed_elements_move_each_with_the_three_properties_in_order():
    """Ruling 652: prefixed by the attribute; the shorthand first (it resets the timeline) and
    with no duration (auto, right for a view timeline)."""
    moving = [(prelude, declarations) for prelude, declarations in inside()
              if not prelude.startswith("@")]
    assert len(moving) == 2
    for motion, (prelude, declarations) in zip(("fade", "rise"), moving):
        assert [part.strip() for part in prelude.split(",")] == [
            f'[data-motion="{motion}"] {element}' for element in MOVING]
        assert declarations == [
            ("animation", f"motion-{motion} linear both"),
            ("animation-timeline", "view()"),
            ("animation-range", "entry 0% entry 50%"),  # Ruling 654c: tuned from 60 %
        ]


def test_no_transform_no_will_change_and_never_quite_hidden():
    text = sheet()
    assert not re.search(r"\btransform\b", text)  # translate only, so no transform is replaced
    assert "will-change" not in text
    opacities = re.findall(r"opacity\s*:\s*([^;}]+)", text)
    assert opacities and all(float(value) >= .15 for value in opacities)
    # Down at most 1.25rem and back: never sideways, never up past its place.
    moves = [value.split() for value in re.findall(r"translate\s*:\s*([^;}]+)", text)]
    assert moves == [["0", "1.25rem"], ["0", "0"]]


def test_no_sheet_gives_a_moving_element_a_transform():
    """Ruling 652: the only transforms are the cards' date tile and a pressed button, so Rise's
    translate replaces none."""
    found = []
    for path in SHEETS:
        for context, selector, declarations in rules(path.read_text(encoding="utf-8")):
            if any(at.startswith("@keyframes") for at in context):
                continue
            for name, value in declarations:
                if name in ("transform", "translate", "rotate", "scale"):
                    found.append((path.name, selector, name, value))
    assert found == [
        ("site.css", "button.cal-link:active", "transform", "none"),
        ("site.css", "button:active, .button:active", "transform", "translateY(1px)"),
        ("cards.css", ".session-cards .date-tile", "transform", "translateY(50%)"),
        ("cards.css", ".session-cards .date-tile", "transform", "none"),
    ]


def test_site_css_makes_neither_html_nor_body_a_scroller():
    """Ruling 649: view() binds to the nearest scrolling ancestor; with overflow on html or body
    every row would stay faint."""
    seen = set()
    for _context, selector, declarations in rules(SITE_CSS.read_text(encoding="utf-8")):
        for item in (part.strip() for part in selector.split(",")):
            match = re.fullmatch(r"(html|body|:root)(?:[.:\[][^\s>+~]*)?", item)
            if match:
                seen.add(match.group(1))
                assert not [name for name, _value in declarations
                            if name in ("overflow", "overflow-x", "overflow-y", "overflow-block",
                                        "overflow-inline")], selector
    assert {"html", "body", ":root"} <= seen


# --- the editor: previews, earlier looks, the script (Rulings 584, 644-646, 653) ---------------

from datetime import timedelta  # noqa: E402

from tests.test_earlier_looks import MODERN, labels  # noqa: E402
from theming.presets import PRESETS  # noqa: E402

SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
SCRIPT_SHA256 = "de536ed65a8d6248fed70680d7e517d7e6863bed1be990c3e6b034ef5ac05f35"  # re-pinned by Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)


def test_the_preview_takes_the_three_values():
    from theming.admin import _CHOICES

    assert _CHOICES["motion"] == ["none", "fade", "rise"]


@pytest.mark.parametrize("page", ["home", "session"])
@pytest.mark.parametrize("motion", ["fade", "rise"])
def test_the_previews_follow_an_unsaved_motion_without_the_sheet(admin_client, page, motion):
    """Ruling 646: the parameter round-trips into the attribute; the sheet never loads."""
    from tests.test_preview_home import get as get_preview

    set_appearance()
    html = get_preview(admin_client, mode="light", page=page, motion=motion)
    assert f'<html lang="en" data-mode="light" data-motion="{motion}">' in html
    assert "motion.css" not in html
    html = get_preview(admin_client, mode="dark", page=page, motion="none")
    assert '<html lang="en" data-mode="dark">' in html


@pytest.mark.parametrize("asked", [None, "slide", "Rise"])
def test_a_preview_without_a_known_value_shows_the_saved_one(admin_client, asked):
    from tests.test_preview_home import get as get_preview

    set_appearance(motion="fade")
    params = {} if asked is None else {"motion": asked}
    html = get_preview(admin_client, mode="light", **params)
    assert '<html lang="en" data-mode="light" data-motion="fade">' in html


def test_the_editor_sends_the_saved_motion_to_its_previews(admin_client):
    set_appearance(motion="rise")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    frames = re.findall(r'<iframe src="([^"]+)"', html)
    assert len(frames) == 3
    assert all("motion=rise" in src for src in frames[:2])


def test_the_labels_are_msgids_with_the_earlier_look_context():
    from theming.admin import _DIFFERENCES

    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    for value, label in (("none", "No motion"), ("fade", "Fade in"), ("rise", "Rise")):
        assert f'"{value}": pgettext_lazy("earlier look", "{label}"),' in source
    with translation.override("en"):
        assert {value: str(label) for value, label in _DIFFERENCES["motion"].items()} == {
            "none": "No motion", "fade": "Fade in", "rise": "Rise"}
    # Ruling 644: after the card style, in the look's order; since round 84 the buttons between (Ruling 3931).
    names = list(_DIFFERENCES)
    assert names.index("motion") == names.index("buttons") + 1 == names.index("card_style") + 2 < names.index("pattern")


def test_no_ready_made_style_sets_the_motion():
    from theming.admin import _NOT_IN_A_STYLE

    assert _NOT_IN_A_STYLE.index("motion") == _NOT_IN_A_STYLE.index("buttons") + 1 == _NOT_IN_A_STYLE.index("card_style") + 2  # Ruling 3931
    assert all("motion" not in preset for preset in PRESETS)


def test_an_earlier_look_names_its_motion_when_it_differs(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "motion": "rise"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "motion": "fade", "corners": "round", "pattern": "waves"},
                               used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**BASE, "motion": "rise"}, used_until=now - timedelta(hours=2))
    assert labels(admin_client) == [  # only what differs from the saved look, the motion last (Ruling 4810)
        "Rise",
        "Round corners · Waves · Fade in",
        "Forest · Rise",  # never part of a ready-made style: it follows the name
    ]


def test_the_motion_is_named_only_when_it_differs(admin_client):
    set_appearance(**{**MODERN, "motion": "rise"})
    EarlierLook.objects.create(**{**MODERN, "motion": "rise", "corners": "round"}, used_until=timezone.now())
    assert labels(admin_client) == ["Round corners"]  # Ruling 4810 (round 93)
    set_appearance(**{**MODERN, "motion": "fade"})
    assert labels(admin_client) == ["Round corners · Rise"]
    EarlierLook.objects.create(**{**MODERN, "card_style": "bold"}, used_until=timezone.now())
    assert labels(admin_client) == ["Bold cards · No motion", "Round corners · Rise"]


def test_the_script_follows_the_motion_and_a_ready_made_style_keeps_it():
    script = SCRIPT.read_text(encoding="utf-8")
    assert ('const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", '
            '"text_size", "dark_mode"];') in script
    assert "// Ready-made styles set the heading font too and carry none of the other nine." in script
    # Ruling 645: no note about the device's own setting, so no media query in the script.
    assert "matchMedia" not in script and "reduced-motion" not in script


def test_the_script_is_pinned_and_within_its_cap():
    data = SCRIPT.read_bytes()
    assert len(data) == 17556 and sha256(data).hexdigest() == SCRIPT_SHA256  # Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)
    assert len(data) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 653: no cap moves; Rulings 915, 1425, 1347 and 1807 raised it
