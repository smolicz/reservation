"use strict";
// Point at the preview (round 65): a click on a part of a preview goes to its field.
(function () {
const FIELDS = { header: "id_header", logo: "id_logo_upload", club: "id_club_name", cover: "id_cover_style", welcome: "id_welcome_text", background: "id_background", cards: "id_card_style", heading: "id_heading_font", accent: "id_accent" };
const doc = document, lit = "appearance-picked";
if (parent == window) {
  // The editor: a key from a preview frame, with its field (Rulings 2125, 2126). In a group of
  // cards, its chosen card, so the arrows choose; a click on the label of a group too (4961e).
  const hint = doc.querySelector(".appearance-pick-hint"), card = (f) => f.querySelector("input:checked") || f;
  let row, timer;
  if (hint && Object.values(FIELDS).some((id) => doc.getElementById(id))) hint.hidden = false;
  addEventListener("click", (e) => (e = e.target.nextElementSibling)?.role == "radiogroup" && card(e).focus());
  return addEventListener("message", (e) => {
    const f = Object.hasOwn(FIELDS, e.data?.pick) && doc.getElementById(FIELDS[e.data.pick]);
    if (e.origin != location.origin || !f || ![...doc.querySelectorAll("iframe[data-preview-mode]:not([data-fit-height])")].some((w) => w.contentWindow == e.source)) return;
    f.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    card(f).focus({ preventScroll: true });
    clearTimeout(timer);
    row?.classList.remove(lit);
    (row = f.closest(".form-row") || f.parentNode).classList.add(lit);
    timer = setTimeout(() => row.classList.remove(lit), 2000);
  });
}
// A preview frame: the parts whose fields the editor has, none for a viewer (Ruling 2125).
const parts = [...doc.querySelectorAll("[data-pick]")].filter((p) => parent.document.getElementById(FIELDS[p.dataset.pick]));
if (!parts.length) return;
const root = doc.documentElement, box = doc.body.appendChild(Object.assign(doc.createElement("div"), { id: "pick-box", hidden: true }));
let x, y, shown, frame, since = 0;
box.setAttribute("aria-hidden", "true");
// The last part at the point: the innermost, or the one drawn on top.
const under = (px, py) => parts.findLast((p) => {
  const r = p.getBoundingClientRect();
  return px >= r.left && px < r.right && py >= r.top && py < r.bottom;
});
// The box round what shows of the part, its line 2px off it so it covers no letter; the sheet
// lowers the tag by what the frame lacks above the box.
const show = (p) => {
  box.hidden = !(shown = p);
  root.toggleAttribute("data-picking", !!p);
  if (!p) return;
  const r = p.getBoundingClientRect(), at = [r.top, root.clientWidth - r.right, root.clientHeight - r.bottom, r.left].map((v) => Math.max(v - 4, 0) + "px");
  box.style.inset = at.join(" ");
  box.style.setProperty("--top", at[0]);
  box.dataset.label = p.dataset.pickLabel;
};
// Out to a part round the shown one (a gap between cards) only after a pause; till then the
// box stays on the shown one, and follows it when the page scrolls. Each move out waits its
// own pause (Ruling 2162).
const draw = (now) => {
  let p = under(x, y);
  frame = 0;
  if (p != shown && p?.contains(shown)) {
    since ||= now;
    if (now - since < 250) p = shown, soon(); else since = 0;
  } else since = 0;
  show(p);
};
const soon = () => (frame ||= requestAnimationFrame(draw));
// A tap picks at once, with no outline first (Ruling 2131).
doc.onpointermove = (e) => e.pointerType != "touch" && soon([x, y] = [e.clientX, e.clientY]);
doc.onpointerleave = () => soon((x = undefined));
window.onscroll = soon;
doc.onclick = (e) => {
  const p = under(e.clientX, e.clientY);
  if (p) parent.postMessage({ pick: p.dataset.pick }, location.origin);
};
})();
