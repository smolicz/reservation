"use strict";
// Try a new look (round 57); its words come from the page.
(function () {
const GROUPS = { colours: ["accent", "second_colour", "background"], letters: ["font", "heading_font"], shapes: ["corners", "card_style", "header", "pattern", "edge", "buttons"] };
// Text and heading fonts that go together (Ruling 1307).
const PAIRS = "standard-same/standard-classic/standard-modern/standard-rounded/rounded-same/modern-same/modern-classic/classic-same/legible-same/legible-classic/legible-modern";

// OKLCH to #rrggbb, the chroma lowered until it is in sRGB (Ruling 1306).
function toHex(L, C, h) {
  for (;; C = Math.max(0, C - 0.01)) {
    const [a, b] = [Math.cos, Math.sin].map((f) => C * f(h * Math.PI / 180));
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
    const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
    const rgb = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
    if (C <= 0 || rgb.every((c) => c >= -1e-4 && c <= 1.0001)) {
      return "#" + rgb.map((c) => Math.round(255 * Math.min(1, Math.max(0, c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055))).toString(16).padStart(2, "0")).join("");
    }
  }
}

// #rrggbb to OKLCH [L, C, h]: toHex the other way (Ruling 3804).
function toLch(hex) {
  const [r, g, b] = hex.match(/\w\w/g).map((v) => parseInt(v, 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  const [l, m, s] = [0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b].map(Math.cbrt);
  const [x, y] = [1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, Math.hypot(x, y), Math.atan2(y, x) * 180 / Math.PI];
}

// The free groups drawn anew, from the logo colours if given (Ruling 3802); null when twenty draws bring nothing new.
function draw(current, free, options, random, logo = []) {
  const pick = (list) => list[Math.floor(random() * list.length)];
  const span = (low, high) => low + random() * (high - low);
  const has = (name, value) => options[name].includes(value);
  const pairs = PAIRS.split("/").map((pair) => pair.split("-")).filter(([text, heading]) => has("font", text) && has("heading_font", heading));
  const half = (name, off, on = true, rest = options[name].filter((v) => v != off)) => (on && rest.length && (random() < 0.5 || !has(name, off)) ? pick(rest) : off);
  for (let i = 0; i < 20; i++) {
    const look = { ...current };
    if (free.includes("colours")) {
      const own = logo.length && pick(logo);
      const hue = own ? toLch(own)[2] : 360 * random();
      const rest = logo.filter((c) => c != own);
      look.accent = own || toHex(span(0.45, 0.62), span(0.1, 0.17), hue);
      look.second_colour = random() < 0.5 && (free.includes("shapes") || look.header != "second") ? "" : rest.length ? pick(rest) : toHex(span(0.6, 0.75), span(0.12, 0.17), hue + pick([30, 150, 180, 210]));
      look.background = pick(options.background);
    }
    if (free.includes("letters")) {
      [look.font, look.heading_font] = pairs.length ? pick(pairs) : [pick(options.font), pick(options.heading_font)];
      if (look.heading_font === look.font && has("heading_font", "same")) look.heading_font = "same";
    }
    if (free.includes("shapes")) {
      for (const name of GROUPS.shapes.slice(0, 3)) look[name] = pick(options[name]);
      if (look.header == "second" && !look.second_colour) look.header = "colour";
      look.pattern = half("pattern", "none");
      look.edge = half("edge", "straight", look.header != "light");
      look.buttons = half("buttons", "filled");
      if (look.buttons == "bold" && look.card_style != "bold") look.buttons = "filled"; // bold only with the bold cards (Ruling 3939)
    }
    // New as seen: a heading font equal to the text font is "same" (Ruling 1344), an unseen edge straight (1710).
    const seen = (l, n) => (n == "heading_font" && l.font == l[n] ? "same" : n == "edge" && l.header == "light" ? "straight" : l[n]);
    if (free.some((group) => GROUPS[group].some((n) => seen(look, n) !== seen(current, n)))) return look;
  }
  return null;
}
if (typeof module === "object") return (module.exports = { GROUPS, toHex, toLch, draw });
const box = document.querySelector(".look-mix");
const fields = box?.closest("form")?.elements;
const names = Object.values(GROUPS).flat();
if (!fields || !names.every((name) => fields[name])) return; // a viewer
const options = {};
for (const name of names) if (fields[name].length) options[name] = [...fields[name]].map((o) => o.value);
const [mix, back] = box.querySelectorAll("button");
const line = box.querySelector(".look-mix-logo");
const from = line.querySelector("input"); // «Colours from the logo», no section to keep
const ticks = [...box.querySelectorAll("input")].filter((tick) => tick != from);
const holder = fields.accent.parentNode; // the swatch rows are put here
const label = document.querySelector("script[data-swatches-label]")?.dataset.swatchesLabel;
// The swatches of the logo row (matched by its whole text) as #rrggbb: OKLCH chroma 0.04 and up (Ruling 3804), 0.08
// above lightness 0.9 (a cream, 3852c), each 0.03 or more in OKLab from those kept before it: twins count once (3852a).
const lend = (kept = []) => [...holder.querySelectorAll(".appearance-logo-colours")].filter((row) => row.textContent == label)
  .flatMap((row) => [...row.querySelectorAll("button")])
  .map((b) => "#" + b.style.backgroundColor.match(/\d+/g).map((v) => (+v).toString(16).padStart(2, "0")).join(""))
  .filter((c, i, a, [L, C, h] = toLch(c)) => C >= (L > 0.9 ? 0.08 : 0.04) && kept.every(([M, D, g]) => (L - M) ** 2 + C * C + D * D - 2 * C * D * Math.cos((h - g) * Math.PI / 180) >= 0.03 ** 2) && kept.push([L, C, h]));
const region = box.querySelector("[role=status]");
const words = box.dataset;
const stack = []; // per press: its free fields as they were
const free = () => ticks.filter((tick) => !tick.checked).map((tick) => tick.value); // the unkept groups
const sync = () => {
  from.setAttribute("aria-disabled", !free().includes("colours")); // kept colours take nothing
  mix.setAttribute("aria-disabled", !free().length);
  back.setAttribute("aria-disabled", !stack.length);
};
// Emptied first, so the same words are said again.
const say = (text) => {
  region.textContent = "";
  setTimeout(() => (region.textContent = text), 50);
};
// The event of a change by hand (Ruling 1311).
const put = (look) => {
  for (const name in look) {
    const own = fields[name];
    if (own.value !== look[name]) {
      own.value = look[name];
      (own.options || !own.length ? own : [...own].find((r) => r.checked)).dispatchEvent(new Event(own.length ? "change" : "input", { bubbles: true }));
    }
  }
};
// Enter and Space click aria-disabled buttons too.
mix.addEventListener("click", () => {
  const groups = free();
  const now = Object.fromEntries(names.map((name) => [name, fields[name].value]));
  const look = draw(now, groups, options, Math.random, from.checked ? lend() : []);
  if (!look) return groups.length || say(words.none);
  if (stack.push(Object.fromEntries(groups.flatMap((group) => GROUPS[group]).map((name) => [name, now[name]]))) > 20) stack.shift();
  put(look);
  say(words.mixed);
  sync();
});
back.addEventListener("click", () => {
  if (!stack.length) return;
  put(stack.pop());
  say(words.back);
  sync();
});
for (const tick of [...ticks, from]) {
  tick.addEventListener("change", sync);
  // Enter would submit the form: Save (Ruling 1342).
  tick.addEventListener("keydown", (e) => e.key == "Enter" && e.preventDefault());
}
// Kept colours: a click or Space leaves the tick as it is.
from.addEventListener("click", (e) => free().includes("colours") || e.preventDefault());
// Shown while the logo lends a colour; ticked each time it comes back (Ruling 3801).
const show = () => {
  const none = !lend().length;
  from.checked ||= line.hidden && !none;
  line.hidden = none;
};
new MutationObserver(show).observe(holder, { childList: true });
box.hidden = false;
show();
sync();
})();
