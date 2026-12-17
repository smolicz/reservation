"use strict";
// The page previews show what changes (round 93).
(function () {
// Fields; their part on the home and the session page; the row is its rank.
const ROWS = [
  ["header pattern edge club_name logo logo_upload remove_logo logo_alone", ".site-header", ".site-header"],
  ["notice_text notice_until", ".notice-band", ".notice-band"],
  ["cover cover_upload remove_cover cover_style cover_tint cover_focus", ".cover", ""],
  ["welcome_text welcome_style", ".welcome", ""],
  ["heading_font heading_font_upload remove_heading_font heading_style", "h1", "h1"],
  ["corners card_style", ".spotlight-card,.session-card", "#signup"],
  ["accent buttons", ".spotlight .button", "#signup button[type=submit]"],
  ["second_colour", ".date-tile", ".date-tile"],
  ["layout", ".session-list", ""],
  ["month_overview", ".month-box", ""],
  ["session_tint", ".spotlight-picture,.session-thumb,.session-hero", ".spotlight-picture,.session-thumb,.session-hero"],
];
const TYPED = ["club_name", "welcome_text", "notice_text"]; // not marked: it would blink
const rank = (key) => ROWS.findIndex((row) => row[0].split(" ").includes(key));

// The keys that differ, but mode and page.
const changed = (was, now) => [...new Set([...was.keys(), ...now.keys()])]
  .filter((key) => !/^(mode|page)$/.test(key) && was.get(key) !== now.get(key));

// "top" for another page or a whole look, else the first key with a part.
function ask(was, now) {
  const keys = changed(was, now);
  if (was.get("page") !== now.get("page") || keys.length > 2) return "top";
  return keys.filter((key) => rank(key) >= 0).sort((a, b) => rank(a) - rank(b))[0];
}
if (typeof module == "object") return (module.exports = { ROWS, TYPED, changed, ask, rank });

const form = document.getElementById("appearance_form");
const frames = [...document.querySelectorAll("iframe[data-preview-mode]:not([data-fit-height])")];
if (!form || !frames.length) return;
const still = () => (matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth");
const state = new Map(frames.map((frame) => [frame, { was: new URL(frame.src).searchParams, at: 0 }]));
const side = (w) => (new URL(w.location.href).searchParams.get("page") == "session" ? 2 : 1);

// The part of a key, into view (centred, or its top 2rem down) and marked.
function show(frame, key, how, marked) {
  const w = frame.contentWindow, d = w.document, own = ROWS[rank(key)][side(w)], s = state.get(frame);
  const all = own ? [...d.querySelectorAll(own)] : [], high = w.innerHeight;
  const whole = (r) => r.top >= 0 && r.bottom <= high;
  const part = all.find((p) => whole(p.getBoundingClientRect())) || all[0]; // one in view wins
  if (!part) return false;
  const r = part.getBoundingClientRect(), left = Math.max(r.left, 0), x = left + w.scrollX, y = r.top + w.scrollY;
  if (!whole(r)) w.scrollTo({ top: y - (r.height < high ? (high - r.height) / 2 : 32), behavior: how });
  d.getElementById("pick-shown")?.remove();
  clearTimeout(s.timer);
  if (marked) {
    const mark = Object.assign(d.createElement("div"), { id: "pick-shown", ariaHidden: "true" });
    if (r.left <= 0 && r.right >= d.documentElement.clientWidth) mark.className = "wide"; // rings inside
    Object.assign(mark.style, { left: x + "px", top: y + "px",
      width: Math.min(r.right, d.documentElement.clientWidth) - left + "px", height: r.height + "px" });
    d.body.append(mark);
    s.timer = setTimeout(() => mark.remove(), 2000);
  }
  return true;
}

function loaded(frame) {
  const s = state.get(frame), w = frame.contentWindow, d = w.document, { was, via, key } = s;
  if (w.location.href == "about:blank") return;
  const now = new URLSearchParams(w.location.search), what = key || (via && ask(was, now));
  const to = (top) => w.scrollTo({ top, behavior: "instant" });
  Object.assign(s, { was: new URL(frame.src).searchParams, via: false, key: "" }); // the form, not the saved look
  w.addEventListener("pagehide", () => (s.at = w.scrollY)); // src, replace, reload
  if (what == "top") return to(0);
  d.fonts.ready.then(() => { // fonts move text
    if (w.document != d || s.key) return; // gone, or the page switching
    if (!what) return to(s.at);
    if (show(frame, what, "instant", !TYPED.includes(what))) return;
    // Only on the other page (not both alike): its button, pressed once for both.
    const other = document.querySelector("#appearance-page-switch button[aria-pressed=false]"), row = ROWS[rank(what)];
    if (key || !other || !row[3 - side(w)] || row[1] == row[2]) return to(s.at);
    for (const own of state.values()) own.key = what;
    other.click();
  });
}
const watch = new MutationObserver((list) => list.forEach((m) => (state.get(m.target).via = true)));
for (const frame of frames) {
  watch.observe(frame, { attributeFilter: ["src"] });
  frame.addEventListener("load", () => loaded(frame));
  if (frame.contentDocument?.readyState == "complete") loaded(frame);
}

// Focus: the name of a field, or of its row (the colour picker, a swatch).
form.addEventListener("focusin", (e) => {
  const key = e.target.name || /\bfield-(\w+)/.exec(e.target.closest("[class*=field-]")?.className)?.[1];
  if (rank(key) >= 0) for (const frame of frames) show(frame, key, still(), true);
});
})();
