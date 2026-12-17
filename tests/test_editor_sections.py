"""Round 36: the Appearance editor in sections (Rulings 420-453; §6 binds)."""
import re
from collections import Counter

import pytest
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, PNG, set_appearance, staff_client
from tests.test_look_for_a_season import today_plan
from tests.test_own_styles import make_styles
from tests.test_reach_the_club import give_a_cover
from theming.admin import AppearanceAdmin
from theming.forms import AppearanceForm
from theming.history import LOOK

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
READ_ONLY = set(AppearanceAdmin.readonly_fields)
# The uploads, the ticks, the focus, the styles. The welcome's style is declared only so a post
# without it keeps it (Ruling 2724); a viewer sees its model field read only (Ruling 2750c). So for
# the session pictures' colours (Ruling 4233).
FORM_ONLY = set(AppearanceForm.declared_fields) - {"welcome_style", "session_tint"}

COLOURS = ("Colours", ["accent", "second_colour", "background", "dark_mode"])
LETTERS = ("Letters", ["font", "heading_font", "heading_style", "text_size"])  # Ruling 4342; a viewer's
# An editor's, with the upload of the club's own font right after the font for headings (Ruling 5028).
EDITORS_LETTERS = ("Letters", ["font", "heading_font", "heading_font_upload", "heading_style", "text_size"])
SHAPES = ("Shapes and header", ["corners", "card_style", "buttons", "motion", "celebrate", "header", "pattern",
                               "edge"])  # Rulings 1701, 2827, 3931
HOME = ("Home page", ["layout", "month_overview", "session_tint"])  # Rulings 915, 4233
CONTACT = ("Contact", ["contact_email", "links"])
NOTICE = ("Notice", ["notice_text", "notice_until"])  # round 38, after "Your club" (Ruling 490)


def editor(client):
    set_appearance()  # the one row the page edits
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response


def sections(response):
    with translation.override("en"):
        return [(str(name), list(options["fields"])) for name, options in response.context["adminform"].fieldsets]


def flat(fieldsets):
    return [name for _name, fields in fieldsets for name in fields]


def with_a_logo():
    set_appearance(logo=PNG, logo_type="image/png")


# --- the sections, per state (Rulings 420, 423, 448, 451) -------------------------------------

def test_an_editor_without_logo_cover_or_styles(admin_client):
    assert sections(editor(admin_client)) == [
        ("Your club", ["club_name", "logo_upload", "logo_alone", "home_screen_icons", "welcome_text",
                       "welcome_style"]),  # Ruling 2727
        NOTICE, COLOURS, EDITORS_LETTERS, SHAPES, HOME,
        ("Cover picture", ["cover_upload", "cover_focus", "cover_style", "cover_tint"]),  # re-pinned by Ruling 1801
        CONTACT,
        ("Your styles", ["look_code", "apply_code", "save_style_as"]),
    ]


def test_an_editor_with_logo_cover_and_styles(admin_client):
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    assert sections(editor(admin_client)) == [
        ("Your club", ["club_name", "current_logo", "logo_upload", "remove_logo", "logo_alone",
                       "home_screen_icons", "welcome_text", "welcome_style"]),  # Ruling 2727
        NOTICE, COLOURS, EDITORS_LETTERS, SHAPES, HOME,
        ("Cover picture", ["cover_previews", "cover_upload", "cover_focus", "cover_style", "cover_tint",
                           "remove_cover"]),  # re-pinned by Ruling 1801 (Ruling 1422 before)
        CONTACT,
        ("Your styles", ["look_code", "apply_code", "save_style_as", "remove_styles", "plan_style", "plan_from",
                         "plan_until"]),
    ]


def test_a_viewer_without_logo_or_cover(client):
    make_styles("Summer")
    response = editor(staff_client(client, "view_appearance"))
    assert sections(response) == [
        ("Your club", ["club_name", "logo_alone", "home_screen_icons", "welcome_text", "welcome_style"]),
        NOTICE, COLOURS, LETTERS, SHAPES, HOME, CONTACT,
        ("Your styles", ["look_code"]),  # round 52: the code alone (Ruling 875)
    ]


def test_a_viewer_with_logo_and_cover(client):
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    response = editor(staff_client(client, "view_appearance"))
    assert sections(response) == [
        ("Your club", ["club_name", "current_logo", "logo_alone", "home_screen_icons", "welcome_text",
                       "welcome_style"]),
        NOTICE, COLOURS, LETTERS, SHAPES, HOME,
        ("Cover picture", ["cover_previews"]),
        CONTACT,
        ("Your styles", ["look_code"]),
    ]


@pytest.mark.parametrize("logo, cover, styles", [(False, False, False), (True, True, True),
                                                 (True, False, True), (False, True, False)])
def test_every_form_field_is_in_exactly_one_place(admin_client, logo, cover, styles):
    """A section shows each remove field only when there is something to remove (as before
    this round), the plan's with a style to plan (round 51). The form always has the logo's and
    the cover's remove ticks; the styles' and plans' fields only when they are shown, so a
    hidden one can never refuse a post (Ruling 972)."""
    if logo:
        with_a_logo()
    if cover:
        give_a_cover()
    if styles:
        make_styles("Summer")
    response = editor(admin_client)
    names = flat(sections(response))
    assert [name for name, count in Counter(names).items() if count > 1] == []
    form = response.context["adminform"].form
    assert set(names) - READ_ONLY <= set(form.fields)
    unshown = {"remove_logo": not logo, "remove_cover": not cover, "remove_heading_font": True}  # Ruling 5028
    assert set(form.fields) - set(names) == {name for name, left_out in unshown.items() if left_out}
    assert set(LOOK) <= set(names)


@pytest.mark.parametrize("logo, cover", [(False, False), (True, True)])
def test_a_viewer_never_gets_a_form_only_name(client, logo, cover):
    if logo:
        with_a_logo()
    if cover:
        give_a_cover()
    make_styles("Summer")
    names = flat(sections(editor(staff_client(client, "view_appearance"))))
    assert not FORM_ONLY & set(names)
    assert len(names) == len(set(names))


def test_the_form_follows_the_sections_and_meta_keeps_the_look_first(admin_client):
    """Ruling 450: the admin builds the form from the fieldsets."""
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    today_plan()  # round 51: with a plan to remove too, every form field is shown
    set_appearance(heading_font_type="font/ttf", heading_font_name="Probe")  # and a font to remove (Ruling 5060d)
    response = editor(admin_client)
    form = response.context["adminform"].form
    assert list(form.fields) == [name for name in flat(sections(response)) if name not in READ_ONLY]
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_the_page_names_its_fields_in_the_new_order(admin_client):
    html = editor(admin_client).content.decode()
    # Each name once: a group of cards' radios share theirs (round 94, Ruling 4932).
    names = list(dict.fromkeys(re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)))
    fields = [name for name in names if name not in ("csrfmiddlewaretoken", "_save", "_continue")]
    assert fields == [
        "club_name", "logo_upload", "logo_alone", "welcome_text", "welcome_style",  # Ruling 2727
        "notice_text", "notice_until",
        "accent", "second_colour", "background", "dark_mode",
        "font", "heading_font", "heading_font_upload", "heading_style", "text_size",  # round 88 (Ruling 4342), 95 (5028)
        "corners", "card_style", "buttons", "motion", "celebrate", "header", "pattern", "edge",  # round 61 (Ruling 1701), 72 (2827), 84 (3931)
        "layout", "month_overview", "session_tint",  # Ruling 4233
        "cover_upload", "cover_focus", "cover_style", "cover_tint",  # re-pinned by Ruling 1801
        "contact_email", "links",
        "apply_code", "save_style_as",
    ]


# --- the headings (Rulings 421, 447, 449) ------------------------------------------------------

HEADING = re.compile(r'<fieldset class="module aligned ?" aria-labelledby="(fieldset-0-\d+-heading)">\s*'
                     r'<h2 id="([\w-]+)" class="fieldset-heading">([^<]*)</h2>')


def test_each_section_is_a_labelled_fieldset_with_a_heading(admin_client):
    html = editor(admin_client).content.decode()
    found = HEADING.findall(html)
    assert [title for _label, _id, title in found] == [
        "Your club", "Notice", "Colours", "Letters", "Shapes and header", "Home page", "Cover picture",
        "Contact", "Your styles",
    ]
    assert all(label == heading for label, heading, _title in found)
    assert html.count("<fieldset") == len(found)  # the first one too: no section without a heading


def test_no_section_has_a_description(admin_client):
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    response = editor(admin_client)
    assert all("description" not in options for _name, options in response.context["adminform"].fieldsets)
    assert '<div class="description">' not in response.content.decode()


def test_a_viewer_sees_the_same_headings_less_the_empty_ones(client):
    html = editor(staff_client(client, "view_appearance")).content.decode()
    assert [title for _label, _id, title in HEADING.findall(html)] == [
        "Your club", "Notice", "Colours", "Letters", "Shapes and header", "Home page", "Contact", "Your styles",
    ]


# --- the previews beside the form (Rulings 445, 446, 452) --------------------------------------

from hashlib import sha256  # noqa: E402
from html.parser import HTMLParser  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
# appearance-admin.js as round 34 left it: this round does not change it (Rulings 427, 452).
# Round 38 sends the notice's text to the previews (Ruling 507), so the pin is that file now.
SCRIPT_SHA256 = "de536ed65a8d6248fed70680d7e517d7e6863bed1be990c3e6b034ef5ac05f35"  # re-pinned by Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Outline(HTMLParser):
    """Each element's ancestors, as (tag, id, classes), in document order."""

    def __init__(self):
        super().__init__()
        self.stack, self.elements = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        node = (tag, attrs.get("id") or "", tuple((attrs.get("class") or "").split()), attrs)
        self.elements.append((node, tuple(self.stack)))
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self.stack:
            if self.stack.pop()[0] == tag:
                break


def outline(html):
    parser = Outline()
    parser.feed(html)
    return parser.elements


def find(elements, test):
    return [(index, node, ancestors) for index, (node, ancestors) in enumerate(elements) if test(node)]


def has_class(css_class):
    return lambda node: css_class in node[2]


def test_the_wrapper_holds_the_fieldsets_then_the_previews(admin_client):
    elements = outline(editor(admin_client).content.decode())
    [(_w, wrapper, wrapper_at)] = find(elements, has_class("appearance-editor"))
    assert wrapper[0] == "div"
    assert any(node[1] == "appearance_form" for node in wrapper_at)  # inside the form
    [(fields_index, fields, fields_at)] = find(elements, has_class("appearance-fields"))
    assert fields[0] == "div" and fields_at[-1] == wrapper  # a child of the wrapper
    [(previews_index, previews, previews_at)] = find(elements, has_class("appearance-previews"))
    assert previews[0] == "section" and previews_at[-1] == wrapper  # the wrapper's other child
    assert fields_index < previews_index
    fieldsets = find(elements, lambda node: node[0] == "fieldset")
    assert len(fieldsets) == 9 and all(ancestors[-1] == fields for _i, _node, ancestors in fieldsets)
    # The ready-made styles open the left column, so a click shows its preview beside it.
    [(_p, _presets, presets_at)] = find(elements, lambda node: node[1] == "appearance-presets")
    assert presets_at[-1] == fields
    # Every preview, the page switch and the dark-mode note are in the previews' section.
    for test in (lambda node: node[0] == "iframe", lambda node: node[1] == "appearance-page-switch",
                 has_class("appearance-dark-note")):
        found = find(elements, test)
        assert found and all(previews in ancestors for _i, _node, ancestors in found)
    assert len(find(elements, lambda node: node[0] == "iframe")) == 3


def test_a_viewer_gets_the_same_wrapper(client):
    elements = outline(editor(staff_client(client, "view_appearance")).content.decode())
    [(_w, wrapper, _at)] = find(elements, has_class("appearance-editor"))
    [(_f, fields, fields_at)] = find(elements, has_class("appearance-fields"))
    [(_p, _previews, previews_at)] = find(elements, has_class("appearance-previews"))
    assert fields_at[-1] == wrapper and previews_at[-1] == wrapper
    fieldsets = find(elements, lambda node: node[0] == "fieldset")
    assert len(fieldsets) == 8 and all(ancestors[-1] == fields for _i, _node, ancestors in fieldsets)


def block(template, name):
    match = re.search(r"{%% block %s %%}(.*?){%% endblock %%}" % name, template, re.S)
    return match.group(1) if match else None


def test_the_previews_left_after_field_sets():
    template = TEMPLATE.read_text(encoding="utf-8")
    assert not (block(template, "after_field_sets") or "").strip()
    assert template.count('class="appearance-previews"') == 1
    assert template.count('id="appearance-previews-heading"') == 1
    fields = template[template.index("{% block field_sets %}"):]
    assert fields.index('<div class="appearance-editor">') < fields.index('<div class="appearance-fields">') \
        < fields.index("{{ block.super }}") < fields.index('<section class="appearance-previews"')


# Round 70: the editor's room decides, not the window's (Rulings 2601, 2621, 2626, 2629).
CONTAINER = "#appearance_form{container:appearance / inline-size}"
WIDE = "@container appearance (min-width: 54rem){"
GRID = (".appearance-editor{display:grid;grid-template-columns:minmax(0, 1fr) minmax(24rem, .8fr);"
        "gap:2rem;align-items:start}")
STICKY = ".appearance-previews{position:sticky;top:1rem;max-block-size:calc(100vh - 2rem);overflow:auto"


def wide_rules(template):
    start = template.index(WIDE) + len(WIDE)
    depth, i = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(template[i], 0)
        i += 1
    return template[start:i - 1]


def first_style(template):
    return template[template.index("<style>"):template.index("</style>")]


def test_the_form_is_the_container_of_the_wide_layout():
    """Ruling 2621: one declaration, on the form, beside the block that asks it (2628)."""
    template = TEMPLATE.read_text(encoding="utf-8")
    assert "@media (min-width: 1400px)" not in template
    assert template.count(CONTAINER) == 1
    assert len(re.findall(r"(?<![\w-])container(?:-type|-name)?:", template)) == 1
    style = first_style(template)
    assert CONTAINER + "\n" + WIDE in style  # one hunk: the container, then its block
    assert template.count("@container") == 1


def test_the_editors_own_style_block_holds_the_container_and_its_block(admin_client):
    """The rules reach the page in the editor's first style block (not the cover's), and the
    form they name is the one holding the editor."""
    give_a_cover()  # the cover's style block is there too
    html = editor(admin_client).content.decode()
    [style] = [css for css in re.findall(r"<style>(.*?)</style>", html, re.S) if ".appearance-editor{" in css]
    assert ".appearance-presets{" in style and ".cover-frame{" not in style
    assert style.count(CONTAINER) == 1 and style.count(WIDE) == 1
    assert re.search(r'<form [^>]*\bid="appearance_form"', html)


def test_from_54rem_of_form_a_grid_with_the_previews_sticky():
    template = TEMPLATE.read_text(encoding="utf-8")
    assert template.count(WIDE) == 1
    rules = wide_rules(template)
    # Each rule on its own line, the block closed by "\n}".
    assert rules.startswith("\n") and rules.endswith("\n")
    lines = rules.strip("\n").split("\n")
    assert all(re.fullmatch(r"[^{}\s][^{}]*\{[^{}]+\}", line) for line in lines), lines
    assert GRID in lines
    assert any(line.startswith(STICKY) for line in lines)
    assert ".appearance-jump{display:none}" in lines
    # In the narrower column the colour rows stack their extras under the box: the suggestions
    # and "No second colour" (the script still puts them after the picker, Ruling 452).
    assert (".appearance-fields .field-accent .flex-container,.appearance-fields .field-second_colour "
            ".flex-container{display:grid;grid-template-columns:auto auto 1fr;justify-items:start;"
            "align-items:center;gap:.5rem 0}") in lines
    assert (".appearance-fields .appearance-logo-colours,.appearance-fields .appearance-second-none"
            "{grid-column:2 / -1;margin-inline-start:0}") in lines
    # With less room, nothing changes the flow: the previews stay below (Ruling 2606).
    outside = template.replace(WIDE + rules + "}", "")
    assert WIDE not in outside
    assert "sticky" not in outside and "display:grid" not in outside


# Round 73: a tick-box's label takes the row, not the label column's 160 px (Rulings 2069, 2072).
TICK = ".appearance-fields .vCheckboxLabel{width:auto;min-width:0;flex:0 1 auto}"
# The container block as round 75 left it (Rulings 2651, 2653 added the frames' width and the compare
# button's margin; its lines are pinned above); round 73 adds nothing to it.
WIDE_SHA256 = "3775c214c58fa17e3f9add9dd955c3ee28d3254809a0d13c642d8de4ecf0a083"


def test_the_tick_box_labels_take_the_row(admin_client):
    """Django gives `.aligned label` a width and a min-width of 160 px, so «Nur das Logo in der
    Kopfzeile» took two lines beside an empty field column. One line in the editor's first style
    block, at its top level: the label grows into the flex row and wraps only inside it. Only in
    the Appearance editor; the help stays under the row."""
    template = TEMPLATE.read_text(encoding="utf-8")
    lines = first_style(template).split("\n")
    assert lines.count(TICK) == 1 and template.count("vCheckboxLabel") == 1
    assert TICK not in wide_rules(template)
    assert sha256(wide_rules(template).encode()).hexdigest() == WIDE_SHA256
    html = editor(admin_client).content.decode()
    [style] = [css for css in re.findall(r"<style>(.*?)</style>", html, re.S) if ".appearance-editor{" in css]
    assert TICK + "\n" in style
    assert re.search(r'<div class="flex-container checkbox-row">\s*<input type="checkbox" name="logo_alone"[^>]*>'
                     r'<label class="vCheckboxLabel" for="id_logo_alone">', html)


def test_a_link_above_the_first_section_leads_to_the_previews(admin_client):
    html = editor(admin_client).content.decode()
    link = re.search(r'<p class="appearance-jump"><a href="#appearance-previews-heading">([^<]*)</a></p>', html)
    assert link and link.group(1) == "See the previews"
    assert html.index('id="appearance-presets"') < link.start() < html.index("<fieldset")
    assert '<h2 id="appearance-previews-heading">Preview</h2>' in html
    assert html.count('href="#appearance-previews-heading"') == 1


def test_the_script_is_unchanged():
    assert sha256(SCRIPT.read_bytes()).hexdigest() == SCRIPT_SHA256


def test_the_colour_box_is_narrow_beside_the_previews(admin_client):
    """From 54rem of form the colour rows share their column with the label and the picker; the
    box for a colour code is narrow there so the picker is never cut off (Rulings 550, 2604)."""
    html = editor(admin_client).content.decode()
    wide = html.split(WIDE, 1)[1].split("\n}", 1)[0]
    assert ".appearance-fields .field-accent .vTextField{inline-size:9em}" in wide


# Round 70: nothing overflows the narrower fields column (Rulings 2605, 2624). The file inputs,
# the second colour's box (no vTextField class, so the accent's 9em never reached it), the
# cover's frames and the plan's select; the welcome text's box as insurance. The frames are
# reached through their row and the textareas by their tag (Ruling 2650j).
OVERFLOWS = [
    ".appearance-fields .field-second_colour input[type=text]{inline-size:9em}",
    ".appearance-fields input[type=file],.appearance-fields select{min-inline-size:0}",
    ".appearance-fields .field-cover_previews div.readonly{min-inline-size:0}",
    ".appearance-fields .field-cover_previews figure,.appearance-fields .field-cover_previews figure>div"
    "{max-inline-size:100%}",
    ".appearance-fields textarea{min-inline-size:0}",
]


def test_nothing_overflows_the_narrower_fields_column():
    template = TEMPLATE.read_text(encoding="utf-8")
    rules = wide_rules(template)
    lines = rules.strip("\n").split("\n")
    accent = lines.index(".appearance-fields .field-accent .vTextField{inline-size:9em}")
    assert lines[accent + 1:accent + 1 + len(OVERFLOWS)] == OVERFLOWS  # after the pinned accent rule
    # With the editor's whole width the fields have room: the rules live in the block alone.
    outside = template.replace(WIDE + rules + "}", "")
    assert not any(rule in outside for rule in OVERFLOWS)
    # Other tests read the whole page: without a cover it names no cover frame
    # (test_cover_admin), and a field's row is found by its class (test_home_screen).
    assert "cover-frame" not in rules and "field-welcome_text" not in rules


def test_the_frames_fit_the_preview_column():
    """Ruling 2650c: beside the fields the previews' section is a scroll box (Ruling 2603); a
    frame's border no longer makes it 2 px wider than the column, so the section does not scroll
    sideways. Below the block the frames are as they were. Ruling 2651: by a width 2 px short of
    the column, not by border-box, which made the fitted email frame 2 px shorter than its
    document and gave it a scrollbar."""
    template = TEMPLATE.read_text(encoding="utf-8")
    assert ".appearance-preview iframe{inline-size:calc(100% - 2px)}" in wide_rules(template).split("\n")
    assert "box-sizing:border-box}" not in "".join(line for line in template.split("\n") if "iframe" in line)
    assert (".appearance-preview iframe{display:block;inline-size:100%;block-size:720px;"
            "border:1px solid var(--border-color);border-radius:4px}") in template
