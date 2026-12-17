"""Round 94: choices you can see, and a feel in one click (Rulings 4901-4914; the builder check,
4921-4939, binds over them, and the main session's 4940-4943 over both; built 4960a...)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_look_code import DEFAULT, DEFAULT_CODE
from theming import look_code as look_code_module
from theming.look_code import look_code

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
