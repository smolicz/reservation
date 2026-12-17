"""Round 40: always dark, and print is always light (Rulings 528-545; §6 binds)."""
import importlib
import json
import re
from io import StringIO
from pathlib import Path

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from tests.test_dark_mode_choice import METAS, inline_css, pages, with_print
from tests.test_preview_home import get as get_preview
from theming.models import Appearance
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"
HELP = (
    "Phones and computers set to dark mode get a dark version of the pages. "
    "Choose “Always light” if your logo or cover picture does not suit a dark page, "
    "or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark pages."
)  # Ruling 3225: a dark logo no longer has to read on the dark band (Ruling 545 amended)
HELP_0020 = (
    "Phones and computers set to dark mode get a dark version of the pages. "
    "Choose “Always light” if your logo or cover picture does not suit a dark page, "
    "or “Always dark” if the club's look is dark (with the light header, your logo then sits "
    "on a dark band and must read on dark)."  # Ruling 655
)
HELP_0017 = (
    "Phones and computers set to dark mode get a dark version of the pages. "
    "Choose “Always light” if your logo or cover picture does not suit a dark page, "
    "or “Always dark” if the club's look is dark (your logo must then read on a dark "
    "background)."
)


@pytest.fixture(autouse=True)
def _fresh():
    cache.clear()


# --- the choice and the migration (Rulings 528, 544, 545) --------------------------------------

def test_always_dark_is_the_third_choice():
    field = Appearance._meta.get_field("dark_mode")
    assert Appearance.DarkMode.ON == "on"
    assert Appearance.DarkMode.values == ["auto", "off", "on"]
    assert field.max_length == 4 and field.default == "auto"
    with translation.override("en"):
        assert [str(label) for label in Appearance.DarkMode.labels] == [
            "Follow the device", "Always light", "Always dark"]


def test_the_help_names_always_dark_and_the_logo():
    with translation.override("en"):
        assert str(Appearance._meta.get_field("dark_mode").help_text) == HELP


def test_the_migration_alters_only_the_choice_and_its_help():
    migration = importlib.import_module("theming.migrations.0017_always_dark").Migration
    assert migration.dependencies == [("theming", "0016_notice")]
    [operation] = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "dark_mode")
    assert operation.field.choices == [
        ("auto", "Follow the device"), ("off", "Always light"), ("on", "Always dark")]
    assert operation.field.help_text == HELP_0017
    assert operation.field.max_length == 4


def test_a_later_migration_names_the_header_in_the_help():
    # Ruling 655: only the help text changes; 0017's stays as it was shipped.
    migration = importlib.import_module("theming.migrations.0020_dark_mode_help").Migration
    assert migration.dependencies == [("theming", "0019_motion")]
    [operation] = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "dark_mode")
    assert operation.field.help_text == HELP_0020  # as it was shipped; 0030 has today's
    assert operation.field.default == "auto" and operation.field.max_length == 4


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_the_editor_offers_and_saves_always_dark(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    select = re.search(r'<select name="dark_mode".*?</select>', html, re.S).group(0)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("auto", "Follow the device"), ("off", "Always light"), ("on", "Always dark")]
    assert HELP in html
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="on"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().dark_mode == "on"


# --- the Theme (Rulings 529, 538) --------------------------------------------------------------

@pytest.mark.parametrize("stored, mode", [
    ("auto", "auto"), ("off", "light"), ("on", "dark"), ("bogus", "auto"), ("", "auto"),
])
def test_the_theme_says_which_mode_the_pages_show(stored, mode):
    assert theme_from(Appearance(dark_mode=stored)).mode == mode


def test_one_value_never_a_pair_of_flags():
    assert "mode" in Theme.__dataclass_fields__
    assert "dark_mode" not in Theme.__dataclass_fields__
    assert Theme.__dataclass_fields__["mode"].default == "auto"


def test_the_saved_choice_reaches_the_current_theme():
    set_appearance(dark_mode="on")
    assert current_theme().mode == "dark"


# --- the members' pages (Rulings 530, 531, 539) ------------------------------------------------

def head_of(html):
    """The <html> tag, the head's colour metas and the theme's inline CSS."""
    start = html.index("<html")
    metas = html[html.index("</title>") + len("</title>"):html.index('<link rel="icon"')]
    return html[start:html.index("\n", start)], metas, inline_css(html)


@pytest.mark.parametrize("name", ["home", "session", "privacy", "manage", "sent", "confirm"])
def test_always_dark_gives_a_dark_page_on_every_device(client, name):
    url = pages()[name]
    set_appearance(dark_mode="on")
    response = client.get(url, **EN)
    assert response.status_code == 200
    html = response.content.decode()
    theme = current_theme()
    tag, _metas, css = head_of(html)
    assert tag == '<html lang="en" data-mode="dark">'
    # One browser colour, the dark header's, for light and dark devices alike (Ruling 531).
    assert METAS.findall(html) == [f'<meta name="theme-color" content="{theme.dark.header}">']
    # "only dark" as always light has "only light" (Ruling 539).
    assert html.count('<meta name="color-scheme" content="only dark">') == 1
    assert "only light" not in html
    assert css == theme.css_for_mode("dark", only=True, text=True) + on_paper(theme)
    assert "prefers-color-scheme" not in css


def test_the_not_found_page_is_dark_too(client):
    set_appearance(dark_mode="on")
    response = client.get("/no-such-page/", **EN)
    assert response.status_code == 404
    assert '<html lang="en" data-mode="dark">' in response.content.decode()


def test_always_dark_keeps_the_larger_text_and_the_fonts(client):
    set_appearance(dark_mode="on", text_size="larger", font="rounded", heading_font="classic")
    css = inline_css(client.get("/", **EN).content.decode())
    assert css.startswith(":root{color-scheme:only dark;--bg:" + current_theme().dark.bg + ";")
    assert "html{font-size:112.5%}" in css and '@font-face{font-family:"Nunito"' in css
    assert '@font-face{font-family:"Literata"' in css


# Captured before round 40: the default look's head in follow the device and always light. Round
# 40 adds only the light colours for paper at the end of the CSS (Ruling 540). Round 92 lifts the
# dark link in the club's hue (Ruling 4701): the dark --accent, --accent-edge and --link #599486
# became #499580 and the light header's dark --pattern #263736 became #233735 (Ruling 4760c).
BEFORE = {
    "auto": (
        '<html lang="en">',
        '\n  <meta name="theme-color" content="#1f6f5c" media="(prefers-color-scheme: light)">'
        '\n  <meta name="theme-color" content="#1b2225" media="(prefers-color-scheme: dark)">\n  ',
        ':root{color-scheme:light dark;--bg:#f7f5f0;--card:#ffffff;--text:#1b2327;--muted:#56636a;'
        '--border:#7b878c;--accent:#1f6f5c;--on-accent:#ffffff;--accent-edge:#1f6f5c;--link:#1f6f5c;'
        '--header:#ffffff;--on-header:#1b2327;--pattern:#d7e5e2;'
        '--font:system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;--radius:10px;'
        '--radius-button:10px;}@media (prefers-color-scheme: dark){:root{--bg:#121719;--card:#1b2225;'
        '--text:#e7ecea;--muted:#a3b0b3;--border:#7d8a8e;--accent:#499580;--on-accent:#0b0f10;'
        '--accent-edge:#499580;--link:#499580;--header:#1b2225;--on-header:#e7ecea;--pattern:#233735;}}',
    ),
    "off": (
        '<html lang="en" data-mode="light">',
        '\n  <meta name="theme-color" content="#1f6f5c">\n  <meta name="color-scheme" content="only light">\n  ',
        ':root{color-scheme:only light;--bg:#f7f5f0;--card:#ffffff;--text:#1b2327;--muted:#56636a;'
        '--border:#7b878c;--accent:#1f6f5c;--on-accent:#ffffff;--accent-edge:#1f6f5c;--link:#1f6f5c;'
        '--header:#ffffff;--on-header:#1b2327;--pattern:#d7e5e2;'
        '--font:system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;--radius:10px;'
        '--radius-button:10px;}',
    ),
}


@pytest.mark.parametrize("stored", ["auto", "off"])
def test_follow_the_device_and_always_light_are_as_before(client, stored):
    set_appearance(dark_mode=stored)
    tag, metas, css = BEFORE[stored]
    assert head_of(client.get("/", **EN).content.decode()) == (tag, metas, css + PRINT)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_each_preview_shows_what_a_device_in_its_mode_gets(admin_client, mode):
    # Ruling 656: always dark shows the dark page in both previews, as always light shows the
    # light page in both; the light preview's heading says so.
    set_appearance(dark_mode="on")
    for page in ("home", "session"):
        html = get_preview(admin_client, mode=mode, page=page)
        assert '<html lang="en" data-mode="dark">' in html
        assert inline_css(html) == current_theme().css_for_mode("dark", text=True)
        unsaved = get_preview(admin_client, mode=mode, page=page, dark_mode="on")
        assert '<html lang="en" data-mode="dark">' in unsaved
    set_appearance(dark_mode="auto")
    assert f'<html lang="en" data-mode="{mode}">' in get_preview(admin_client, mode=mode)


# --- the manifest (Ruling 541) -----------------------------------------------------------------

@pytest.mark.parametrize("stored", ["auto", "off", "on"])
def test_the_manifest_is_dark_only_for_always_dark(client, stored):
    set_appearance(accent="#a23b72", dark_mode=stored)
    theme = current_theme()
    data = json.loads(client.get("/manifest.webmanifest").content)
    palette = theme.dark if stored == "on" else theme.light
    colour = theme.dark.header if stored == "on" else theme.light.accent
    assert (data["theme_color"], data["background_color"]) == (colour, palette.bg)


# --- what stays light (Ruling 532) -------------------------------------------------------------

def test_emails_are_the_same_whatever_the_dark_mode(settings):
    from signups import messages
    from tests.test_email_html import DEFAULT_NOTE, KINDS, fixed_signup

    settings.LANGUAGE_CODE = "en"
    signup = fixed_signup()

    def built():
        cache.clear()
        return [(m.subject, m.body, m.html) for m in
                (messages.build_message(kind, signup, note=DEFAULT_NOTE) for kind in KINDS)]

    following = built()
    set_appearance(dark_mode="on")
    assert built() == following
    assert all('<meta name="color-scheme" content="light">' in html for _s, _b, html in following)


def test_the_programme_and_the_poster_stay_light(admin_client):
    from tests.factories import make_session

    session = make_session()
    set_appearance(accent="#a23b72", dark_mode="on")
    theme = current_theme()
    for path in ("/admin/signups/session/programme/", f"/admin/signups/session/{session.pk}/poster/"):
        html = admin_client.get(path, **EN).content.decode()
        assert f"<style>{theme.css_for_mode('light')}</style>" in html, path
        assert f"--bg:{theme.dark.bg};" not in html and 'data-mode="dark"' not in html, path


# --- print is always light, in every mode (Ruling 540) ----------------------------------------

# The default look's light colours, as every members' page ends its CSS with them.
PRINT = (
    "@media print{:root{color-scheme:light;--bg:#f7f5f0;--card:#ffffff;--text:#1b2327;"
    "--muted:#56636a;--border:#7b878c;--accent:#1f6f5c;--on-accent:#ffffff;--accent-edge:#1f6f5c;"
    "--link:#1f6f5c;--header:#ffffff;--on-header:#1b2327;--pattern:#d7e5e2;}}"
)


def test_with_print_reads_the_light_colours():
    assert with_print(BEFORE["auto"][2]) == BEFORE["auto"][2] + PRINT
    assert with_print(BEFORE["off"][2]) == BEFORE["off"][2] + PRINT


def on_paper(theme):
    light, second = theme.light, (
        f"--second:{theme.light.second};--on-second:{theme.light.on_second};"
        f"--second-edge:{theme.light.second_edge};" if theme.has_second else "")
    return (
        f"@media print{{:root{{color-scheme:light;--bg:{light.bg};--card:{light.card};"
        f"--text:{light.text};--muted:{light.muted};--border:{light.border};"
        f"--accent:{light.accent};--on-accent:{light.on_accent};--accent-edge:{light.edge};"
        f"--link:{light.link};--header:{light.header};--on-header:{light.on_header};"
        f"--pattern:{light.pattern};{second}}}}}"
    )


@pytest.mark.parametrize("stored", ["auto", "off", "on"])
@pytest.mark.parametrize("name", ["home", "session", "sent"])
def test_every_mode_prints_in_the_light_colours(client, stored, name):
    url = pages()[name]
    set_appearance(dark_mode=stored)
    css = inline_css(client.get(url, **EN).content.decode())
    assert css.endswith(PRINT)
    assert css.count("@media print") == 1


@pytest.mark.parametrize("stored", ["auto", "off", "on"])
def test_the_light_colours_for_paper_follow_the_look(client, stored):
    set_appearance(accent="#a23b72", second_colour="#e0a526", background="tinted", header="colour",
                   font="rounded", text_size="larger", dark_mode=stored)
    theme = current_theme()
    css = inline_css(client.get("/", **EN).content.decode())
    # After the fonts and the text size: the last word, so it wins on paper.
    assert css.endswith("}" + on_paper(theme))
    assert f"--second:{theme.light.second};" in on_paper(theme)
    assert css.index("@font-face") < css.index("@media print")


def test_the_previews_carry_no_print_colours(admin_client):
    set_appearance(dark_mode="on")
    for mode in ("light", "dark"):
        assert "@media print" not in inline_css(get_preview(admin_client, mode=mode))


def without_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def test_site_css_keeps_its_dark_rules_for_the_screen():
    css = without_comments(SITE_CSS.read_text(encoding="utf-8"))
    device = re.search(r"@media screen and \(prefers-color-scheme: dark\) \{\n(.*?)\n\}\n", css, re.S)
    forced = re.search(r"@media screen \{\n(.*?)\n\}\n", css, re.S)
    assert device and forced
    rest = css.replace(device.group(0), "").replace(forced.group(0), "")
    # Nothing dark is left outside the two screen-only blocks: on paper the status colours,
    # lines and pictures are the light ones.
    assert "prefers-color-scheme" not in rest and "data-mode" not in rest
    heads = re.findall(r"^\s*([^{}\n]+?)\s*\{", device.group(1), re.M)
    assert heads and all(head.startswith(':root:not([data-mode="light"])') for head in heads)
    heads = re.findall(r"^\s*([^{}\n]+?)\s*\{", forced.group(1), re.M)
    assert heads[0] == ":root:not([data-mode])"
    assert heads[1:] and all(head.startswith(':root[data-mode="dark"]') for head in heads[1:])
    assert ":root:not([data-mode]) { color-scheme: light dark; }" in forced.group(1)
    assert ':root[data-mode="dark"] .session-hero.is-cancelled { filter: grayscale(1) brightness(.85); }' in (
        forced.group(1))


def test_site_css_stays_within_the_caps():
    size = SITE_CSS.stat().st_size
    assert size <= 20200  # Ruling 540
    assert size <= 20_200  # test_cover_home's own cap


# --- the editor (Rulings 533, 534, 542, 543; 545a) ---------------------------------------------

def heading_paragraphs(html):
    return re.findall(r'<div class="appearance-preview[^"]*">\s*<p>(.*?)</p>', html, re.S)


SPAN = re.compile(r'<span class="pv pv-(\w+)( saved)?">(.*?)</span>')


def preview_headings(html):
    """Each preview's heading as the saved choice words it: a page preview's `.saved` span, the
    words shown without CSS `:has` and to a viewer (Ruling 3021); the email's plain words."""
    headings = []
    for heading in heading_paragraphs(html):
        saved = [words for _choice, mark, words in SPAN.findall(heading) if mark]
        assert len(saved) <= 1, heading
        headings.append(saved[0] if saved else heading)
    return headings


def heading_spans(html):
    """Each preview's heading as (choice, words, saved) spans; the email's has none."""
    return [[(choice, words, bool(mark)) for choice, mark, words in SPAN.findall(heading)]
            for heading in heading_paragraphs(html)]


@pytest.mark.parametrize("stored, light, dark", [
    ("auto", "Light mode", "Dark mode"),
    ("off", "Light mode", "Dark mode: shows the light page"),
    ("on", "Light mode: shows the dark page", "Dark mode"),
])
def test_the_preview_headings_say_which_mode_families_get(admin_client, client, stored, light, dark):
    set_appearance(dark_mode=stored)
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert preview_headings(html) == [light, dark, "Email"]
    # Both previews stay, light first, each asked for its own mode (Ruling 533).
    assert re.findall(r'data-preview-mode="(\w+)"', html) == ["light", "dark", "light"]
    from tests.test_appearance_admin import staff_client
    viewer = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert preview_headings(viewer) == [light, dark, "Email"]


def test_the_saved_words_follow_a_save(admin_client):
    # The words marked saved, shown where the form's choice cannot be read (Ruling 3021); in the
    # editor the form's choice shows its words at once (Ruling 542 superseded).
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(dark_mode="on"), **EN).status_code == 302
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert preview_headings(html) == ["Light mode: shows the dark page", "Dark mode", "Email"]


def test_a_failed_save_heads_the_previews_by_the_typed_choice(admin_client):
    # Ruling 545a: like the note and the first previews, the form's own value.
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="on", accent="nonsense"), **EN)
    assert response.status_code == 200
    assert preview_headings(response.content.decode()) == ["Light mode: shows the dark page", "Dark mode", "Email"]


# --- the headings follow the form's choice before saving (Rulings 3001, 3021) -------------------

TEMPLATE = Path(__file__).resolve().parent.parent / "theming/templates/admin/theming/appearance/change_form.html"
HEADINGS = {  # each page preview's words for each choice (Rulings 542, 656)
    "light": [("auto", "Light mode"), ("off", "Light mode"), ("on", "Light mode: shows the dark page")],
    "dark": [("auto", "Dark mode"), ("off", "Dark mode: shows the light page"), ("on", "Dark mode")],
}
# Right after the headings' own rule, outside the container block: at every width (Ruling 3021).
HEADING_RULES = [
    ".appearance-preview p{margin:0 0 .25rem;font-weight:600}",
    ".appearance-preview .pv:not(.saved){display:none}",
    *(rule for choice in ("auto", "off", "on") for rule in (
        f"#appearance_form:has(#id_dark_mode option[value={choice}]:checked) .appearance-preview .pv"
        "{display:none}",
        f"#appearance_form:has(#id_dark_mode option[value={choice}]:checked) .appearance-preview .pv-{choice}"
        "{display:inline}",
    )),
]


@pytest.mark.parametrize("stored", ["auto", "off", "on"])
def test_each_heading_holds_its_words_for_every_choice(admin_client, client, stored):
    """Every choice's words in each page preview's heading, the stored choice's marked saved;
    the email's heading is its own word. A viewer gets the same, with no select to follow."""
    from tests.test_appearance_admin import staff_client
    set_appearance(dark_mode=stored)
    expected = [[(choice, words, choice == stored) for choice, words in HEADINGS[mode]] for mode in ("light", "dark")]
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert heading_spans(html) == [*expected, []]
    assert heading_paragraphs(html)[2] == "Email"
    assert re.search(r'<select name="dark_mode"[^>]*id="id_dark_mode"', html)
    viewer = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert heading_spans(viewer) == [*expected, []]
    assert 'id="id_dark_mode"' not in viewer  # nothing for the rules to follow: the saved words


def test_after_a_failed_save_the_typed_choice_is_marked_saved(admin_client):
    set_appearance(dark_mode="off")
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="on", accent="nonsense"), **EN)
    assert response.status_code == 200
    spans = heading_spans(response.content.decode())
    assert [[choice for choice, _words, saved in heading if saved] for heading in spans] == [["on"], ["on"], []]


def test_the_form_s_choice_shows_its_words_by_css():
    """Ruling 3021: the saved words by default (and without `:has`); with the select's choice
    read by `:has`, that choice's words and no others. Hidden words are display:none, so screen
    readers read only the shown ones."""
    from tests.test_editor_sections import wide_rules
    template = TEMPLATE.read_text(encoding="utf-8")
    lines = template.split("\n")
    start = lines.index(HEADING_RULES[0])
    assert lines[start:start + len(HEADING_RULES)] == HEADING_RULES
    assert not any(rule in wide_rules(template) for rule in HEADING_RULES)
    assert template.count(":has(#id_dark_mode") == 6


def test_the_page_carries_the_heading_rules(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "\n".join(HEADING_RULES) in html


def test_an_earlier_look_names_always_dark(admin_client):
    from django.utils import timezone
    from datetime import timedelta

    from tests.test_earlier_looks import BASE, MODERN, labels
    from theming.models import EarlierLook

    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "dark_mode": "on"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "dark_mode": "off"}, used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**BASE, "dark_mode": "on"}, used_until=now - timedelta(hours=2))
    assert labels(admin_client) == [  # only what differs from the saved look (Ruling 4810, round 93)
        "Always dark",
        "Always light",
        "Forest · Always dark",  # dark mode is never part of a preset: it follows the name
    ]


def test_the_label_is_a_msgid_with_the_earlier_look_context():
    from theming.admin import _DIFFERENCES

    source = (Path(__file__).resolve().parent.parent / "theming/admin.py").read_text(encoding="utf-8")
    assert '"on": pgettext_lazy("earlier look", "Always dark"),' in source
    with translation.override("en"):
        assert str(_DIFFERENCES["dark_mode"]["on"]) == "Always dark"


def test_a_style_and_an_earlier_look_keep_always_dark(admin_client):
    from theming.models import EarlierLook, SavedStyle

    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="on", save_style_as="Night"), **EN)
    assert response.status_code == 302
    assert SavedStyle.objects.get().dark_mode == "on"
    admin_client.post(CHANGE_URL, form_data(dark_mode="auto"), **EN)
    assert list(EarlierLook.objects.values_list("dark_mode", flat=True)) == ["on"]
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    # The style's button and the earlier look's both put the choice back.
    assert html.count('data-dark_mode="on"') == 2
