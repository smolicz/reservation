// Under the email field, a hint for a mistyped mail domain: "Did you mean …?".
// It only suggests: the form is sent as typed. What was typed is kept in this tab
// (sessionStorage), so "Check your email" can name the address and a link can bring
// it back to correct. Nothing here goes to the server.
(function () {
  "use strict";

  // A hint only ever points at one of these, the common ones in Switzerland.
  var SUGGESTED = [
    "gmail.com", "bluewin.ch", "gmx.ch", "gmx.net", "hotmail.com", "hotmail.ch",
    "outlook.com", "icloud.com", "yahoo.com", "sunrise.ch", "hispeed.ch", "protonmail.com"
  ];
  // Real domains, some of them near a suggested one: never "corrected".
  var KNOWN = SUGGESTED.concat([
    "googlemail.com", "gmx.de", "gmx.at", "gmx.fr", "gmx.li", "gmx.com", "hotmail.de", "hotmail.fr",
    "hotmail.it", "outlook.de", "outlook.fr", "outlook.it", "live.com", "live.fr", "msn.com",
    "me.com", "mac.com", "yahoo.de", "yahoo.fr", "yahoo.it", "swissonline.ch", "bluemail.ch",
    "protonmail.ch", "proton.me", "pm.me", "web.de", "t-online.de", "aol.com", "posteo.de", "posteo.net",
    "libero.it", "orange.fr", "free.fr", "mail.com", "email.com", "ymail.com"
  ]);
  // A domain per country: the name with a two-letter top level that is not a mistype
  // below (hotmail.es, yahoo.co) is left as typed.
  var PROVIDERS = ["hotmail", "outlook", "live", "yahoo", "gmx", "msn"];
  // Mistyped top levels, under the right one.
  var TOPS = {
    com: ["con", "cmo", "comm", "cm", "om", "vom", "xom"],
    ch: ["chh", "hc", "cg", "vh"],
    net: ["ner", "nte"]
  };

  // How many letters to add, drop, change or swap with a neighbour to get from a to b.
  function distance(a, b) {
    var d = [], i, j;
    for (i = 0; i <= a.length; i++) d.push([i]);
    for (j = 1; j <= b.length; j++) d[0][j] = j;
    for (i = 1; i <= a.length; i++) {
      for (j = 1; j <= b.length; j++) {
        d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1,
          d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
          d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
        }
      }
    }
    return d[a.length][b.length];
  }

  // The address with its domain put right, or "" when there is nothing to suggest.
  function suggest(address) {
    address = String(address).trim();
    var at = address.lastIndexOf("@");
    if (at < 1) return "";
    var name = address.slice(0, at); // kept exactly as typed
    var domain = address.slice(at + 1).toLowerCase();
    if (domain.indexOf(".") < 0 || KNOWN.indexOf(domain) >= 0) return "";
    var dot = domain.lastIndexOf("."), top = domain.slice(dot + 1);
    if (PROVIDERS.indexOf(domain.slice(0, dot)) >= 0 && /^[a-z]{2}$/.test(top) && !mistyped(top)) return "";
    var best = "", least = Infinity, tie = false;
    SUGGESTED.forEach(function (candidate) {
      var n = distance(domain, candidate);
      if (n < least) { best = candidate; least = n; tie = false; } else if (n === least) tie = true;
    });
    if (least === 1 || (least === 2 && domain.length >= 7)) return tie ? "" : name + "@" + best;
    var right = mistyped(top);
    return right ? name + "@" + domain.slice(0, dot + 1) + right : "";
  }

  // The top level meant by a mistyped one ("con" → "com"), or "".
  function mistyped(top) {
    for (var right in TOPS) if (TOPS[right].indexOf(top) >= 0) return right;
    return "";
  }

  if (typeof module === "object") module.exports = { suggest: suggest };
  if (typeof document === "undefined") return;

  // The hint: a line under the field, its address a button that puts it in the field.
  var field = document.querySelector("input[data-hint]");
  var status = document.querySelector("#mail-hint [role=status]");
  var words = field && field.getAttribute("data-hint").split("{address}");
  var shown = "", sending = false; // sending: the form is on its way, no more hints
  function clear() { shown = ""; status.textContent = ""; }
  // The hint for what the field holds; one already shown is left as it is.
  function show() {
    if (!field || !status || sending) return;
    var address = suggest(field.value);
    if (address === shown) return;
    clear();
    if (!address) return;
    shown = address;
    var button = document.createElement("button");
    button.type = "button";
    // The rest of the sentence ("?") is in the button too: it wraps with a long address.
    button.textContent = address + words.slice(1).join("");
    button.addEventListener("click", function () {
      field.value = address;
      // As typing would: errors.js takes the field's error away (Ruling 3654a).
      field.dispatchEvent(new Event("input", { bubbles: true }));
      field.focus();
      clear();
    });
    status.append(words[0], button);
  }
  if (field && status) {
    // The line moves what is below it. Shown while a press is under way (the press on
    // "Sign up" that takes the focus away), it would push the button from under the
    // finger before the click, and the click would be lost. So it waits for the click.
    var pressing = false, waiting = false;
    document.addEventListener("pointerdown", function () { pressing = true; }, true);
    ["click", "pointercancel", "keydown"].forEach(function (type) {
      document.addEventListener(type, function () {
        pressing = false;
        if (waiting) { waiting = false; setTimeout(show, 0); } // after the click is done
      }, true);
    });
    field.addEventListener("blur", function () {
      if (pressing) waiting = true; else show();
    });
    // Typing only clears a hint that no longer fits, so the live region speaks at most
    // once per visit to the field.
    field.addEventListener("input", function () {
      if (shown && suggest(field.value) !== shown) clear();
    });
    // Back from the next page (the back-forward cache): hints again.
    window.addEventListener("pageshow", function () { sending = false; });
    // Back with errors and an address in the field: its hint at once (Ruling 616).
    if (field.value) show();
  }

  // What was typed, per session, until the tab closes. Storage errors (private mode,
  // a full quota) are ignored.
  function key(id) { return "signup:" + id; }
  function remember(id, entry) {
    try { sessionStorage.setItem(key(id), JSON.stringify(entry)); } catch (e) { /* ignored */ }
  }
  function recall(id) {
    try { return JSON.parse(sessionStorage.getItem(key(id))); } catch (e) { return null; }
  }
  function forget(id) {
    try { sessionStorage.removeItem(key(id)); } catch (e) { /* ignored */ }
  }

  var FIELDS = ["name", "email", "adults", "children"];
  var form = document.querySelector("form[data-session]");
  if (form) {
    var id = form.getAttribute("data-session");
    // Shown with errors: this attempt never appears on a later "Check your email".
    if (form.parentNode.querySelector(".errorlist, [role=alert]")) forget(id);
    // Back from "Not your address?": the form as it was sent, the address selected.
    var entry = location.hash === "#fix-address" && recall(id);
    if (entry) {
      FIELDS.forEach(function (name) {
        var input = form.elements.namedItem(name);
        if (!input || typeof entry[name] !== "string") return;
        input.value = entry[name];
        input.dispatchEvent(new Event("input", { bubbles: true })); // the − and + follow
      });
      var email = form.elements.namedItem("email");
      email.focus();
      email.select();
      show(); // the hint for the address they came back to correct, at once
      forget(id); // done its work: a reload brings nothing back
      history.replaceState(null, "", location.pathname + location.search);
    }
    form.addEventListener("submit", function () {
      sending = true;
      var sent = {};
      FIELDS.forEach(function (name) {
        var input = form.elements.namedItem(name);
        if (input) sent[name] = input.value.trim();
      });
      remember(id, sent);
    });
  }

  // "Check your email": the address it went to, in this tab only.
  var line = document.querySelector("[data-sent-to]");
  var box = line && line.closest("[data-session]");
  var stored = box && recall(box.getAttribute("data-session"));
  if (stored && stored.email) {
    var strong = document.createElement("strong");
    strong.textContent = stored.email;
    var parts = line.getAttribute("data-sent-to").split("{address}");
    line.append(parts[0], strong, parts.slice(1).join(""));
    box.hidden = false;
  }
})();
