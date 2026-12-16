"use strict";
// Compare with the saved look (round 68). The words are in the page.
(() => {
const q = s => document.querySelector(s), btn = q(".appearance-compare"), said = q(".appearance-compare-said");
const row = q(".appearance-preview-row"), frames = [...(row?.querySelectorAll("iframe[data-preview-url]") || [])];
if (!btn || !said || !frames[0]) return;
// Per frame: the src set here, noted before it is set (at first its own); the src before a press.
const src = f => f.getAttribute("src"), mine = new Map(frames.map(f => [f, src(f)])), kept = new Map();
const show = on => (btn.setAttribute("aria-pressed", on), (said.hidden = !on));
// A failed save or the remove tick: a change already (Ruling 2450a).
if (q(".errornote,#id_remove_cover:checked")) btn.hidden = false;
// Any other src is a change, which ends a press.
new MutationObserver(list => {
  for (const { target: f } of list) if (mine.get(f) != src(f)) show(false), (btn.hidden = false);
}).observe(row, { attributeFilter: ["src"], subtree: true });
btn.onclick = () => {
  const on = said.hidden, page = q("#appearance-page-switch [aria-pressed=true]")?.dataset.page || "home";
  for (const f of frames) {
    const url = new URL(f.dataset.previewUrl, location.href);
    url.searchParams.set("mode", f.dataset.previewMode);
    if (!f.hasAttribute("data-fit-height")) url.searchParams.set("page", page);
    if (on) kept.set(f, src(f));
    f.src = mine.set(f, on ? url.href : kept.get(f)).get(f);
  }
  show(on);
};
})();
