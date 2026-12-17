"""Round 75: the previews follow the form (Rulings 3001-3008, 3021-3028, 2651-2655).

The headings' tests are in test_always_dark.py, beside the headings' own (Ruling 3021)."""
import re
from pathlib import Path

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from tests.test_appearance_admin import PNG, PREVIEW_URL, set_appearance
from tests.test_cover_home import set_cover
from tests.test_preview_home import BLANK
from theming.admin import preview_appearance
from theming.models import Appearance

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
JPEG = b"\xff\xd8\xff\xe0old"


@pytest.fixture(autouse=True)
def _fresh(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


# --- a chosen logo in the previews (Rulings 3002, 3022; plan task 2) ---------------------------

def page_preview(client, **params):
    response = client.get(PREVIEW_URL, {"mode": "light", **params}, **EN)
    assert response.status_code == 200
    return response.content.decode()


def email_preview(client, **params):
    response = client.get(EMAIL_PREVIEW_URL, params, **EN)
    assert response.status_code == 200
    return response.content.decode()


def logo_places(html):
    """The addresses of the places the script fills with a chosen logo: the header's logo (marked
    for pointing at) and the welcome card's own picture."""
    header = re.findall(r'<img src="([^"]*)"[^>]*data-pick="logo"', html)
    welcome = re.findall(r'<section class="card welcome[^"]*"[^>]*>\s*<img src="([^"]*)" alt="">', html)
    return header, welcome


def email_logo(html):
    found = re.findall(r'<img src="([^"]*)" alt="([^"]*)" height="48"', html)
    return found[0] if found else None


@pytest.mark.django_db
def test_the_preview_stands_in_for_a_chosen_logo():
    """With a chosen file and no saved logo, a stand-in type, so every place a logo has is
    drawn; a saved logo keeps its own; `none` clears it; anything else is the saved logo."""
    assert preview_appearance({}).logo_type == ""
    assert preview_appearance({"logo": "new"}).logo_type
    assert preview_appearance({"logo": "none"}).logo_type == ""
    set_appearance(logo=JPEG, logo_type="image/jpeg")
    assert preview_appearance({"logo": "new"}).logo_type == "image/jpeg"
    assert preview_appearance({"logo": "none"}).logo_type == ""
    for odd in ("", "x", "NEW", "<b>"):
        assert preview_appearance({"logo": odd}).logo_type == "image/jpeg", odd
    assert Appearance.objects.get().logo_type == "image/jpeg"  # nothing saved


@pytest.mark.django_db
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_a_chosen_logo_is_drawn_with_no_logo_saved(admin_client, mode):
    set_appearance(club_name="FC Sonnenberg", welcome_text="Hello")
    assert logo_places(page_preview(admin_client, mode=mode)) == ([], [])
    assert logo_places(page_preview(admin_client, mode=mode, logo="new")) == ([BLANK], [BLANK])
    session = page_preview(admin_client, mode=mode, logo="new", page="session")
    assert logo_places(session) == ([BLANK], [])


@pytest.mark.django_db
def test_a_chosen_logo_takes_the_saved_logo_s_places(admin_client):
    """Ruling 3022: the transparent stand-in, never the saved logo, until the script puts the
    chosen file in."""
    set_appearance(welcome_text="Hello", logo=PNG, logo_type="image/png")
    saved, _welcome = logo_places(page_preview(admin_client))
    assert saved and saved[0].startswith("/brand/logo?v=")
    assert logo_places(page_preview(admin_client, logo="new")) == ([BLANK], [BLANK])
    assert "/brand/logo?v=" not in page_preview(admin_client, logo="new")


@pytest.mark.django_db
def test_a_chosen_logo_alone_in_the_header(admin_client):
    """«Logo only in the header» behaves as with a saved logo (Ruling 3022)."""
    set_appearance(club_name="FC Sonnenberg")
    html = page_preview(admin_client, logo="new", logo_alone="1")
    assert re.search(rf'<a class="brand brand-alone" href="/"><img src="{re.escape(BLANK)}" alt="FC Sonnenberg" '
                     r'height="56" data-pick="logo"', html)
    assert "<span" not in html[html.index('class="brand brand-alone"'):html.index("</a>", html.index("brand-alone"))]
    assert 'class="brand brand-alone"' not in page_preview(admin_client, logo_alone="1")  # no logo: the name


@pytest.mark.django_db
def test_a_chosen_logo_gives_the_welcome_card_with_a_cover(admin_client):
    """A logo with a cover and no text has a welcome card (Ruling 438), and the picture beside
    it can sit beside (Ruling 1430): with a chosen logo too."""
    set_cover(cover_style="beside")
    html = page_preview(admin_client)
    assert logo_places(html) == ([], []) and "welcome-beside" not in html
    html = page_preview(admin_client, logo="new")
    assert logo_places(html) == ([BLANK], [BLANK]) and "welcome welcome-beside" in html
    assert "welcome-beside" in page_preview(admin_client, logo="new", cover="new")


@pytest.mark.django_db
def test_remove_logo_hides_the_saved_logo(admin_client):
    set_appearance(club_name="FC Sonnenberg", welcome_text="Hello", logo=PNG, logo_type="image/png",
                   logo_alone=True)
    html = page_preview(admin_client, logo="none")
    assert logo_places(html) == ([], [])
    assert "brand-alone" not in html and "<span" in html[html.index('class="brand"'):]
    assert logo_places(page_preview(admin_client, logo="none", page="session")) == ([], [])
    assert Appearance.objects.get().logo_type == "image/png"  # nothing saved


@pytest.mark.django_db
def test_the_email_preview_shows_a_chosen_logo_too(admin_client):
    set_appearance(club_name="FC Sonnenberg")
    assert email_logo(email_preview(admin_client)) is None
    assert email_logo(email_preview(admin_client, logo="new")) == (BLANK, "FC Sonnenberg")
    set_appearance(logo=PNG, logo_type="image/png")
    saved = email_logo(email_preview(admin_client))
    assert saved[0].startswith("/brand/logo?v=")
    assert email_logo(email_preview(admin_client, logo="new")) == (BLANK, "FC Sonnenberg")
    assert email_logo(email_preview(admin_client, logo="x")) == saved
    removed = email_preview(admin_client, logo="none")
    assert email_logo(removed) is None and ">FC Sonnenberg</p>" in removed


@pytest.mark.django_db
def test_a_chosen_logo_reads_no_picture_bytes(admin_client):
    set_cover()
    Appearance.objects.update(logo=PNG, logo_type="image/png")
    for params in ({"logo": "new"}, {"logo": "none"}, {"logo": "new", "page": "session"}):
        cache.clear()
        with CaptureQueriesContext(connection) as queries:
            page_preview(admin_client, **params)
            email_preview(admin_client, **params)
        sql = " ".join(q["sql"] for q in queries.captured_queries)
        assert '"theming_appearance"."logo"' not in sql


# The script (Ruling 3022): read, as the repo's other script tests do; the builder check drives it
# in Chromium.

def script():
    return SCRIPT.read_text(encoding="utf-8")


def between(text, start, end):
    text = text[text.index(start):]
    return text[:text.index(end)]


def test_the_script_asks_every_preview_for_the_chosen_logo():
    """`logo=new` while a file is chosen, else `none` while «Remove logo» is ticked: for every
    frame, the email too, so before the page previews' own parameters."""
    text = script()
    assert "const removeLogo = form.elements.remove_logo;" in text
    head = between(text, "function previewUrl(frame) {", 'if (!frame.hasAttribute("data-fit-height")) {')
    assert ('    if (logoUrl || removeLogo?.checked) {\n'
            '      params.set("logo", logoUrl ? "new" : "none");\n'
            '    }\n') in head


def test_the_script_keeps_one_object_url_for_the_chosen_logo():
    """Made when a file is chosen, revoked when it changes; the swatches decode it too."""
    text = script()
    assert ("  const fresh = (input, old) => {\n"
            "    old && URL.revokeObjectURL(old);\n"
            "    return input.files[0] ? URL.createObjectURL(input.files[0]) : null;\n"
            "  };\n") in text
    handler = between(text, "upload.onchange = function () {", "\n  };")
    assert "logoUrl = fresh(upload, logoUrl);" in handler
    assert handler.index("reloadPreviews();") < handler.index("logoChosen();")
    assert "coverUrl = fresh(coverUpload, coverUrl);" in text  # the cover's, as before
    # Ruling 3052d: with «Remove logo» ticked and no file, no logo and so no row, as the cover's.
    assert "picked(0, logoUrl || (!removeLogo?.checked && script.dataset.logoUrl), script.dataset.swatchesLabel)" \
        in text
    assert text.count("URL.createObjectURL(") == 1 and text.count("URL.revokeObjectURL(") == 1
    assert "let logoUrl = null;" in text


def test_the_script_puts_the_chosen_logo_where_the_previews_drew_it():
    """On each load, into the header's logo and the welcome card's picture, or the email's one
    picture; only in a preview whose address asks for it (Ruling 3050b)."""
    text = script()
    load = between(text, 'frame.addEventListener("load", function () {', "\n    });")
    assert ("const put = (url, ask, places) => url && doc?.location.search.includes(ask) && "
            "doc.querySelectorAll(places).forEach((img) => (img.src = url));") in load
    assert 'put(logoUrl, "logo=new", frame.hasAttribute("data-fit-height") ? "img" : "[data-pick=logo],.welcome>img");' \
        in load
    assert 'put(coverUrl, "cover=new", ".cover img");' in load


def test_the_remove_tick_reloads_the_previews():
    text = script()
    assert 'removeLogo?.addEventListener("change", reloadPreviews);' in text
    # And it takes the logo's swatches away and back, as the cover's tick does (Ruling 3052d).
    assert ('  remove?.addEventListener("change", coverChosen);\n'
            '  removeLogo?.addEventListener("change", logoChosen);\n') in text
    # Restored after a failed save: the first previews still show the saved logo.
    assert "if (remove?.checked || removeLogo?.checked) {\n    reloadPreviews();\n  }" in text


@pytest.mark.django_db
def test_the_editor_s_marks_are_where_the_script_looks(admin_client):
    """The header's logo is marked in both its forms; the welcome card's picture is its own child,
    and with the logo alone in the header the card leaves it out (Rulings 2905, 2951a)."""
    set_appearance(welcome_text="Hello", logo=PNG, logo_type="image/png")
    for alone, in_card in (("0", 1), ("1", 0)):
        header, welcome = logo_places(page_preview(admin_client, logo_alone=alone))
        assert (len(header), len(welcome)) == (1, in_card), alone


# --- Your styles, in line (Rulings 3003-3008, 3023-3028; plan task 3) ---------------------------

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

from django.utils import translation  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, staff_client  # noqa: E402
from tests.test_editor_sections import WIDE, wide_rules  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402

TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
FORMS = ROOT / "theming/forms.py"
LOOK_CODE = ROOT / "theming/static/theming/look-code.js"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
PASTE_BOX = ".field-apply_code input.vURLField{flex:1 1 16rem;min-inline-size:0;inline-size:auto;box-sizing:border-box}"


def rule(selector):
    """The declarations of the template's one rule for exactly this selector."""
    [found] = re.findall(r"(?:^|[}\n])" + re.escape(selector) + r"\{([^}]*)\}", TEMPLATE.read_text(encoding="utf-8"))
    return found.split(";")


def test_the_paste_box_stays_on_its_label_s_line():
    """Ruling 3023: Django's 30em box and the 160px label made it wrap below; it takes the room
    left, as the code row's box and button do, at every width."""
    template = TEMPLATE.read_text(encoding="utf-8")
    lines = template.split("\n")
    assert lines[lines.index(".field-apply_code .flex-container{flex-wrap:wrap}") + 1] == PASTE_BOX
    assert PASTE_BOX not in wide_rules(template)
    assert template.count(".field-apply_code input") == 1


def test_the_code_box_is_as_tall_as_copy():
    """Ruling 3024: both 44px; the button's pinned rule stays as it is. Below 1025px Django's
    responsive.css, which comes after these rules, gives a form row's text boxes 2.25rem with
    (0,2,1): the box's rule is (0,3,0), so it wins there too (Ruling 3050d)."""
    assert rule(".field-look_code .look-code-row .look-code") == ["min-block-size:44px"]
    assert rule(".look-code") == ["flex:1 1 16rem", "min-inline-size:0", "box-sizing:border-box",
                                  "font-family:var(--font-family-monospace)"]
    assert rule(".look-code-row .button") == ["min-block-size:44px", "padding:10px 15px"]
    lines = TEMPLATE.read_text(encoding="utf-8").split("\n")
    assert lines[lines.index(".look-code{" + ";".join(rule(".look-code")) + "}") + 1] == \
        ".field-look_code .look-code-row .look-code{min-block-size:44px}"


def test_the_plan_s_days_are_named_as_the_errors_name_them():
    """Ruling 3025: «First day», «Last day», plain msgids; the «plan» context's «from» and
    «until» are gone from the code (their entries go obsolete)."""
    form = AppearanceForm()
    with translation.override("en"):
        assert [str(form.fields[name].label) for name in ("plan_from", "plan_until")] == ["First day", "Last day"]
    source = FORMS.read_text(encoding="utf-8")
    assert 'label=_("First day")' in source and 'label=_("Last day")' in source
    assert 'pgettext_lazy("plan"' not in source


@pytest.mark.django_db
def test_the_plan_s_empty_choice_asks_for_a_style():
    from tests.test_own_styles import make_styles
    make_styles("Summer")
    with translation.override("en"):
        assert [str(label) for _value, label in AppearanceForm().fields["plan_style"].choices] == \
            ["Choose a style", "Summer"]
    assert '("", _("Choose a style"))' in FORMS.read_text(encoding="utf-8")


@pytest.mark.django_db
def test_an_empty_second_colour_says_the_club_colour_stands_in(admin_client, client):
    """Ruling 3028: on the pages an empty second colour is the club colour; the box says so while
    it is empty (the swatch keeps showing it). The existing msgid, «Vereinsfarbe» in German."""
    set_appearance(second_colour="")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    box = re.search(r'<input type="text" name="second_colour"[^>]*>', html).group(0)
    assert 'placeholder="Club colour"' in box and 'value=' not in box
    set_appearance(second_colour="#e4572e")
    box = re.search(r'<input type="text" name="second_colour"[^>]*>', admin_client.get(CHANGE_URL, **EN).content.decode())
    assert 'placeholder="Club colour"' in box.group(0) and 'value="#e4572e"' in box.group(0)
    german = admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert 'placeholder="Vereinsfarbe"' in re.search(r'<input type="text" name="second_colour"[^>]*>', german).group(0)
    viewer = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="second_colour"' not in viewer


COPY_PAGE = r"""
const vm = require("vm"), fs = require("fs");
const [script, start, steps] = process.argv.slice(1).map((a, i) => i ? JSON.parse(a) : a);
// Timers by their delay: flush() runs the live regions' short ones, never the 3 s clean-up.
const timers = [];
const flush = () => {
  for (let i; (i = timers.findIndex((t) => !(t.ms >= 1000))) >= 0;) {
    const [t] = timers.splice(i, 1);
    t.fn(...t.args);
  }
};
const node = (extra = {}) => ({
  textContent: "", dataset: {}, next: null, setAttribute() {}, dispatchEvent() {}, focus() {}, select() {},
  after(other) { other.next = this.next; this.next = other; other.parentNode = this.parentNode; },
  get nextElementSibling() { return this.next; }, ...extra,
});
const elements = {};
for (const [name, value] of Object.entries(start.look)) {
  elements[name] = node({ value, options: start.choices[name]?.map((v) => ({ value: v })) });
}
elements.apply_code = node({ value: "" });
elements.apply_code.after(node());
const form = { elements };
const input = node({ form, value: start.code, defaultValue: start.code, parentNode: node(),
  dataset: { lookFields: Object.keys(start.look).join(" "), copy: "C", copied: "D", select: "S",
             unsaved: "U", taken: "T", error: "E" } });
input.after(node());  // the status line
const status = input.next;
let clipboard = true;
vm.runInNewContext(fs.readFileSync(script, "utf8"), {
  document: { querySelector: (s) => (s === "input.look-code" ? input : null), createElement: () => node() },
  setTimeout: (fn, ms, ...args) => timers.push({ fn, ms, args }), Event: class {},
  navigator: { clipboard: { writeText: () => (clipboard ? Promise.resolve() : Promise.reject()) } },
});
const copy = input.next;
(async () => {
  flush();
  const seen = [];
  for (const [what, name, value] of steps) {
    if (what === "copy") { clipboard = name; await copy.onclick(); }
    if (what === "click") form.onclick();
    if (what === "set") { elements[name].value = value; form.oninput(); }
    flush();
    seen.push(status.textContent);
  }
  console.log(JSON.stringify(seen));
})();
"""


def statuses(steps):
    """look-code.js in node on a small fake page; the status line after each step."""
    from tests.test_look_code import DEFAULT, DEFAULT_CODE
    from theming import look_code as module
    start = {"look": DEFAULT, "code": DEFAULT_CODE,
             "choices": {name: list(values) for name, values in module.CHOICES.items()}}
    out = subprocess.run(["node", "-e", COPY_PAGE, str(LOOK_CODE), json.dumps(start), json.dumps(steps)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


@needs_node
def test_copied_goes_when_the_code_changes():
    """Ruling 3027: «Copied» was about the code in the box; a new code empties the line. A click
    or a change that leaves the code as it was keeps it."""
    assert statuses([["copy", True], ["click"], ["set", "font", "standard"], ["set", "accent", "#e4572e"]]) == \
        ["D", "D", "D", ""]


@needs_node
def test_the_fallback_goes_with_a_new_code_too():
    assert statuses([["copy", False], ["set", "corners", "round"], ["copy", True], ["set", "corners", "round"],
                     ["set", "corners", "square"]]) == ["S", "", "D", "D", ""]


def test_look_code_js_stays_within_its_cap():
    assert 0 < LOOK_CODE.stat().st_size <= 3950  # Ruling 4922 for radio groups; Ruling 3926 raised it for look3/, kept for look4/ (Ruling 4338)


# --- the review of round 70 (Rulings 2651-2654; plan task 4) ------------------------------------

COLOUR_ROWS_WRAP = (".appearance-fields .field-accent .flex-container,.appearance-fields .field-second_colour "
                    ".flex-container{flex-wrap:wrap;row-gap:.5rem}")


def test_the_focus_ring_of_show_the_saved_look_is_whole():
    """Ruling 2653: in the sticky scroll box the ring (2px, 2px off) was cut off on its left."""
    template = TEMPLATE.read_text(encoding="utf-8")
    assert ".appearance-compare{margin-inline-start:4px}" in wide_rules(template).split("\n")
    assert rule(".appearance-page-switch button:focus-visible,.appearance-compare:focus-visible") == \
        ["outline:2px solid var(--body-fg)", "outline-offset:2px"]


def test_the_colour_rows_wrap_at_every_width():
    """Ruling 2654: with the menu open at 150% zoom the form is about 500px, below the container
    block, and Django's `.form-row{overflow:hidden}` cut the colour rows off. Their extras wrap
    at every width; beside the previews the block's grid still lays them out (Ruling 3050e)."""
    template = TEMPLATE.read_text(encoding="utf-8")
    rules = wide_rules(template)
    assert template.count(COLOUR_ROWS_WRAP) == 1 and COLOUR_ROWS_WRAP not in rules
    assert template.index(COLOUR_ROWS_WRAP) < template.index("#appearance_form{container:appearance / inline-size}")
    # The block's grid, for the same rows, comes later and wins there.
    assert (".appearance-fields .field-accent .flex-container,.appearance-fields .field-second_colour "
            ".flex-container{display:grid;") in rules


def test_the_email_preview_refits_when_its_column_changes():
    """Ruling 2652: folding the admin's menu changes the column, not the window. An observer on
    the frame, from its first load (before it the frame holds an empty page), fits it in the
    next frame, so the new height is not part of the same observation; the window's load and
    resize still fit it."""
    text = script()
    loop = between(text, 'for (const frame of document.querySelectorAll("iframe[data-fit-height]")) {', "\n  }\n")
    assert "const resized = new ResizeObserver(() => requestAnimationFrame(() => fit(frame)));" in loop
    assert ("    frame.onload = () => {\n"
            "      fit(frame);\n"
            "      resized.observe(frame);\n"
            "    };\n") in loop
    assert 'addEventListener("load", frame.onload);' in loop
    assert 'addEventListener("resize", () => fit(frame));' in loop


# --- after the code review (Rulings 3052a-3052e) -------------------------------------------------

import base64  # noqa: E402
import io  # noqa: E402

from PIL import Image  # noqa: E402


def test_the_stand_in_is_a_whole_transparent_picture():
    """Ruling 3052c: the shorter string was not a whole picture, and a browser may show it as a
    broken image. The stand-in is a complete 1×1 GIF whose one pixel is see-through."""
    from theming.admin import BLANK as served
    assert served == BLANK
    kind, payload = BLANK.split(",", 1)
    assert kind == "data:image/gif;base64"
    with Image.open(io.BytesIO(base64.b64decode(payload, validate=True))) as picture:
        picture.load()
        assert (picture.format, picture.size) == ("GIF", (1, 1))
        assert picture.info["transparency"] == picture.getpixel((0, 0))
        assert picture.convert("RGBA").getpixel((0, 0))[3] == 0


# The editor in Chromium (Playwright for node), signed in as the client's user, on the live server.
IN_CHROMIUM = r"""
const { chromium } = require("playwright");
const [base, session, body, data] = process.argv.slice(1);
(async () => {
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({ viewport: { width: 1024, height: 900 }, locale: "en-GB" });
    await context.addCookies([{ name: "sessionid", value: session, url: base }]);
    const page = await context.newPage();
    // Waits for a state, at most 5 s; the caller asserts on what it then finds.
    const settle = (check, arg) => page.waitForFunction(check, arg, { timeout: 5000 }).catch(() => null);
    const run = new Function("page", "base", "data", "settle", "return (async () => {" + body + "})();");
    console.log(JSON.stringify(await run(page, base, JSON.parse(data), settle)));
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
"""


def _chromium_ready():
    node = shutil.which("node")
    probe = 'process.exit(require("fs").existsSync(require("playwright").chromium.executablePath()) ? 0 : 1)'
    try:
        return bool(node) and subprocess.run([node, "-e", probe], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


needs_chromium = pytest.mark.skipif(not _chromium_ready(), reason="Playwright's Chromium for node is not installed")


def in_chromium(live_server, client, body, **data):
    """Runs `body`, the inside of an async function of `page`, `base`, `data` and `settle`; its result."""
    out = subprocess.run(["node", "-e", IN_CHROMIUM, live_server.url, client.cookies["sessionid"].value, body,
                          json.dumps(data)], capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def two_colour_png():
    """A logo with two strong colours, red and blue, so the editor finds swatches in it."""
    picture = Image.new("RGB", (64, 64), (200, 30, 40))
    picture.paste((30, 60, 200), (32, 0, 64, 64))
    out = io.BytesIO()
    picture.save(out, "PNG")
    return out.getvalue()


BACK_WITH_FILES = r"""
await page.goto(base + data.change);
await page.waitForFunction(() => document.querySelector(".appearance-picker"));  // the script has run
// Back puts the chosen files back without an event: the events setInputFiles sends are swallowed.
await page.evaluate(() => {
  window.swallow = (event) => event.target.type === "file" && event.stopImmediatePropagation();
  addEventListener("input", swallow, true);
  addEventListener("change", swallow, true);
});
const file = (name) => ({ name, mimeType: "image/png", buffer: Buffer.from(data.png, "base64") });
await page.setInputFiles("#id_logo_upload", file("logo.png"));
await page.setInputFiles("#id_cover_upload", file("cover.png"));
await page.evaluate(() => {
  removeEventListener("input", swallow, true);
  removeEventListener("change", swallow, true);
});
const asked = () => page.evaluate(() => [...document.querySelectorAll("iframe[data-preview-mode]")].map((frame) => {
  const params = new URL(frame.src, location.href).searchParams;
  return [frame.hasAttribute("data-fit-height") ? "email" : frame.dataset.previewMode, params.get("logo"), params.get("cover")];
}));
const rows = () => page.evaluate(() => [...document.querySelectorAll(".field-accent .appearance-logo-colours")]
  .map((row) => row.firstChild.textContent));
const kept = await page.evaluate(() => ["logo_upload", "cover_upload"].map((name) => document.getElementById("id_" + name).value));
const before = [await asked(), await rows()];
await page.evaluate(() => dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true })));
const after = await asked();
await settle(() => document.querySelectorAll(".field-accent .appearance-logo-colours").length === 2);
// The light page's header shows the file itself once the frame has loaded.
await settle(() => document.querySelector("iframe[data-preview-mode=light]").contentDocument
  ?.querySelector("[data-pick=logo]")?.src.startsWith("blob:"));
const header = await page.evaluate(() => document.querySelector("iframe[data-preview-mode=light]").contentDocument
  ?.querySelector("[data-pick=logo]")?.src.slice(0, 5) ?? null);
return { kept, before, after, rows: await rows(), header };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_file_kept_after_back_reaches_the_previews_and_the_swatches(live_server, admin_client):
    """Ruling 3052a: Chrome and Firefox keep a chosen file in its box when the person comes back
    to the editor, and Chromium puts it back without an event. The pageshow handler (Ruling 1343)
    skipped file boxes, so the previews and the logo's swatches forgot the file the box showed. A
    file box unlike its default (empty) now gets a change event, as every other field gets its own."""
    set_appearance(club_name="FC Sonnenberg", welcome_text="Hello")
    png = base64.b64encode(two_colour_png()).decode()
    seen = in_chromium(live_server, admin_client, BACK_WITH_FILES, change=CHANGE_URL, png=png)
    assert seen["kept"] == ["C:\\fakepath\\logo.png", "C:\\fakepath\\cover.png"]
    # Swallowed: nothing knew of the files before the pageshow.
    assert seen["before"] == [[["light", None, None], ["dark", None, None], ["email", None, None]], []]
    assert seen["after"] == [["light", "new", "new"], ["dark", "new", "new"], ["email", "new", None]]
    assert seen["rows"] == ["From your logo:", "From your cover picture:"]
    assert seen["header"] == "blob:"


REMOVE_TICK = r"""
await page.goto(base + data.change);
const label = await page.evaluate(() => document.querySelector("script[data-swatches-label]").dataset.swatchesLabel);
// The logo's rows under the club colour, by their first words, and the colours of their swatches.
const swatches = () => page.evaluate((label) => [...document.querySelectorAll(".field-accent .appearance-logo-colours")]
  .filter((row) => row.firstChild.textContent === label)
  .map((row) => [...row.querySelectorAll("button")].map((button) => button.style.background)), label);
const rows = ([label, count]) => [...document.querySelectorAll(".field-accent .appearance-logo-colours")]
  .filter((row) => row.firstChild.textContent === label).length === count;
const seen = [];
await settle(rows, [label, 1]);
seen.push(await swatches());
await page.check("#id_remove_logo");
await settle(rows, [label, 0]);
seen.push(await swatches());
await page.uncheck("#id_remove_logo");
await settle(rows, [label, 1]);
seen.push(await swatches());
return { label, seen };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_remove_logo_takes_the_logo_s_swatches_away_and_back(live_server, admin_client):
    """Ruling 3052d: with «Remove logo» ticked and no new file there is no logo, so no swatch row,
    as the cover's row already did; unticking brings the saved logo's row back."""
    set_appearance(logo=two_colour_png(), logo_type="image/png")
    seen = in_chromium(live_server, admin_client, REMOVE_TICK, change=CHANGE_URL)
    assert seen["label"] == "From your logo:"
    red_and_blue = sorted(["rgb(200, 30, 40)", "rgb(30, 60, 200)"])
    first, ticked, unticked = seen["seen"]
    assert [sorted(row) for row in first] == [red_and_blue]
    assert ticked == []
    assert unticked == first


ROW_EDGES = r"""
await page.goto(base + data.change);
const found = {};
for (const [width, open] of data.states) {
  await page.evaluate((open) => localStorage.setItem("django.admin.navSidebarIsOpen", String(open)), open);
  await page.setViewportSize({ width, height: 900 });
  await page.goto(base + data.change);
  await settle(() => document.querySelectorAll(".appearance-logo-colours").length === 2);
  found[width + (open ? " open" : " folded")] = await page.evaluate(() => {
    const left = (element) => element.getBoundingClientRect().left;
    const start = (element) => {  // where the row's first words start
      const range = document.createRange();
      range.selectNodeContents(element.firstChild);
      return range.getBoundingClientRect().left;
    };
    return {
      form: document.getElementById("appearance_form").getBoundingClientRect().width,
      rows: ["accent", "second_colour"].map((name) => {
        const row = document.querySelector(".field-" + name);
        return {
          layout: getComputedStyle(row.querySelector(".flex-container")).display,
          label: left(row.querySelector("label")),
          box: left(row.querySelector("input[type=text]")),
          extras: [...row.querySelectorAll(".appearance-logo-colours")].map(start),
        };
      }),
    };
  });
}
return found;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_the_colour_rows_extras_start_under_the_box(live_server, admin_client):
    """Ruling 3052e: from 768px Django puts the label beside the box (160px and 10px of room), and
    the swatch rows under the club colour and the second colour started under the label. They
    start under the box (within 2px). Below 768px, where Django stacks the label over the box, and
    beside the previews, where the container block's grid lays the rows out, nothing changes."""
    set_appearance(logo=two_colour_png(), logo_type="image/png")
    states = [[1024, True], [1024, False], [700, False]]
    found = in_chromium(live_server, admin_client, ROW_EDGES, change=CHANGE_URL, states=states)
    one_column = found["1024 open"]
    assert one_column["form"] < 54 * 16  # below the container block: the flex rows
    for row in one_column["rows"]:
        assert row["layout"] == "flex" and row["box"] - row["label"] == pytest.approx(170, abs=1)
        assert len(row["extras"]) == 1
        for start in row["extras"]:
            assert start == pytest.approx(row["box"], abs=2), one_column
    beside = found["1024 folded"]
    assert beside["form"] >= 54 * 16
    for row in beside["rows"]:
        assert row["layout"] == "grid"
        assert [round(start) for start in row["extras"]] == [round(row["box"])]
    phone = found["700 folded"]
    for row in phone["rows"]:  # stacked: the row keeps its .75rem from the left edge
        assert row["layout"] == "flex" and row["label"] == row["box"]
        assert [round(start - row["box"]) for start in row["extras"]] == [12]


EXTRAS_UNDER_THE_BOX = ("@media (min-width: 768px){.appearance-fields .appearance-logo-colours"
                        "{flex-basis:100%;margin-inline-start:170px}}")


def test_the_rule_for_the_extras_sits_outside_the_container_block():
    """Ruling 3052e as built: right after the rule that lets the colour rows wrap (3050e), outside
    the container block. A margin, not a padding: the block's own rule for the same selector, of the
    same weight and later, sets the margin back to 0, so its grid is untouched; a padding would push
    the rows 170px off the box there (measured: 393px for a box at 223px). Each row takes a line of
    its own, so it never sits beside the picker 170px off."""
    template = TEMPLATE.read_text(encoding="utf-8")
    rules = wide_rules(template)
    assert template.count(EXTRAS_UNDER_THE_BOX) == 1 and EXTRAS_UNDER_THE_BOX not in rules
    lines = template.split("\n")
    assert lines[lines.index(COLOUR_ROWS_WRAP) + 1] == EXTRAS_UNDER_THE_BOX
    assert (".appearance-fields .appearance-logo-colours,.appearance-fields .appearance-second-none"
            "{grid-column:2 / -1;margin-inline-start:0}") in rules.split("\n")
    assert template.index(EXTRAS_UNDER_THE_BOX) < template.index(WIDE)
