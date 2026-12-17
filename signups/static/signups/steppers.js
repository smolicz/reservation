// Puts a − and a + button around each number field marked data-stepper.
// The field stays the source of truth: people can still type in it, and the
// form works the same without this script.
(function () {
  "use strict";

  function bound(value, fallback) {
    var n = parseInt(value, 10);
    return isNaN(n) ? fallback : n;
  }

  function stepper(input) {
    // Announce "Adults: 3", not a bare number.
    var field = input.labels && input.labels[0] ? input.labels[0].textContent.trim() : "";
    var status = document.createElement("span");
    status.className = "vh";
    status.setAttribute("aria-live", "polite");

    function button(label, text, step) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "step";
      b.textContent = text;
      b.setAttribute("aria-label", label);
      b.setAttribute("aria-controls", input.id);
      b.addEventListener("click", function () {
        if (b.getAttribute("aria-disabled") === "true") return;
        var min = bound(input.min, -Infinity);
        var max = bound(input.max, Infinity);
        var value = Math.min(max, Math.max(min, bound(input.value, 0) + step));
        if (String(value) === input.value) return;
        input.value = value;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
        status.textContent = field ? field + ": " + value : value;
      });
      return b;
    }

    var less = button(input.dataset.less, "−", -1);
    var more = button(input.dataset.more, "+", 1);

    // Dimmed, not disabled, at the ends, so keyboard focus stays put.
    function sync() {
      var value = bound(input.value, NaN);
      less.setAttribute("aria-disabled", value <= bound(input.min, -Infinity));
      more.setAttribute("aria-disabled", value >= bound(input.max, Infinity));
    }

    var wrap = document.createElement("div");
    wrap.className = "stepper";
    input.parentNode.insertBefore(wrap, input);
    wrap.append(less, input, more, status);
    input.addEventListener("input", sync);
    sync();
  }

  document.querySelectorAll("input[data-stepper]").forEach(stepper);
  // A form back with errors, or the question before deregistering: focus goes there. Not
  // autofocus: a page with a fragment skips it (Ruling 613). The fragment (#signup,
  // #deregister) then moves focus to the page, or to the card when it scrolls (from 60rem,
  // Ruling 3450h), so at load it comes back, unless something else has it (Ruling 626k).
  var first = document.querySelector("[data-focus]"); if (first) first.focus();
  addEventListener("load", function () { var at = document.activeElement; if (first && at !== first && at.contains(first)) first.focus(); });
})();
