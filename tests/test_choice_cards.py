"""Round 94: choices you can see, and a feel in one click (Rulings 4901-4914; the builder check,
4921-4939, binds over them, and the main session's 4940-4943 over both; built 4960a...)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from django.core.cache import cache
from django.utils import translation
from django.utils.html import escape

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, staff_client
from tests.test_look_code import DEFAULT, DEFAULT_CODE
from tests.test_own_font import store_font
from tests.test_point_at_the_preview import two_months
from theming import look_code as look_code_module
from theming.forms import AppearanceForm
from theming.look_code import look_code
from theming.models import Appearance

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "theming/static/theming"
LOOK_CODE = STATIC / "look-code.js"
EDITOR_SCRIPT = STATIC / "appearance-admin.js"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
# The nine choices drawn as cards (Ruling 4901), in the form's order.
CARDS = ["background", "font", "heading_font", "heading_style", "corners", "card_style", "buttons", "pattern", "edge"]
CHOICE_LISTS = {name: list(values) for name, values in look_code_module.CHOICES.items()}


# --- the three scripts read radio groups (Rulings 4906, 4922; plan task 1) -------------------------

# look-code.js on a small fake page: the code's box, the paste box with its note, and the fields, the
# choices either selects (iterable, with options) or radio groups as form.elements gives them (a
# RadioNodeList: iterable, .length and .value, no options, no dispatchEvent; its radios fire).
PASTE = r"""
const vm = require("vm"), fs = require("fs");
const [script, start, widget, text] = process.argv.slice(1).map((a, i) => (i == 1 ? JSON.parse(a) : a));
const timers = [], events = [];
const node = (extra = {}) => ({
  textContent: "", dataset: {}, next: null, setAttribute() {},
  after(other) { other.next = this.next; this.next = other; other.parentNode = this.parentNode; },
  get nextElementSibling() { return this.next; }, ...extra,
});
const fire = (name, kind) => (event) => events.push([name, event.type, event.bubbles, kind]);
const select = (name, value, choices) => {
  const options = choices.map((v) => ({ value: v }));
  return node({ value, options, length: options.length, [Symbol.iterator]: () => options.values(), dispatchEvent: fire(name, "select") });
};
const group = (name, value, choices) => {
  const radios = choices.map((v) => ({ name, value: v, checked: v === value, dispatchEvent: fire(name, "radio") }));
  return Object.defineProperty(radios, "value", {
    get: () => radios.find((radio) => radio.checked)?.value ?? "",
    set: (v) => radios.some((radio) => radio.value === v) && radios.forEach((radio) => (radio.checked = radio.value === v)),
  });
};
const elements = {};
for (const [name, value] of Object.entries(start.look)) {
  const choices = start.choices[name];
  elements[name] = !choices ? node({ value, dispatchEvent: fire(name, "text") })
    : widget == "group" ? group(name, value, choices) : select(name, value, choices);
}
elements.apply_code = node({ value: "", setAttribute() {} });
elements.apply_code.after(node());
const form = { elements };
const input = node({ form, value: start.code, defaultValue: start.code, parentNode: node(), select() {},
  dataset: { lookFields: Object.keys(start.look).join(" "), copy: "C", copied: "D", select: "S",
             unsaved: "U", taken: "T", error: "E" } });
input.after(node());
vm.runInNewContext(fs.readFileSync(script, "utf8"), {
  document: { querySelector: (s) => (s === "input.look-code" ? input : null), createElement: () => node() },
  setTimeout: (fn, ms, ...args) => timers.push(() => fn(...args)), Event: class {
    constructor(type, init = {}) { this.type = type; this.bubbles = !!init.bubbles; } },
  navigator: {},
});
elements.apply_code.value = text;
elements.apply_code.oninput();
console.log(JSON.stringify({ values: Object.fromEntries(Object.entries(start.look).map(([n]) => [n, elements[n].value])),
  events, left: elements.apply_code.value }));
"""


def pasted(text, widget, look=DEFAULT):
    start = {"look": look, "code": look_code(look), "choices": CHOICE_LISTS}
    out = subprocess.run(["node", "-e", PASTE, str(LOOK_CODE), json.dumps(start), widget, text],
                         capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


PLAYFUL = {**DEFAULT, "accent": "#a23b72", "corners": "round", "card_style": "bold", "buttons": "bold",
           "edge": "wave", "pattern": "confetti", "header": "colour", "heading_font": "classic"}


@needs_node
@pytest.mark.parametrize("widget", ["select", "group"])
def test_a_pasted_code_fills_selects_and_radio_groups_alike(widget):
    """Ruling 4922: look-code.js read a pasted code's choices from ``.options``, and dispatched on
    the field; a radio group has neither. It now iterates the field, and a group's change is
    fired on its checked radio, bubbling, as a hand's would be; a text box still gets input."""
    found = pasted(look_code(PLAYFUL), widget)
    assert found["values"] == PLAYFUL and found["left"] == ""
    kind = "radio" if widget == "group" else "select"
    assert found["events"] == [[name, "input" if name in ("accent", "second_colour") else "change", True,
                                "text" if name in ("accent", "second_colour") else kind] for name in DEFAULT]


@needs_node
@pytest.mark.parametrize("widget", ["select", "group"])
def test_a_code_with_a_value_the_form_does_not_offer_changes_nothing(widget):
    code = look_code(PLAYFUL).replace("/wave/", "/zigzag/")
    found = pasted(code, widget)
    assert found["values"] == DEFAULT and found["events"] == [] and found["left"] == code


def test_the_three_scripts_read_a_field_as_a_list_of_its_choices():
    """Ruling 4922's exact patches: a select and a RadioNodeList both iterate their choices."""
    editor = EDITOR_SCRIPT.read_text(encoding="utf-8")
    assert "[...fields[name]].some((option) => option.value === value)" in editor
    assert ".options].some(" not in editor
    # One listener per event on the form for every look field, not one per field (a group has none).
    assert ('  for (const type of ["input", "change"]) {\n'
            '    form.addEventListener(type, (e) => looks.includes(e.target.name) && reloadSoon());\n'
            '  }\n') in editor
    assert "fields[name].addEventListener" not in editor
    mix = (STATIC / "look-mix.js").read_text(encoding="utf-8")
    assert "if (fields[name].length) options[name] = [...fields[name]].map((o) => o.value);" in mix
    dispatch = ('(own.options || !own.length ? own : [...own].find((r) => r.checked))'
                '.dispatchEvent(new Event(own.length ? "change" : "input", { bubbles: true }));')
    assert dispatch in mix
    code = LOOK_CODE.read_text(encoding="utf-8")
    assert "[...form.elements[n]].some((o) => o.value === v)" in code
    assert dispatch.replace("own", "field") in code


# --- the cards (Rulings 4901, 4903, 4921, 4934, 4943; plan task 2) -----------------------------------

def editor_html(client):
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def choices_of(name):
    with translation.override("en"):
        return [(value, str(label)) for value, label in Appearance._meta.get_field(name).choices]


def group_of(html, name):
    """The group's opening tag and its cards (a card holds no div)."""
    found = re.search(rf'(<div class="look-choices" id="id_{name}"[^>]*>)(.*?)</div>', html, re.S)
    assert found, name
    return found.groups()


def cards_of(html, name):
    """A group's cards as a select's options were read: (value, words), in order, and the value
    checked (Ruling 4932: the tests that read a select read the cards)."""
    _head, cards = group_of(html, name)
    found = re.findall(r'<label class="look-choice"(?: hidden)?><input type="radio" name="\w+" value="([^"]+)" required '
                       r'id="[^"]+"( checked)?>\s*<span class="look-sample" data-value="[^"]+" aria-hidden="true"></span>'
                       r'<span class="look-choice-name">([^<]*)</span></label>', cards)
    assert len(found) == cards.count("<label"), name
    [checked] = [value for value, mark, _words in found if mark]
    return [(value, words) for value, _mark, words in found], checked


def field_names(html):
    """The form's field names in the page's order, each once: a group's radios share theirs."""
    return list(dict.fromkeys(re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)))


def test_the_nine_choices_are_groups_of_cards_named_by_their_labels(admin_client):
    """Rulings 4901, 4921 and 4934, which reverses Ruling 566 for all nine: each choice is a
    ``radiogroup`` named by the admin's own label (an id, no ``for``), a card per choice holding its
    radio, its sample (hidden from screen readers) and its words, in the form's order; no select."""
    Appearance.load()
    html = editor_html(admin_client)
    assert re.findall(r'<div class="look-choices" id="id_(\w+)" data-field="\1"', html) == CARDS
    for name in CARDS:
        head, cards = group_of(html, name)
        assert f'role="radiogroup" aria-labelledby="id_{name}_label" tabindex="-1"' in head
        assert re.search(rf'<label class="required" id="id_{name}_label">[^<]+:</label>', html), name
        assert f'for="id_{name}"' not in html and f'<select name="{name}"' not in html
        choices = choices_of(name)
        values = [value for value, _label in choices]
        assert re.findall(rf'<label class="look-choice"(?: hidden)?><input type="radio" name="{name}" value="([^"]+)" '
                          rf'required id="id_{name}_\d+"(?: checked)?>', cards) == values
        assert re.findall(r'<span class="look-sample" data-value="([^"]+)" aria-hidden="true"></span>', cards) == values
        words = [escape(label) for value, label in choices if value != "own"]
        assert re.findall(r'<span class="look-choice-name">([^<]+)</span>', cards)[:len(words)] == words
        assert cards.count(" checked>") == 1, name
    assert not re.search(r'<input type="radio"[^>]*aria-describedby', html)


def test_the_help_describes_the_group_when_there_is_help(admin_client):
    """Ruling 4921: the help's id stays (the bound field gives an id for the label), and it describes
    the group, not each radio; a field without help has no ``aria-describedby``."""
    Appearance.load()
    html = editor_html(admin_client)
    helped = [name for name in CARDS if AppearanceForm.base_fields[name].help_text]
    assert helped == ["font", "heading_font", "heading_style", "card_style", "buttons", "pattern", "edge"]
    for name in CARDS:
        head, _cards = group_of(html, name)
        if name in helped:
            assert head.endswith(f' aria-describedby="id_{name}_helptext">')
            assert f'<div class="help" id="id_{name}_helptext">' in html
        else:
            assert "aria-describedby" not in head


def test_the_three_fields_the_preview_points_at_can_take_the_focus(admin_client):
    """pick.js focuses ``id_background``, ``id_card_style`` and ``id_heading_font`` (unchanged):
    the groups carry the ids and ``tabindex="-1"``."""
    Appearance.load()
    html = editor_html(admin_client)
    pick = (STATIC / "pick.js").read_text(encoding="utf-8")
    for name in ("background", "card_style", "heading_font"):
        assert f'"id_{name}"' in pick
        assert 'tabindex="-1"' in group_of(html, name)[0]


def test_the_own_card_is_there_but_hidden_without_a_file(admin_client):
    """Ruling 4943 (round 95's Ruling 5029): «Your own font» stays a radio, so a pasted code or a
    style can choose it, on a hidden card that says no file is stored."""
    Appearance.load()
    _head, cards = group_of(editor_html(admin_client), "heading_font")
    assert re.search(r'<label class="look-choice" hidden><input type="radio" name="heading_font" value="own" '
                     r'required id="id_heading_font_6">\s*<span class="look-sample" data-value="own" aria-hidden="true">'
                     r'</span><span class="look-choice-name">Your own font \(none uploaded\)</span></label>', cards)
    assert cards.count(" hidden>") == 1


def test_with_a_file_the_own_card_shows_and_is_chosen(admin_client):
    """Ruling 4943: with a stored font the card shows, under the words round 95 gives the choice, and
    is checked when the theme's choice is it; its sample is drawn in the stored font (the page's
    @font-face of round 95, under the family choices.css names)."""
    store_font(heading_font="own")
    html = editor_html(admin_client)
    _head, cards = group_of(html, "heading_font")
    assert re.search(r'<label class="look-choice"><input type="radio" name="heading_font" value="own" required '
                     r'id="id_heading_font_6" checked>\s*<span class="look-sample" data-value="own" aria-hidden="true">'
                     r'</span><span class="look-choice-name">Your own font</span></label>', cards)
    assert " hidden>" not in cards
    assert '@font-face{font-family:"Club headings";' in html
    css = (STATIC / "choices.css").read_text(encoding="utf-8")
    assert '.look-sample[data-value=own]::before{font-family:"Club headings",' in css


def test_a_value_this_version_does_not_know_shows_and_posts_the_first_card(admin_client):
    """As a select shows its first option for a value it does not have, and posts it: a radio group
    with none checked would post nothing, and the page could not be saved."""
    Appearance.load()
    Appearance.objects.update(corners="zigzag")
    cache.clear()
    _head, cards = group_of(editor_html(admin_client), "corners")
    assert re.findall(r'value="(\w+)" required id="id_corners_\d+" checked>', cards) == ["square"]


@pytest.mark.parametrize("name", CARDS)
def test_every_choice_of_a_card_field_is_saved_and_shown_chosen(admin_client, name):
    """The cards post the names and values the selects did (Ruling 4935): each choice saves, and the
    form drawn again checks it."""
    Appearance.load()
    for value, _label in choices_of(name):
        if value == "own":
            continue  # needs a file: the test before
        # A font for headings equal to the text's is saved as «Same as the text» (Ruling 311).
        other = {"font": "modern" if value == "classic" else "classic"} if name == "heading_font" else {}
        response = admin_client.post(CHANGE_URL, form_data(**{name: value, **other}))
        assert response.status_code == 302, (name, value)
        saved = Appearance.objects.get()
        assert getattr(saved, name) == value
        drawn = str(AppearanceForm(instance=saved)[name])
        assert re.findall(r'value="(\w+)" required id="id_\w+" checked>', drawn) == [value]


def test_a_viewer_reads_the_choices_as_words(client):
    """Ruling 4921: someone who may only look gets the admin's read-only words, as before; no cards,
    no choices.css, no feels."""
    Appearance.load()
    Appearance.objects.update(corners="round", card_style="bold")
    cache.clear()
    html = editor_html(staff_client(client, "view_appearance"))
    assert "look-choice" not in html and "choices.css" not in html
    assert "feel.js" not in html and "appearance-feel" not in html
    assert re.search(r'<div class="readonly">Round</div>', html)
    assert re.search(r'<div class="readonly">Bold</div>', html)


# --- the samples (Rulings 4905, 4924, 4937, 4942; plan task 3) ---------------------------------------

from hashlib import sha256  # noqa: E402

from tests.test_editor_sections import TEMPLATE, WIDE_SHA256, wide_rules  # noqa: E402
from theming.admin import _look_of  # noqa: E402
from theming.theme import theme_from  # noqa: E402
from theming.thumbs import choice_colours, look_thumb  # noqa: E402

CHOICES_CSS = STATIC / "choices.css"
LOOK = {**DEFAULT, "accent": "#1f6f5c"}


def colours_of(look):
    return dict(part.split(":", 1) for part in choice_colours(look).split(";"))


def thumb(look):
    return dict(part.split(":", 1) for part in look_thumb(look)["vars"].split(";"))


@pytest.mark.parametrize("look", [
    LOOK,
    {**LOOK, "second_colour": "#2f5d8a", "header": "second", "background": "glow", "corners": "round"},
    {**LOOK, "accent": "#b4462b", "dark_mode": "on", "background": "paper", "header": "colour"},
], ids=["plain", "second colour", "always dark"])
def test_the_samples_colours_are_the_pictures(look):
    """Ruling 4924: ``choice_colours`` is look_thumb's colours, renamed, for every variant a sample
    draws: each colour equals the one look_thumb gives for the same look; an always dark look's
    are the dark palette's (4937)."""
    found = colours_of(look)
    own = thumb(look)
    for name in ("bg", "card", "text", "line", "accent"):
        assert found[f"--lc-{name}"] == own[f"--thumb-{name}"]
    for background in Appearance.Background.values:
        assert found[f"--lc-bg-{background}"] == thumb({**look, "background": background})["--thumb-bg"]
    glow = thumb({**look, "background": "glow"})
    assert (found["--lc-glow-a"], found["--lc-glow-b"]) == (glow["--thumb-glow-a"], glow["--thumb-glow-b"])
    assert found["--lc-tint"] == thumb({**look, "buttons": "tinted"})["--thumb-fill"]
    for header in Appearance.Header.values:
        assert found[f"--lc-band-{header}"] == thumb({**look, "header": header})["--thumb-band"]
        theme = theme_from(Appearance(**{**look, "header": header}))
        assert found[f"--lc-pat-{header}"] == (theme.dark if look["dark_mode"] == "on" else theme.light).pattern
    # Without :has(), the saved choices: the band, its pattern, the edge's band and the corners.
    header = look["header"]
    assert found["--lc-band"] == found[f"--lc-band-{header}"] and found["--lc-pat"] == found[f"--lc-pat-{header}"]
    assert found["--lc-eb"] == found["--lc-band-second" if header == "second" else "--lc-band-colour"]
    assert found["--lc-r"] == {"square": "2px", "soft": "5px", "round": "9px"}[look["corners"]]
    assert all(re.fullmatch(r"#[0-9a-f]{6}|\d+px", value) for value in found.values()), found


def test_a_left_out_pattern_is_plain():
    """Ruling 4924: where the pages leave the pattern out (Ruling 264), its tone is the band's, so the
    sample draws a plain band, as the page does."""
    left_out = colours_of({**LOOK, "accent": "#cc00ff", "header": "colour", "pattern": "dots"})
    assert left_out["--lc-pat-colour"] == left_out["--lc-band-colour"]
    kept = colours_of({**LOOK, "header": "colour", "pattern": "dots"})
    assert kept["--lc-pat-colour"] != kept["--lc-band-colour"]


def test_the_colours_are_set_once_for_editors_outside_the_container_block(admin_client, client):
    """Ruling 4924: one rule on the groups, right after choices.css, which follows look-thumb.css;
    the container block of the wide editor is untouched (WIDE_SHA256 holds)."""
    Appearance.load()
    html = editor_html(admin_client)
    rule = f"<style>.look-choices{{ {choice_colours(_look_of(Appearance.objects.get()))} }}</style>"
    assert html.count(rule) == 1
    thumbs = html.index("theming/look-thumb.css")
    assert thumbs < html.index("theming/choices.css") < html.index(rule)
    template = TEMPLATE.read_text(encoding="utf-8")
    assert "look-choices" not in wide_rules(template)
    assert sha256(wide_rules(template).encode()).hexdigest() == WIDE_SHA256
    viewer = editor_html(staff_client(client, "view_appearance"))
    assert "--lc-" not in viewer


def test_choices_css_is_under_its_cap():
    """Ruling 4924: the built size rounded up to the next 100 (6,301 bytes), at most 6,500; with the
    own card shown while chosen (4961b) and the narrower cards (4961c), 6,389 bytes."""
    size = len(CHOICES_CSS.read_bytes())
    assert size <= 6_400


def test_choices_css_draws_with_the_thumbnails_fonts_and_holds_no_words():
    """Ruling 4924: no @font-face (look-thumb.css declares the four families and is untouched); no
    words in CSS, only «Aa» and «AA»; every picture it names exists."""
    css = CHOICES_CSS.read_text(encoding="utf-8")
    assert "@font-face" not in css
    thumbs = (STATIC / "look-thumb.css").read_text(encoding="utf-8")
    for family in ("Nunito", "Literata", "Figtree", "Atkinson Hyperlegible Next"):
        assert thumbs.count(f'@font-face{{font-family:"{family}";') == 1 and f'"{family}"' in css
    assert sorted(set(re.findall(r'content:"([^"]*)"', css))) == ["", "AA", "Aa"]
    for address in re.findall(r"url\(([^)]+)\)", css):
        if address != "x":  # the feature query's
            assert (STATIC / address).is_file(), address


# --- in Chromium (Rulings 4925, 4926, 4936, 4942, 4943) ------------------------------------------------

from tests.test_previews_follow_the_form import in_chromium as on_live_server  # noqa: E402
from tests.test_previews_follow_the_form import needs_chromium  # noqa: E402

OPEN = r"""
await page.goto(base + data.change);
await page.waitForFunction(() => document.querySelector(".appearance-picker"));  // the editor's script has run
"""
SIZES = OPEN + r"""
const seen = {};
for (const [width, height] of [[1280, 900], [390, 844], [320, 700]]) {
  await page.setViewportSize({ width, height });
  seen[width] = await page.evaluate(() => {
    const cards = [...document.querySelectorAll(".look-choice")].filter((card) => card.offsetParent)
      .map((card) => card.getBoundingClientRect());
    return { cards: cards.length, narrowest: Math.min(...cards.map((r) => r.width)),
             lowest: Math.min(...cards.map((r) => r.height)), tallest: Math.max(...cards.map((r) => r.height)),
             sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth };
  });
}
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_every_card_is_a_target_and_nothing_scrolls_sideways(live_server, admin_client):
    """Rulings 4925, 4936 and 4942: each card at least 44 x 44 px (the radio is 13 px, the card is
    its label) and at most 88 px tall; at 320 px the cards wrap and the page does not scroll sideways."""
    Appearance.load()
    seen = on_live_server(live_server, admin_client, SIZES, change=CHANGE_URL)
    for width, found in seen.items():
        assert found["cards"] == 36, width  # nine groups, the own font's card hidden
        assert found["narrowest"] >= 44 and found["lowest"] >= 44 and found["tallest"] <= 88, (width, found)
        assert found["sideways"] == 0, width


# Ruling 4961c, with tidy's visits: a wide one keeps a desktop's 15 px scrollbar, and "overlay"
# asks for none, as the harness above has it. Each group's rows of cards and its lowest card.
from tests.test_organisers_pages_tidy import DE as TIDY_DE  # noqa: E402
from tests.test_organisers_pages_tidy import EN as TIDY_EN  # noqa: E402
from tests.test_organisers_pages_tidy import in_chromium as visits_in_chromium  # noqa: E402
from tests.test_organisers_pages_tidy import site  # noqa: E402

ROWS_OF_CARDS = """() => [document.documentElement.clientWidth, ...[...document.querySelectorAll(".look-choices")].map((group) => {
  const cards = [...group.querySelectorAll(".look-choice")].filter((card) => card.offsetParent).map((card) => card.getBoundingClientRect());
  return [group.dataset.field, new Set(cards.map((r) => Math.round(r.top))).size, Math.min(...cards.map((r) => r.height))];
})]"""


@needs_chromium
def test_in_chromium_a_scrollbar_wraps_no_group_into_more_rows(admin_client):
    """Ruling 4961c: at 1280 px a desktop's scrollbar takes 13 px from each group's column (280 px
    of 293). The cards are narrow enough that no group wraps into more rows with it than without,
    in English and in German, and every card is still at least 44 px tall (4936)."""
    Appearance.load()
    sites = {lang: site(admin_client, [CHANGE_URL], headers) for lang, headers in (("en", TIDY_EN), ("de", TIDY_DE))}
    visits = [{"site": lang, "url": CHANGE_URL, "width": 1280, "measure": ROWS_OF_CARDS, **overlay}
              for lang in sites for overlay in ({}, {"overlay": True})]
    found = visits_in_chromium(sites, visits)
    for lang, (bar, none) in zip(sites, (found[:2], found[2:])):
        assert (bar[0], none[0]) == (1265, 1280), lang
        assert [group[:2] for group in bar[1:]] == [group[:2] for group in none[1:]], lang
        assert [group[0] for group in bar[1:]] == CARDS
        assert min(group[2] for group in bar[1:] + none[1:]) >= 44, lang
        # 12 rows of cards at most, as measured: the editor grows by about 500 px, within 4942's 600.
        assert sum(group[1] for group in bar[1:]) <= 12, (lang, bar)


KEYBOARD = OPEN + r"""
await page.setViewportSize({ width: 1280, height: 900 });
await page.evaluate(() => {
  window.changes = [];
  document.getElementById("appearance_form").addEventListener("change", (e) => changes.push(e.target.name + "=" + e.target.value));
});
const at = () => page.evaluate(() => {
  const own = document.activeElement, card = own.closest(".look-choice");
  return [own.name, own.value, own.checked, card && getComputedStyle(card).outline];
});
await page.focus("#id_text_size");
const seen = [];
for (const key of data.keys) {
  await page.keyboard.press(key);
  seen.push([key, ...(await at())]);
}
const asked = await settle(() => document.querySelector("iframe[data-preview-mode=light]").src.includes("corners=square"));
return { seen, changes: await page.evaluate(() => changes), asked: !!asked,
         tree: await page.locator("#id_corners").ariaSnapshot() };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_tab_reaches_the_chosen_card_and_the_arrows_choose(live_server, admin_client):
    """Ruling 4925: Tab from the field before lands on the checked card, Tab again on the next group's,
    Shift+Tab comes back; the arrows move and choose, wrapping, each step a change the previews
    follow; the focused card has a 2 px outline (4936). The group is named by the label, each radio
    by its words."""
    Appearance.load()
    Appearance.objects.update(corners="soft", card_style="bold")
    cache.clear()
    found = on_live_server(live_server, admin_client, KEYBOARD, change=CHANGE_URL,
                           keys=["Tab", "Tab", "Shift+Tab", "ArrowRight", "ArrowRight", "ArrowLeft", "ArrowDown"])
    ring = "rgb(51, 51, 51) solid 2px"
    assert [step[:4] for step in found["seen"]] == [
        ["Tab", "corners", "soft", True], ["Tab", "card_style", "bold", True], ["Shift+Tab", "corners", "soft", True],
        ["ArrowRight", "corners", "round", True], ["ArrowRight", "corners", "square", True],
        ["ArrowLeft", "corners", "round", True], ["ArrowDown", "corners", "square", True]]
    assert {step[4] for step in found["seen"]} == {ring}
    assert found["changes"] == ["corners=round", "corners=square", "corners=round", "corners=square"]
    assert found["asked"]
    assert found["tree"] == ('- radiogroup "Corners:":\n  - radio "Square" [checked]\n  - text: Square\n'
                             '  - radio "Soft"\n  - text: Soft\n  - radio "Round"\n  - text: Round')


OWN_SKIPPED = OPEN + r"""
await page.focus("#id_heading_font input:checked");
const seen = [];
for (let i = 0; i < 8; i++) {
  await page.keyboard.press("ArrowRight");
  seen.push(await page.evaluate(() => document.activeElement.value));
}
await page.keyboard.press("y");
const typed = await page.evaluate(() => document.querySelector("#id_heading_font input:checked").value);
return { seen, typed, tree: await page.locator("#id_heading_font").ariaSnapshot() };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_without_a_file_the_own_card_cannot_be_reached(live_server, admin_client):
    """Ruling 4943, replacing round 95's typed-letter case (Ruling 5061b): a hidden card's radio is
    neither focused nor chosen by the arrows, nor by a typed letter, and is not in the tree."""
    store_font(None, kind="", name="", heading_font="classic")
    found = on_live_server(live_server, admin_client, OWN_SKIPPED, change=CHANGE_URL)
    assert found["seen"] == ["modern", "legible", "same", "standard", "rounded", "classic", "modern", "legible"]
    assert found["typed"] == "legible"
    assert "own" not in found["tree"].lower()


OWN_CHOSEN = OPEN + r"""
const own = () => page.evaluate(() => {
  const radio = document.querySelector("#id_heading_font input[value=own]");
  return [radio.checked, !!radio.closest(".look-choice").offsetParent];
});
await page.fill("#id_apply_code", data.code);
await settle(() => document.querySelector("#id_heading_font input[value=own]").checked);
const pasted = [...(await own()), await page.locator("#id_heading_font").ariaSnapshot()];
await page.focus("#id_heading_font input:checked");
await page.keyboard.press("ArrowRight");
const moved = [await page.evaluate(() => document.activeElement.value), ...(await own())];
await page.keyboard.press("ArrowLeft");
return { pasted, moved, back: await page.evaluate(() => document.activeElement.value),
         tree: await page.locator("#id_heading_font").ariaSnapshot() };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_the_own_card_shows_while_it_is_the_chosen_one(live_server, admin_client):
    """Ruling 4961b: without a file, a pasted code with the own font checks the hidden card's radio;
    the card then shows, checked and named by its words, so the group shows its choice. Once an arrow
    key moves off it, it is hidden again and the arrows skip it."""
    store_font(None, kind="", name="", heading_font="classic")
    code = look_code({**_look_of(Appearance.objects.get()), "heading_font": "own"})
    found = on_live_server(live_server, admin_client, OWN_CHOSEN, change=CHANGE_URL, code=code)
    checked, shown, tree = found["pasted"]
    assert checked and shown
    assert '- radio "Your own font (none uploaded)" [checked]' in tree
    assert found["moved"] == ["same", False, False]
    assert found["back"] == "legible" and "own" not in found["tree"].lower()


PICKED = OPEN + r"""
await page.setViewportSize({ width: 1280, height: 900 });
const light = await page.$("iframe[data-preview-mode=light]");
const frame = await light.contentFrame();
await frame.waitForSelector("#pick-box", { state: "attached" });
const at = await frame.evaluate(() => {
  const card = document.querySelector(".spotlight-card");
  card.scrollIntoView({ block: "center", behavior: "instant" });
  const r = card.getBoundingClientRect();
  return [r.left + r.width / 2, r.top + 8];
});
const own = await light.boundingBox();
const focused = () => page.evaluate(() => [document.activeElement.name, document.activeElement.value, document.activeElement.checked]);
const asked = (part) => settle((part) => document.querySelector("iframe[data-preview-mode=light]").src.includes(part), part);
const seen = {};
await page.mouse.click(own.x + at[0], own.y + at[1]);
await settle(() => document.activeElement?.name == "card_style");
seen.picked = await focused();
await page.keyboard.press("ArrowRight");
seen.picked.push(...(await focused()), !!(await asked("card_style=outline")));
await page.click("#id_corners_label");
seen.label = await focused();
await page.keyboard.press("ArrowRight");
seen.label.push(...(await focused()), !!(await asked("corners=round")));
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_a_click_in_the_preview_or_on_a_label_focuses_the_chosen_card(live_server, admin_client):
    """Ruling 4961e: a click on the cards in a preview goes to the group's chosen card, not to the
    group, so the arrow keys choose (they scrolled the page) and the previews follow; a click on a
    group's label («Corners:»), which did nothing, does the same."""
    two_months()
    Appearance.load()
    found = on_live_server(live_server, admin_client, PICKED, change=CHANGE_URL)
    assert found["picked"] == ["card_style", "soft", True, "card_style", "outline", True, True]
    assert found["label"] == ["corners", "soft", True, "corners", "round", True, True]


FORCED = OPEN + r"""
await page.emulateMedia({ forcedColors: "active" });
return page.evaluate(() => {
  const border = (selector) => getComputedStyle(document.querySelector(selector).closest(".look-choice")).borderTopColor;
  const sample = document.querySelector("#id_background [data-value=plain]");
  return { checked: border("#id_corners input:checked"), other: border("#id_corners input:not(:checked)"),
           weight: getComputedStyle(document.querySelector("#id_corners input:checked + .look-sample + .look-choice-name")).fontWeight,
           adjust: getComputedStyle(sample).forcedColorAdjust, sample: getComputedStyle(sample).backgroundColor };
});
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_forced_colours_keep_the_chosen_card_and_the_samples(live_server, admin_client):
    """Ruling 4925: in forced colours the chosen card's border is the system's highlight, unlike the
    others', its name bold; the samples keep the club's colours."""
    Appearance.load()
    found = on_live_server(live_server, admin_client, FORCED, change=CHANGE_URL)
    assert found["checked"] != found["other"] and found["weight"] == "700"
    plain = colours_of(_look_of(Appearance.objects.get()))["--lc-bg-plain"]
    assert found["adjust"] == "none"
    assert found["sample"] == "rgb({}, {}, {})".format(*(int(plain[i:i + 2], 16) for i in (1, 3, 5)))


BACK = OPEN + r"""
const light = () => page.evaluate(() => new URL(document.querySelector("iframe[data-preview-mode=light]").src).searchParams.get("corners"));
const before = await light();
// Back puts a radio back checked without an event; the pageshow handler tells the rest.
await page.evaluate(() => { document.getElementById("id_corners_2").checked = true; });
const still = await light();
await page.evaluate(() => dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true })));
await settle(() => document.querySelector("iframe[data-preview-mode=light]").src.includes("corners=round"));
return [before, still, await light()];
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_a_card_chosen_before_back_reaches_the_previews(live_server, admin_client):
    """Ruling 4926: a radio unlike the page as sent gets a change on pageshow (Ruling 1343's loop,
    unchanged), so the previews show the card the page shows after Back."""
    Appearance.load()
    assert on_live_server(live_server, admin_client, BACK, change=CHANGE_URL) == ["soft", "soft", "round"]


FACES = OPEN + r"""
const first = () => page.evaluate(() => [...document.querySelectorAll("#id_font .look-sample, #id_heading_font .look-sample")]
  .map((sample) => [sample.dataset.value, getComputedStyle(sample, "::before").fontFamily.split(",")[0]]));
const before = await first();
await page.click("#id_font [value=classic] + .look-sample");
const same = await page.evaluate(() => getComputedStyle(document.querySelector("#id_heading_font [data-value=same]"), "::before").fontFamily.split(",")[0]);
return { before, same };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_each_font_card_shows_aa_in_its_face(live_server, admin_client):
    """Ruling 4924: «Aa» in each face, from look-thumb.css's families; «Same as the text» in the text
    font chosen, following a click on another."""
    Appearance.load()
    found = on_live_server(live_server, admin_client, FACES, change=CHANGE_URL)
    faces = {"standard": "system-ui", "rounded": "Nunito", "classic": "Literata", "modern": "Figtree",
             "legible": '"Atkinson Hyperlegible Next"'}  # Chromium quotes a family name of several words
    assert found["before"] == [[value, faces[value]] for value in faces] + [["same", "system-ui"]] + [
        [value, faces[value]] for value in faces] + [["own", '"Club headings"']]
    assert found["same"] == "Literata"


# --- «Feel» (Rulings 4907-4911, 4927-4930, 4941; plan task 4) -----------------------------------------

from theming.presets import FEEL_FIELDS, FEELS, feel_of  # noqa: E402

FEEL_JS = STATIC / "feel.js"
OWN = {"corners": "soft", "card_style": "outline", "buttons": "tinted", "edge": "curve", "pattern": "waves"}
FEEL_VALUES = {feel["key"]: {name: feel[name] for name in FEEL_FIELDS} for feel in FEELS}


def test_the_four_feels_set_the_five_shapes_with_real_values():
    """Rulings 4908 and 4927: four sets, each the five fields with values the form offers; bold
    buttons only with bold cards (Ruling 3939); no two alike, and none sets anything else."""
    assert FEEL_FIELDS == ("corners", "card_style", "buttons", "edge", "pattern")
    assert [feel["key"] for feel in FEELS] == ["calm", "friendly", "playful", "sporty"]
    with translation.override("en"):
        assert [str(feel["label"]) for feel in FEELS] == ["Calm", "Friendly", "Playful", "Sporty"]
    for feel in FEELS:
        assert set(feel) == {"key", "label", *FEEL_FIELDS}
        for name in FEEL_FIELDS:
            assert feel[name] in [value for value, _label in choices_of(name)], (feel["key"], name)
        assert feel["buttons"] != "bold" or feel["card_style"] == "bold"
        assert feel_of({**DEFAULT, **feel}) is feel
    assert len({tuple(values.values()) for values in FEEL_VALUES.values()}) == 4
    assert feel_of({**DEFAULT, **OWN}) is None
    assert FEEL_VALUES == {
        "calm": {"corners": "square", "card_style": "outline", "buttons": "filled", "edge": "straight", "pattern": "none"},
        "friendly": {"corners": "soft", "card_style": "soft", "buttons": "filled", "edge": "curve", "pattern": "dots"},
        "playful": {"corners": "round", "card_style": "bold", "buttons": "bold", "edge": "wave", "pattern": "confetti"},
        "sporty": {"corners": "square", "card_style": "bold", "buttons": "bold", "edge": "slant", "pattern": "none"}}


def test_the_feel_row_follows_the_saved_looks_with_a_picture_each(admin_client):
    """Rulings 4909, 4928 and 4960f: after «Recently used», directly above «Try a new look», in a section
    of its own: a heading, one line of help naming the edge as its field is named, and the four sets,
    each pictured on the saved look with its five; «As before» last, hidden, with no picture. Hidden
    until feel.js runs, which is linked after look-mix.js for editors (4930)."""
    Appearance.load()
    html = editor_html(admin_client)
    feel = re.search(r'\n</section>\n<section class="appearance-presets appearance-feel" aria-labelledby="appearance-feel-heading" '
                     r'hidden>\n(.*?)\n  </div>\n</section>\n<section class="appearance-presets look-mix" '
                     r'aria-labelledby="look-mix-heading"', html, re.S)
    assert feel, "a section of its own right after the saved looks' and right above «Try a new look»"
    assert html.index('id="appearance-presets"') < feel.start()
    assert html.index("</section>", html.index('id="appearance-presets"')) == feel.start() + 1
    row = feel.group(1)
    assert '<h2 id="appearance-feel-heading">Feel</h2>' in row
    # The pages draw the pattern on a light header too: only the edge needs a coloured one (Ruling 4961d).
    assert ('<p class="help" id="appearance-feel-help">Corners, cards, buttons, the header\'s edge and pattern '
            "in one click. Each can still be changed on its own below. The edge shows with a coloured "
            "header.</p>") in row
    assert ('<div class="appearance-preset-row" role="group" aria-labelledby="appearance-feel-heading" '
            'aria-describedby="appearance-feel-help">') in row
    found = re.findall(r'<button type="button" class="appearance-preset appearance-feel-set" aria-pressed="false" '
                       r'data-corners="(\w+)" '
                       r'data-card_style="(\w+)" data-buttons="(\w+)" data-edge="(\w+)" data-pattern="(\w+)">\s*'
                       r'<span class="look-thumb ([^"]*)" style="([^"]*)" aria-hidden="true">.*?</span></span></span>'
                       r'(\w+)\n    </button>', row, re.S)
    saved = _look_of(Appearance.objects.get())
    expected = []
    for feel_set in FEELS:
        drawn = look_thumb({**saved, **{name: feel_set[name] for name in FEEL_FIELDS}})
        expected.append((*(feel_set[name] for name in FEEL_FIELDS), drawn["classes"], drawn["vars"], feel_set["key"].title()))
    assert found == expected
    assert row.endswith('<button type="button" class="appearance-preset appearance-feel-set" aria-pressed="false" '
                        'hidden>As before</button>')
    assert 'data-accent' not in row  # the ready-made styles' handler leaves them alone
    mix = html.index('src="/static/theming/look-mix.js" defer></script>')
    assert html.index('<script src="/static/theming/feel.js" defer></script>') > mix


def test_feel_js_is_under_its_cap():
    """Ruling 4930: the built size rounded up to the next 100, at most 2,100; Ruling 4961a lets the
    one sync after a press take it to 2,200 (2,197 bytes)."""
    assert len(FEEL_JS.read_bytes()) <= 2_200


# feel.js on a small fake page: the row with its five buttons, and the form, whose five fields are
# selects or radio groups (RadioNodeList stand-ins, as in look-code.js's harness above); events on a
# radio or a select bubble to the form's listeners.
FEEL_PAGE = r"""
const vm = require("vm"), fs = require("fs");
const [script, input] = process.argv.slice(1);
const { start, choices, widget, sets, steps, missing } = JSON.parse(input);
const timers = [], writes = [], listeners = {}, globals = {};
const fire = (event) => (listeners[event.type] || []).forEach((fn) => fn(event));
class Event { constructor(type, init = {}) { this.type = type; this.bubbles = !!init.bubbles; } preventDefault() { this.prevented = true; } }
const dispatcher = (target) => (event) => { event.target = target; writes.push([target.name, target.value]); if (event.bubbles) fire(event); };
const select = (name, value, options) => {
  const own = { name, value, options: options.map((v) => ({ value: v })) };
  own.dispatchEvent = dispatcher(own);
  return own;
};
const group = (name, value, options) => {
  const radios = options.map((v) => ({ name, value: v, type: "radio", checked: v === value }));
  radios.forEach((radio) => (radio.dispatchEvent = dispatcher(radio)));
  return Object.defineProperty(radios, "value", {
    get: () => radios.find((radio) => radio.checked)?.value ?? "",
    set: (v) => radios.some((radio) => radio.value === v) && radios.forEach((radio) => (radio.checked = radio.value === v)),
  });
};
const elements = {};
for (const [name, value] of Object.entries(start)) {
  if (!missing.includes(name)) elements[name] = (widget == "group" ? group : select)(name, value, choices[name]);
}
const form = { elements, addEventListener: (type, fn) => (listeners[type] ||= []).push(fn) };
const button = (dataset, hidden = false) => {
  const own = { dataset, hidden, attrs: {}, clicks: [], setAttribute(k, v) { this.attrs[k] = String(v); },
                addEventListener(type, fn) { this.clicks.push(fn); } };
  return own;
};
const buttons = [...sets.map((set) => button(set)), button({}, true)];
// Every value given to «As before»'s hidden, to see that a press shows its end state only.
const hides = [];
let shown = true;
Object.defineProperty(buttons.at(-1), "hidden", { get: () => shown, set: (v) => hides.push((shown = v)) });
const row = { hidden: true, querySelectorAll: () => buttons };
vm.runInNewContext(fs.readFileSync(script, "utf8"), {
  document: { getElementById: (id) => (id === "appearance_form" ? form : null), querySelector: (s) => (s === ".appearance-feel" ? row : null) },
  setTimeout: (fn) => timers.push(fn), Event, addEventListener: (type, fn) => (globals[type] = fn), Object,
});
const flush = () => { while (timers.length) timers.shift()(); };
const look = () => Object.fromEntries(Object.keys(start).filter((n) => elements[n]).map((n) => [n, elements[n].value]));
const state = () => ({ look: look(), pressed: buttons.map((b) => b.attrs["aria-pressed"]), back: !buttons.at(-1).hidden,
                       writes: writes.splice(0), hides: hides.splice(0) });
const seen = [{ row: !row.hidden, ...state() }];
for (const [what, ...args] of steps) {
  if (what == "press") buttons[args[0]].clicks.forEach((fn) => fn());
  if (what == "back") buttons.at(-1).clicks.forEach((fn) => fn());
  if (what == "hand") for (const [name, value] of Object.entries(args[0])) {
    elements[name].value = value;
    (elements[name].options ? elements[name] : [...elements[name]].find((r) => r.checked)).dispatchEvent(new Event("change", { bubbles: true }));
  }
  if (what == "quiet") for (const [name, value] of Object.entries(args[0])) elements[name].value = value;  // no event
  if (what == "click") fire(new Event("click", { bubbles: true }));
  if (what == "pageshow") globals.pageshow();
  if (what == "key") {
    const event = new Event("keydown", { bubbles: true });
    Object.assign(event, { key: args[0], target: { type: args[1] } });
    fire(event);
    seen.push({ prevented: !!event.prevented });
    continue;
  }
  flush();
  seen.push(state());
}
console.log(JSON.stringify(seen));
"""


def feel_steps(steps, widget="group", start=None, missing=()):
    data = {"start": {**DEFAULT, **(start or OWN)}, "choices": CHOICE_LISTS, "widget": widget, "missing": list(missing),
            "sets": [{name: feel[name] for name in FEEL_FIELDS} for feel in FEELS], "steps": steps}
    data["start"] = {name: data["start"][name] for name in FEEL_FIELDS}
    out = subprocess.run(["node", "-e", FEEL_PAGE, str(FEEL_JS), json.dumps(data)], capture_output=True, text=True,
                         timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


NONE_PRESSED = ["false"] * 5
PLAYFUL_PRESSED = ["false", "false", "true", "false", "false"]


@needs_node
@pytest.mark.parametrize("widget", ["group", "select"])
def test_a_feel_writes_its_five_as_by_hand_and_shows_pressed(widget):
    """Rulings 4910 and 4930: the row shows once the script runs; a press writes each of the five
    that differs, with a bubbling change on the chosen radio (or the select), and shows the set
    pressed; «As before» appears, not pressed."""
    first, pressed = feel_steps([["press", 2]], widget)
    assert first["row"] and first["pressed"] == NONE_PRESSED and not first["back"]
    assert pressed["look"] == FEEL_VALUES["playful"] and pressed["pressed"] == PLAYFUL_PRESSED
    assert pressed["back"]
    assert pressed["writes"] == [[name, FEEL_VALUES["playful"][name]] for name in FEEL_FIELDS
                                 if OWN[name] != FEEL_VALUES["playful"][name]]


@needs_node
def test_a_look_that_is_a_feel_shows_it_pressed_and_a_second_press_writes_nothing():
    first, again = feel_steps([["press", 0]], start=FEEL_VALUES["calm"])
    assert first["pressed"] == ["true", "false", "false", "false", "false"] and not first["back"]
    assert again["writes"] == [] and again["pressed"] == first["pressed"]


@needs_node
def test_as_before_puts_back_the_latest_own_combination_and_stays():
    """Ruling 4911: the five as they were before the first press, whatever sets came after; pressed
    while the form equals them, and still there. A change by hand, then a press, replaces them."""
    mixed = {**OWN, "corners": "round"}
    _first, playful, sporty, back, hand, friendly, again = feel_steps(
        [["press", 2], ["press", 3], ["back"], ["hand", {"corners": "round"}], ["press", 1], ["back"]])
    assert (playful["look"], sporty["look"]) == (FEEL_VALUES["playful"], FEEL_VALUES["sporty"])
    assert back["look"] == OWN and back["back"] and back["pressed"] == NONE_PRESSED[:4] + ["true"]
    assert hand["look"] == mixed and not hand["back"]  # neither the kept five nor the last set's
    assert friendly["back"] and again["look"] == mixed and again["pressed"][4] == "true"


@needs_node
def test_as_before_hides_while_the_form_is_neither_and_comes_back():
    """Ruling 4929, sequence C: «Try» changes the shapes, a set is pressed, «Zurück» writes the shapes
    from before «Try» (here by hand): the form equals neither the kept five nor the set, so «As
    before» hides, and shows again once the form is the set's again."""
    tried = {**OWN, "edge": "slant", "pattern": "none"}
    _first, try_, playful, zurueck, again = feel_steps(
        [["hand", tried], ["press", 2], ["hand", OWN], ["hand", FEEL_VALUES["playful"]]])
    assert not try_["back"] and playful["back"] and not zurueck["back"]
    assert again["back"] and again["pressed"] == PLAYFUL_PRESSED


@needs_node
@pytest.mark.parametrize("widget", ["group", "select"])
def test_a_press_shows_as_before_only_in_its_end_state(widget):
    """Ruling 4961a: a press writes the five one at a time, and each change ran the sync at once;
    halfway the form was neither the kept five nor the last feel, so «As before» was hidden under
    the focus. The sync now waits for the five and runs once after them: «As before» is given its
    end state only, shown, with the five written."""
    _first, playful, back = feel_steps([["press", 2], ["back"]], widget)
    assert playful["hides"] == [False] and len(playful["writes"]) == 5
    assert back["hides"] == [False] and back["look"] == OWN and back["pressed"][4] == "true"
    assert len(back["writes"]) == 5


@needs_node
def test_the_press_follows_a_change_with_no_event_after_a_click_and_after_back():
    """Ruling 4930: a ready-made style sets the corners with no event, and Back puts values back
    without one: the pressed set follows after any click in the form and on pageshow."""
    _first, quiet, clicked, quiet_again, shown = feel_steps(
        [["quiet", FEEL_VALUES["sporty"]], ["click"], ["quiet", OWN], ["pageshow"]])
    assert quiet["pressed"] == NONE_PRESSED
    assert clicked["pressed"] == ["false", "false", "false", "true", "false"]
    assert shown["pressed"] == NONE_PRESSED


@needs_node
def test_enter_on_a_card_is_stopped_even_without_the_five_fields():
    """Rulings 4923 and 4941: Enter on a radio would submit (save) the page; the guard comes before
    the check for the five fields, and leaves other keys and other fields alone. Without the five
    nothing else runs and the row stays hidden."""
    found = feel_steps([["key", "Enter", "radio"], ["key", " ", "radio"], ["key", "Enter", "text"]],
                       missing=["edge"])
    assert not found[0]["row"] and found[0]["pressed"] == [None] * 5
    assert [step["prevented"] for step in found[1:]] == [True, False, False]
    source = FEEL_JS.read_text(encoding="utf-8")
    guard = 'form.addEventListener("keydown", (e) => e.key == "Enter" && e.target.type == "radio" && e.preventDefault());'
    assert source.index(guard) < source.index("if (!NAMES.every(")


FEEL_IN_CHROMIUM = OPEN + r"""
const NAMES = ["corners", "card_style", "buttons", "edge", "pattern"];
const state = () => page.evaluate((names) => ({
  five: names.map((name) => document.getElementById("appearance_form").elements[name].value),
  row: !document.querySelector(".appearance-feel").hidden,
  buttons: [...document.querySelectorAll(".appearance-feel button")].map((b) => [b.textContent.trim(), b.getAttribute("aria-pressed"), b.hidden]),
}), NAMES);
const feel = (name) => page.locator(".appearance-feel button", { hasText: name }).click();
const seen = { start: await state() };
await feel("Playful");
seen.playful = await state();
seen.asked = !!(await settle(() => /corners=round.*edge=wave/.test(document.querySelector("iframe[data-preview-mode=light]").src)));
await feel("As before");
seen.back = await state();
await feel("Playful");
await page.check("#look-mix-shapes");
await page.locator(".look-mix button", { hasText: "Try a new look" }).click();
await page.waitForTimeout(100);
seen.tried = await state();
await page.locator("#appearance-presets button[data-accent]").first().click();
await page.waitForTimeout(100);
seen.style = await state();
// Enter on a chosen card: no submit, the page stays (saving leads back to this address).
await page.evaluate(() => {
  window.stayed = true;
  document.getElementById("appearance_form").addEventListener("submit", () => (window.sent = true));
});
await page.focus("#id_corners input:checked");
const left = page.waitForNavigation({ timeout: 1500 }).then(() => true, () => false);
await page.keyboard.press("Enter");
seen.enter = [await left, ...(await page.evaluate(() => [!!window.sent, !!window.stayed]))];
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_a_feel_sets_five_and_as_before_brings_them_back(live_server, admin_client):
    """Rulings 4910, 4911, 4929 and 4941 in the editor: a press sets the five and the previews
    follow; «As before» brings the five back and stays, pressed; «Try» with the shapes kept leaves
    the set; a ready-made style's corners leave none pressed; Enter on a card does not save."""
    Appearance.load()
    Appearance.objects.update(header="colour", **OWN)
    cache.clear()
    seen = on_live_server(live_server, admin_client, FEEL_IN_CHROMIUM, change=CHANGE_URL)
    names = ["Calm", "Friendly", "Playful", "Sporty", "As before"]
    own, playful = list(OWN.values()), list(FEEL_VALUES["playful"].values())
    assert seen["start"] == {"five": own, "row": True, "buttons": [[name, "false", name == "As before"] for name in names]}
    assert seen["playful"]["five"] == playful and seen["asked"]
    assert seen["playful"]["buttons"] == [[name, str(name == "Playful").lower(), False] for name in names]
    assert seen["back"]["five"] == own
    assert seen["back"]["buttons"] == [[name, str(name == "As before").lower(), False] for name in names]
    assert seen["tried"]["five"] == playful and seen["tried"]["buttons"][2] == ["Playful", "true", False]
    assert seen["style"]["five"][0] == "soft" and [b[1] for b in seen["style"]["buttons"][:4]] == ["false"] * 4
    assert seen["enter"] == [False, False, True]


AS_BEFORE_KEEPS_THE_FOCUS = OPEN + r"""
await page.locator(".appearance-feel button", { hasText: "Playful" }).click();  // keeps the form's own five
await page.focus(".appearance-feel button:last-child");
await page.evaluate(() => {
  const back = document.querySelector(".appearance-feel button:last-child");
  window.seen = [];
  back.addEventListener("blur", () => seen.push("blur"));
  new MutationObserver(() => seen.push("hidden " + back.hidden)).observe(back, { attributeFilter: ["hidden"] });
});
await page.keyboard.press("Enter");
const after = await page.evaluate(() => [document.activeElement.textContent.trim(),
  document.activeElement.getAttribute("aria-pressed"), seen,
  ["corners", "card_style", "buttons", "edge", "pattern"].map((name) => document.getElementById("appearance_form").elements[name].value)]);
await page.keyboard.press("Tab");
return { after, next: await page.evaluate(() => document.activeElement.textContent.trim()) };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_as_before_keeps_the_focus(live_server, admin_client):
    """Ruling 4961a: Enter on «As before» writes the five and the button keeps the focus, pressed;
    it is never hidden on the way, so no blur, and the next Tab goes on from it to the control after
    the row («Try a new look»), not from the top of the page."""
    Appearance.load()
    Appearance.objects.update(header="colour", **OWN)
    cache.clear()
    found = on_live_server(live_server, admin_client, AS_BEFORE_KEEPS_THE_FOCUS, change=CHANGE_URL)
    assert found["after"] == ["As before", "true", [], list(OWN.values())]
    assert found["next"] == "Try a new look"


# --- an earlier look in a feel (Ruling 4931; plan task 5) ----------------------------------------------

from datetime import timedelta  # noqa: E402

from django.utils import timezone  # noqa: E402

from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_earlier_looks import BASE, MODERN, labels  # noqa: E402
from theming.models import EarlierLook  # noqa: E402

BERRY_LOOK = {**BASE, "accent": "#a23b72", "background": "tinted", "font": "rounded", "corners": "round",
              "header": "colour"}  # the Berry preset's seven


def earlier(*looks):
    now = timezone.now()
    for hours, values in enumerate(looks):
        EarlierLook.objects.create(**values, used_until=now - timedelta(hours=hours))


def test_an_earlier_look_in_a_feel_names_the_feel_once(admin_client):
    """Ruling 4931: a row whose five shapes are a feel's, one of them apart from the saved look, says
    «Feel: Playful» once, where the corners would be named, and it counts as one of the settings
    named, of which a label names two (Ruling 4863, built in 4961f)."""
    set_appearance(**MODERN)
    playful = FEEL_VALUES["playful"]
    earlier({**MODERN, **playful},
            {**MODERN, **playful, "background": "tinted"},
            {**MODERN, **playful, "header": "light", "background": "tinted", "font": "classic"},
            {**MODERN, **playful, "header": "light", "background": "tinted", "font": "classic", "text_size": "larger"},
            {**MODERN, **playful, "corners": "soft"})  # four of the five: no feel
    found = labels(admin_client)
    assert found[:4] == ["Feel: Playful", "Tinted background · Feel: Playful",
                         "Light header · Tinted background · and 2 more settings",
                         "Light header · Tinted background · and 3 more settings"]
    assert "Feel" not in found[4] and found[4].startswith("Bold cards · Bold buttons · ")


def test_a_feel_is_named_only_where_a_shape_differs(admin_client):
    """A row in the saved look's own feel names none (nothing of the five differs); one in another
    feel names that one."""
    set_appearance(**{**MODERN, **FEEL_VALUES["playful"]})
    earlier({**MODERN, **FEEL_VALUES["playful"], "font": "classic"},
            {**MODERN, **FEEL_VALUES["calm"]},
            {**MODERN, **FEEL_VALUES["playful"], "accent": "#1a7f5a"})
    assert labels(admin_client) == ["Font: Classic", "Feel: Calm", "Colour #1A7F5A"]


def test_after_a_ready_made_styles_name_the_feel_may_follow(admin_client):
    """The ready-made style explains the corners; the four shapes no style sets are the feel's."""
    set_appearance(**MODERN)
    earlier({**BERRY_LOOK, **FEEL_VALUES["playful"]}, {**BERRY_LOOK, "card_style": "bold"})
    assert labels(admin_client) == ["Berry · Feel: Playful", "Berry · Bold cards"]


def test_the_feel_label_is_marked_for_translators():
    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    line = source.index('pgettext("earlier look", "Feel: %(feel)s")')
    note = source.rindex("# Translators:", 0, line)
    assert "Feel: Playful" in source[note:line]
    presets = (ROOT / "theming/presets.py").read_text(encoding="utf-8")
    for word in ("Calm", "Friendly", "Playful", "Sporty"):  # each right under its own note
        line = presets.index(f'pgettext_lazy("feel", "{word}")')
        note = presets.rindex("# Translators:", 0, line)
        assert presets.count("_lazy(", note, line) == 0 and "a feel in the Appearance editor" in presets[note:line]


# axe-core is no part of the project: as round 95's test, run where it is found (Ruling 5060g).
from tests.test_own_font import AXE, needs_axe  # noqa: E402

AXE_RUN = OPEN + r"""
await page.emulateMedia({ colorScheme: data.scheme });
await page.addScriptTag({ path: data.axe });
await settle(() => !document.querySelector(".appearance-feel").hidden);
return page.evaluate(async () => {
  const result = await axe.run({ include: [[".look-choices"], [".appearance-feel"]] }, { iframes: false,
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] } });
  return result.violations.map((v) => [v.id, v.nodes.map((node) => node.target.join(" "))]);
});
"""


@needs_chromium
@needs_axe
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_in_chromium_axe_finds_nothing_in_the_cards_and_the_feels(live_server, admin_client, tmp_path, scheme):
    """Ruling 4936, in the admin's light and dark: the groups, the cards and the row of feels."""
    store_font(heading_font="own")  # the own card shown too
    axe = tmp_path / "axe.min.js"
    axe.write_text(AXE, encoding="utf-8")
    assert on_live_server(live_server, admin_client, AXE_RUN, change=CHANGE_URL, scheme=scheme, axe=str(axe)) == []
