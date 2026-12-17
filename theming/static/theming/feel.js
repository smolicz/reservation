"use strict";
// A feel in one click (round 94): five shapes at once; its words come from the page.
(function () {
const form = document.getElementById("appearance_form");
const row = document.querySelector(".appearance-feel");
if (!form || !row) return;
// Enter on a card would save the page (Rulings 4923, 4941).
form.addEventListener("keydown", (e) => e.key == "Enter" && e.target.type == "radio" && e.preventDefault());
const NAMES = ["corners", "card_style", "buttons", "edge", "pattern"], fields = form.elements;
if (!NAMES.every((n) => fields[n])) return;
const buttons = [...row.querySelectorAll("button")], back = buttons.pop(), sets = buttons.map((b) => b.dataset);
const now = () => Object.fromEntries(NAMES.map((n) => [n, fields[n].value]));
const same = (a, b) => !!a && NAMES.every((n) => a[n] == b[n]);
let kept, last, busy;
// As by hand: the value, and change on the chosen radio (Ruling 4910). One sync after the
// five: halfway, «As before» lost the focus (4961a).
const put = (look) => {
  busy = 1;
  for (const n of NAMES) {
    const own = fields[n];
    if (own.value != look[n]) {
      own.value = look[n];
      (own.options ? own : [...own].find((r) => r.checked)).dispatchEvent(new Event("change", { bubbles: true }));
    }
  }
  busy = 0;
  sync();
};
// «As before» while the form has the five kept or the last feel's (Ruling 4929).
const sync = () => {
  if (busy) return;
  const look = now();
  buttons.forEach((b, i) => b.setAttribute("aria-pressed", same(sets[i], look)));
  back.hidden = !same(kept, look) && !(kept && same(last, look));
  back.setAttribute("aria-pressed", same(kept, look));
};
buttons.forEach((b, i) => b.addEventListener("click", () => {
  const look = now();
  if (!sets.some((s) => same(s, look))) kept = look; // the form's own five (Ruling 4911)
  put((last = sets[i]));
}));
back.addEventListener("click", () => put(kept));
form.addEventListener("input", sync);
form.addEventListener("change", sync);
// The ready-made styles set the corners with no event; Back may restore the form.
form.addEventListener("click", () => setTimeout(sync));
addEventListener("pageshow", () => setTimeout(sync));
row.hidden = false;
sync();
})();
