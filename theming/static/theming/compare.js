"use strict";
// Compare with the saved look (round 68). The words are in the page.
(() => {
const q = s => document.querySelector(s), btn = q(".appearance-compare"), said = q(".appearance-compare-said");
const frames = document.querySelectorAll("iframe[data-preview-url]"), row = q(".appearance-preview-row");
if (!btn || !said || !row || !frames[0]) return;
const mine = new Map(), kept = new Map();
// The first frame: its query, any order, \r\n as \n (2450d).
const look = () => [...new URL(frames[0].src).searchParams].sort().join().replace(/\r/g, "");
const start = look(), show = on => (btn.setAttribute("aria-pressed", on), (said.hidden = !on));
btn.hidden = !q(".errornote,#id_remove_cover:checked"); // 2450a
// Set elsewhere: ends a press, unless it is the one kept (2450e).
new MutationObserver(list => {
  for (const { target: f } of list) {
    if (f.src == mine.get(f)) continue;
    if (!said.hidden && f.src == kept.get(f)) f.src = mine.get(f);
    else show(false), (btn.hidden &&= look() == start);
  }
}).observe(row, { attributeFilter: ["src"], subtree: true });
btn.onclick = () => {
  const on = said.hidden, page = q("#appearance-page-switch [aria-pressed=true]")?.dataset.page || "home";
  for (const f of frames) {
    if (on) kept.set(f, f.src);
    // Mode and page only (2450f).
    f.src = on ? f.dataset.previewUrl + "?mode=" + f.dataset.previewMode + ("fitHeight" in f.dataset ? "" : "&page=" + page) : kept.get(f);
    mine.set(f, f.src);
  }
  show(on);
};
})();
