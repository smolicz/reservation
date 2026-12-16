"""Round 68: compare with the saved look (Rulings 2401-2410; the builder check, 2421-2426, binds)."""
import re
from html import unescape
from pathlib import Path

import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, EN, staff_client
from tests.test_editor_sections import find, outline

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
WORDS = "Show the saved look"
SAID = "The previews show the saved look. Press again to see your changes."
BUTTON = re.compile(r'<button type="button" class="appearance-compare" aria-pressed="false" hidden>([^<]*)</button>')
LINE = re.compile(r'<p class="appearance-compare-said" hidden>([^<]*)</p>')


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def editor(client) -> str:
    from theming.models import Appearance
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def viewer(client) -> str:
    return editor(staff_client(client, "view_appearance"))


# --- the button and the line (Rulings 2401, 2402, 2405, 2406, 2410, 2424; plan task 1) ------------

@pytest.mark.django_db
def test_an_editor_gets_the_button_and_the_line_hidden_with_their_words(admin_client):
    html = editor(admin_client)
    [button] = BUTTON.findall(html)
    [line] = LINE.findall(html)
    assert unescape(button) == WORDS and unescape(line) == SAID
    assert html.count("appearance-compare-said") == 3  # the line and its two rules
    # Not a live region: the pressed state is what a screen reader says (Ruling 2405).
    assert not re.search(r'<p class="appearance-compare-said"[^>]*(aria-live|role=)', html)


@pytest.mark.django_db
def test_a_viewer_gets_neither(client):
    html = viewer(client)
    assert "appearance-compare" not in html.split("</style>")[-1]  # no element, only the rules
    assert WORDS not in html and SAID not in html
    assert "appearance-preview-tools" not in html.split("</style>")[-1]


@pytest.mark.django_db
def test_the_order_switch_button_line_note_row(admin_client):
    html = editor(admin_client)
    heading = html.index('<h2 id="appearance-previews-heading">')
    hint = html.index('<p class="appearance-pick-hint"')
    switch = html.index('id="appearance-page-switch"')
    button = BUTTON.search(html).start()
    line = LINE.search(html).start()
    note = html.index('<div class="appearance-dark-note"')
    row = html.index('<div class="appearance-preview-row">')
    assert heading < hint < switch < button < line < note < row
    # Round 65: the hint stays straight under the heading (test_point_at_the_preview.py).
    assert re.search(r'<h2 id="appearance-previews-heading">Preview</h2>\s*<p class="appearance-pick-hint" hidden>',
                     html)


@pytest.mark.django_db
def test_the_button_is_beside_the_switch_not_in_it(admin_client):
    """Ruling 2424: the switch's div keeps exactly its two buttons, and no new element carries
    its class. The button and the switch share a row of their own (Ruling 2450b)."""
    html = editor(admin_client)
    group = re.search(r'<div class="appearance-page-switch"[^>]*>(.*?)</div>', html, re.S).group(1)
    assert len(re.findall(r"<button[^>]*>", group)) == 2 and "appearance-compare" not in group
    assert html.count('class="appearance-page-switch"') == 1
    elements = outline(html)
    [(_s, switch, switch_at)] = find(elements, lambda node: node[1] == "appearance-page-switch")
    [(_b, button, button_at)] = find(elements, lambda node: "appearance-compare" in node[2])
    [(_t, tools, tools_at)] = find(elements, lambda node: "appearance-preview-tools" in node[2])
    assert tools[0] == "div" and switch_at[-1] == tools and button_at[-1] == tools
    assert switch not in button_at
    [(_l, _line, line_at)] = find(elements, lambda node: "appearance-compare-said" in node[2])
    [(_p, previews, _at)] = find(elements, lambda node: "appearance-previews" in node[2])
    assert previews in tools_at and previews in line_at and tools not in line_at
    assert len(find(elements, lambda node: node[0] == "iframe")) == 3


@pytest.mark.django_db
def test_the_button_posts_nothing(admin_client):
    """Ruling 2406: a plain button, with no name and no value, outside every field."""
    html = editor(admin_client)
    opening = re.search(r'<button[^>]*class="appearance-compare"[^>]*>', html).group(0)
    assert 'type="button"' in opening and " name=" not in opening and " value=" not in opening
    assert " form=" not in opening and " id=" not in opening


def test_the_button_looks_like_the_switchs_buttons_and_hides():
    """Ruling 2424: its class joins the switch buttons' rules, the pressed look and the focus
    ring included; every new element shown with display has its [hidden] rule."""
    template = TEMPLATE.read_text(encoding="utf-8")
    assert ".appearance-page-switch button,.appearance-compare{padding:.4rem .8rem;" in template
    assert ('.appearance-page-switch button[aria-pressed="true"],.appearance-compare[aria-pressed="true"]'
            "{border-width:3px;") in template
    assert (".appearance-page-switch button:focus-visible,.appearance-compare:focus-visible"
            "{outline:2px solid var(--body-fg);outline-offset:2px}") in template
    assert ".appearance-compare[hidden],.appearance-compare-said[hidden]{display:none}" in template
    assert ".appearance-preview-tools{display:flex;" in template
    # The switch keeps its own rules (Ruling 2424: no new element carries its class).
    assert ".appearance-page-switch{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:0 0 1rem}" \
        in template
    assert ".appearance-page-switch[hidden]{display:none}" in template


def test_each_new_sentence_has_a_translator_comment():
    template = TEMPLATE.read_text(encoding="utf-8")
    for words in (WORDS, SAID):
        at = template.index('{% translate "' + words + '" %}')
        # The comment ends the line before the one with the words (how makemessages reads it).
        assert re.search(r"\{# Translators: [^#]+ #\}$", template[:at].splitlines()[-2]), words


# --- the script's tag (Rulings 2407, 2424; plan task 2) -------------------------------------------

TAG = '<script src="/static/theming/compare.js" defer></script>'


@pytest.mark.django_db
def test_the_tag_follows_the_other_editor_scripts_for_an_editor(admin_client):
    html = editor(admin_client)
    head = html[:html.index("</head>")]
    assert html.count(TAG) == head.count(TAG) == 1
    assert head.index("/theming/appearance-admin.js") < head.index("/theming/look-code.js") \
        < head.index("/theming/look-mix.js") < head.index("/theming/pick.js") < head.index(TAG)
    # Three tests pick the first tag that names appearance-admin.js (Ruling 878).
    tags = re.findall(r"<script[^>]*>", html)
    first = next(tag for tag in tags if "appearance-admin.js" in tag)
    assert "data-picker-label" in first and tags.index(first) < tags.index(TAG.removesuffix("</script>"))


@pytest.mark.django_db
def test_a_viewer_gets_no_script(client):
    assert "compare.js" not in viewer(client)


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/admin/", "/admin/signups/session/add/", "/admin/auth/user/"])
def test_no_other_admin_page_links_it(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    assert "compare.js" not in response.content.decode()
