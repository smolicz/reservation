// Under the email field, a hint for a mistyped mail domain: "Did you mean …?".
// It only suggests. The form is sent as typed, and nothing here goes to the server.
(function () {
  "use strict";

  // A hint only ever points at one of these, the common ones in Switzerland.
  var SUGGESTED = [
    "gmail.com", "bluewin.ch", "gmx.ch", "gmx.net", "hotmail.com", "hotmail.ch",
    "outlook.com", "icloud.com", "yahoo.com", "sunrise.ch", "hispeed.ch", "protonmail.com"
  ];
  // Real domains, some of them near a suggested one: never "corrected".
  var KNOWN = SUGGESTED.concat([
    "googlemail.com", "gmx.de", "gmx.at", "gmx.fr", "gmx.li", "hotmail.de", "hotmail.fr",
    "hotmail.it", "outlook.de", "outlook.fr", "outlook.it", "live.com", "live.fr", "msn.com",
    "me.com", "mac.com", "yahoo.de", "yahoo.fr", "yahoo.it", "swissonline.ch", "bluemail.ch",
    "proton.me", "pm.me", "web.de", "t-online.de", "aol.com", "posteo.de", "posteo.net",
    "libero.it", "orange.fr", "free.fr"
  ]);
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
    var best = "", least = Infinity, tie = false;
    SUGGESTED.forEach(function (candidate) {
      var n = distance(domain, candidate);
      if (n < least) { best = candidate; least = n; tie = false; } else if (n === least) tie = true;
    });
    if (least === 1 || (least === 2 && domain.length >= 7)) return tie ? "" : name + "@" + best;
    var dot = domain.lastIndexOf(".");
    for (var right in TOPS) {
      if (TOPS[right].indexOf(domain.slice(dot + 1)) >= 0) {
        return name + "@" + domain.slice(0, dot + 1) + right;
      }
    }
    return "";
  }

  if (typeof module === "object") module.exports = { suggest: suggest };
  if (typeof document === "undefined") return;

  // The hint: a line under the field, its address a button that puts it in the field.
  var field = document.querySelector("input[data-hint]");
  var status = document.querySelector("#mail-hint [role=status]");
  if (field && status) {
    var words = field.getAttribute("data-hint").split("{address}");
    var shown = "";
    var show = function () {
      var address = suggest(field.value);
      if (address === shown) return; // the button stays put under a pressing finger
      shown = address;
      status.textContent = "";
      if (!address) return;
      var button = document.createElement("button");
      button.type = "button";
      button.textContent = address;
      button.addEventListener("click", function () {
        field.value = address;
        field.focus();
        shown = "";
        status.textContent = "";
      });
      status.append(words[0], button, words.slice(1).join(""));
    };
    field.addEventListener("blur", show);
    field.addEventListener("input", function () { if (shown) show(); });
  }
})();
