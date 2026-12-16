// Previous and Next for the month overview's row (round 66, Rulings 2204, 2205, 2226, 2262, 2263).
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
      // Hidden with a button focused (a phone turned): the focus goes into the row.
      if (last < 2 && nav.matches(":focus-within")) (row.querySelector("a[href]") || row.querySelector("[href],button,input,select,textarea,[tabindex]"))?.focus();
      nav.hidden = last < 2;
      mark(back, row.scrollLeft < 2);
      mark(ahead, row.scrollLeft > last - 2);
    };
    let want, queued = 0, still; // where a click sent the row: the next steps on from there
    const go = (b, forward) => b.addEventListener("click", () => {
      const x = want ?? row.scrollLeft, starts = [...row.children].map((m) => m.offsetLeft - row.children[0].offsetLeft);
      const left = forward ? starts.find((at) => at > x + 2) : starts.findLast((at) => at < x - 2);
      if (left === undefined || b.hasAttribute("aria-disabled")) return;
      row.scrollTo({left: want = left, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
    });
    go(back, false);
    go(ahead, true);
    row.addEventListener("onscrollend" in window ? "scrollend" : "scroll", (e) => {
      queued ||= requestAnimationFrame(() => { queued = 0; sync(); }); // once a frame
      // Stopped: at scrollend, or without it once still for 150 ms.
      clearTimeout(still);
      if (e.type == "scrollend") want = null; else still = setTimeout(() => want = null, 150);
    });
    new ResizeObserver(sync).observe(row);
  }
})();
