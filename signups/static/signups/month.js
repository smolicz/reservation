// Previous and Next for the month overview's row (round 66, Rulings 2204, 2205, 2226).
(() => {
  "use strict";
  for (const box of document.querySelectorAll(".month-box")) {
    const row = box.querySelector(".months"), nav = box.querySelector(".month-nav");
    const [back, ahead] = nav ? nav.querySelectorAll("button") : [];
    if (!row || !ahead || !window.ResizeObserver) continue;
    // At an end aria-disabled, never disabled: a focused button keeps the focus.
    const mark = (b, end) => end ? b.setAttribute("aria-disabled", "true") : b.removeAttribute("aria-disabled");
    const sync = () => {
      const last = row.scrollWidth - row.clientWidth;
      nav.hidden = last < 2;
      mark(back, row.scrollLeft < 2);
      mark(ahead, row.scrollLeft > last - 2);
    };
    const go = (b, forward) => b.addEventListener("click", () => {
      const x = row.scrollLeft, starts = [...row.children].map((m) => m.offsetLeft - row.children[0].offsetLeft);
      const left = forward ? starts.find((at) => at > x + 2) : starts.findLast((at) => at < x - 2);
      if (left === undefined || b.hasAttribute("aria-disabled")) return;
      row.scrollTo({left, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
    });
    go(back, false);
    go(ahead, true);
    let queued = 0; // once a frame
    row.addEventListener("onscrollend" in window ? "scrollend" : "scroll", () => {
      queued ||= requestAnimationFrame(() => { queued = 0; sync(); });
    });
    new ResizeObserver(sync).observe(row);
  }
})();
