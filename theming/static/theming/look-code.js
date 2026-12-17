"use strict";
// The code of the look (round 52); its words come from the page.
(function () {
const HEX = /^#?([0-9a-f]{6})$/;
const tint = (n) => /^(accent|second_colour)$/.test(n);

// As the server writes and reads it.
function make(names, get) {
  const look = {};
  for (const n of names) {
    const v = get(n).trim().toLowerCase(), hex = HEX.exec(v);
    look[n] = !tint(n) ? v : hex ? hex[1] : n === "second_colour" && !v ? "-" : "";
    if (!look[n]) return "";
  }
  if (look.heading_font === look.font) look.heading_font = "same";
  return "look4/" + names.map((n) => look[n]).join("/");
}

function parse(names, text, has) {
  const parts = text.replace(/[\s\u200b]/g, "").replace(/^[\x22\x27“”‘’„‚«»]+|[\x22\x27“”‘’„‚«».,;]+$/g, "").toLowerCase().split("/");
  const look = {}, v = /^look([1234])$/.exec(parts.shift())?.[1];
  if (v < 2) parts.push("straight"); // Ruling 1708
  if (v < 3) parts.push("filled"); // Ruling 3926
  if (v < 4) parts.push("standard"); // Ruling 4338
  if (!v || parts.length !== names.length) return null;
  for (const [i, n] of names.entries()) {
    const v = parts[i], hex = HEX.exec(v);
    if (n === "second_colour" && v === "-") look[n] = "";
    else if (tint(n) ? hex : has(n, v)) look[n] = tint(n) ? "#" + hex[1] : v;
    else return null;
  }
  return look;
}
if (typeof module === "object") return (module.exports = { make, parse });
const input = document.querySelector("input.look-code");
if (!input) return;
const words = input.dataset;
const names = words.lookFields.split(" ");
const form = input.form;
const add = (tag, after, text = "") => {
  const node = document.createElement(tag);
  node.textContent = text;
  after.after(node);
  return node;
};
// Emptied first, so the same words are said again.
const say = (region, text) => {
  region.textContent = "";
  setTimeout(() => (region.textContent = text), 50);
};
const copy = add("button", input, words.copy);
const status = copy.nextElementSibling;
copy.type = copy.className = "button";
input.onfocus = input.onclick = () => input.select();
copy.onclick = () => (navigator.clipboard?.writeText(input.value) || Promise.reject()).then(() => {
  say(status, words.copied);
  setTimeout(say, 3000, status, "");
}, () => {
  input.focus();
  input.select();
  say(status, words.select);
});
const apply = form.elements.apply_code;
if (!apply || !names.every((name) => form.elements[name])) return; // a viewer
const note = apply.nextElementSibling;
const unsaved = add("p", input.parentNode, words.unsaved);
unsaved.className = "help";
const link = document.querySelector("a.look-phone");
const update = () => {
  const now = make(names, (n) => form.elements[n].value), was = input.value;
  input.value = now || "–";
  input.value !== was && (status.textContent = ""); // the status was of the old code
  copy.disabled = !now;
  unsaved.hidden = now === input.defaultValue;
  now && link && (link.href = link.dataset.base + encodeURIComponent(now));
};
// After the page script; its buttons fire no field events.
form.oninput = form.onchange = form.onclick = () => setTimeout(update);
update();
const read = () => parse(names, apply.value, (n, v) => [...form.elements[n]].some((o) => o.value === v));
const mark = (error) => {
  apply.setAttribute("aria-invalid", error);
  say(note, error ? words.error : words.taken);
};
// A paste fires input once it has landed; change adds nothing input has not seen.
apply.oninput = () => {
  const look = read();
  if (!look) return;
  for (const n of names) {
    const field = form.elements[n];
    field.value = look[n];
    (field.options || !field.length ? field : [...field].find((r) => r.checked)).dispatchEvent(new Event(field.length ? "change" : "input", { bubbles: true }));
  }
  apply.value = ""; // taken over once: later edits win on Save (Ruling 971)
  mark(false);
};
apply.onblur = () => apply.value.trim() && !read() && mark(true);
})();
