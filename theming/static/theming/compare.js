"use strict";
// Compare with the saved look (round 68). The words are in the page.
(() => {
const q = s => document.querySelector(s), btn = q(".appearance-compare"), said = q(".appearance-compare-said");
const frames = document.querySelectorAll("iframe[data-preview-url]"), row = q(".appearance-preview-row");
if (!btn || !said || !row || !frames[0]) return;
// A look: any order, \r\n as \n, no mode or page (2450d, 2462, 2464).
const look = (url = frames[0].src) => [...new URL(url, location.href).searchParams]
  .filter(([key]) => !/^(mode|page)$/.test(key)).sort().join().replace(/\r/g, "");
const start = look(), show = on => (btn.setAttribute("aria-pressed", on), (said.hidden = !on));
btn.hidden = !q(".errornote,#id_remove_cover:checked"); // 2450a
// Saved (2450f) or src, in place: no history entry (2461).
const go = (f, on, page = q("#appearance-page-switch [aria-pressed=true]")?.dataset.page || "home") =>
  f.contentWindow.location.replace(on ? f.dataset.previewUrl + "?mode=" + f.dataset.previewMode + ("fitHeight" in f.dataset ? "" : "&page=" + page) : f.src);
const press = on => { show(on); for (const f of frames) go(f, on); };
// Set elsewhere: a new look ends a press (2450e).
new MutationObserver(list => {
  if (!said.hidden && list.every(m => look(m.oldValue) == look(m.target.src))) list.forEach(m => go(m.target, 1));
  else show(false), (btn.hidden &&= look() == start);
}).observe(row, { attributeFilter: ["src"], attributeOldValue: true, subtree: true });
// Pressed: a load of src goes back to saved, another look ends it (2461).
for (const f of frames) f.addEventListener("load", () => {
  const at = look(f.contentWindow.location.href);
  if (!said.hidden && at) at == look(f.src) ? go(f, 1) : press(false);
});
btn.onclick = () => press(said.hidden);
})();
