"use strict";
// Try a new look (round 57): mixes the look's fields in the form; its words come from the page.
(function () {
const GROUPS = { colours: ["accent", "second_colour", "background"], letters: ["font", "heading_font"], shapes: ["corners", "card_style", "header", "pattern"] };
// Text and heading fonts that go together (Ruling 1307).
const PAIRS = ["standard/same", "standard/classic", "standard/modern", "standard/rounded", "rounded/same", "modern/same", "modern/classic", "classic/same", "legible/same", "legible/classic", "legible/modern"];

// OKLCH to "#rrggbb", the chroma lowered at the same lightness and hue until it is in sRGB.
function toHex(L, C, h) {
  const rgb = () => {
    const [a, b] = [Math.cos, Math.sin].map((f) => C * f((h * Math.PI) / 180));
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
    const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
  };
  let out = rgb();
  while (C > 0 && out.some((c) => c < -1e-4 || c > 1.0001)) {
    C = Math.max(0, C - 0.01);
    out = rgb();
  }
  return "#" + out.map((c) => {
    c = Math.min(1, Math.max(0, c));
    return Math.round(255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)).toString(16).padStart(2, "0");
  }).join("");
}

// A new look: only the free groups' fields drawn; null when twenty draws bring nothing new.
function draw(current, free, options, random) {
  const pick = (list) => list[Math.floor(random() * list.length)];
  const span = (low, high) => low + random() * (high - low);
  const has = (name, value) => options[name].includes(value);
  const pairs = PAIRS.map((pair) => pair.split("/")).filter(([text, heading]) => has("font", text) && has("heading_font", heading));
  const rest = options.pattern.filter((value) => value !== "none");
  for (let i = 0; i < 20; i++) {
    const look = { ...current };
    if (free.includes("colours")) {
      const hue = span(0, 360);
      look.accent = toHex(span(0.45, 0.62), span(0.1, 0.17), hue);
      look.second_colour = random() < 0.5 ? "" : toHex(span(0.6, 0.75), span(0.12, 0.17), (hue + pick([30, 150, 180, 210])) % 360);
      look.background = pick(options.background);
    }
    if (free.includes("letters")) {
      [look.font, look.heading_font] = pairs.length ? pick(pairs) : [pick(options.font), pick(options.heading_font)];
      if (look.heading_font === look.font && has("heading_font", "same")) look.heading_font = "same";
    }
    if (free.includes("shapes")) {
      for (const name of ["corners", "card_style", "header"]) look[name] = pick(options[name]);
      look.pattern = rest.length && (random() < 0.5 || !has("pattern", "none")) ? pick(rest) : "none";
    }
    if (free.some((group) => GROUPS[group].some((name) => look[name] !== current[name]))) return look;
  }
  return null;
}
if (typeof module === "object") return (module.exports = { GROUPS, toHex, draw });
})();
