// Small progressive enhancements; every page works without this file.
(function () {
  "use strict";

  // Ask before destructive buttons.
  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-confirm]");
    if (button && !window.confirm(button.getAttribute("data-confirm"))) event.preventDefault();
    if (event.target.closest("button.print")) window.print();
  });

  // Category tabs on the salon page: show one category (without this, the links jump to it).
  var tabs = document.querySelectorAll(".category-tabs a[data-category]");
  tabs.forEach(function (tab) {
    tab.addEventListener("click", function (event) {
      event.preventDefault();
      var chosen = tab.getAttribute("data-category");
      tabs.forEach(function (other) { other.setAttribute("aria-current", other === tab ? "true" : "false"); });
      document.querySelectorAll("details.category").forEach(function (details) {
        var show = !chosen || details.id === "cat-" + chosen;
        details.hidden = !show;
        if (chosen && show) details.open = true;
      });
    });
  });

  // How many services are chosen, next to the booking button (hidden without this file).
  var picker = document.querySelector("form.service-picker");
  var counter = document.querySelector("[data-chosen-count]");
  if (picker && counter) {
    var count = function () { counter.textContent = String(picker.querySelectorAll('input[name="s"]:checked').length); };
    picker.addEventListener("change", count);
    window.addEventListener("pageshow", count);
    count();
    counter.parentNode.hidden = false;
  }

  // Favourite salons, kept only in this browser. Under the platform's domain a cookie shared by
  // all salon addresses is used, so the platform's start page can list them.
  var KEY = "favsalons";
  var platform = document.body.getAttribute("data-platform-domain") || "";
  var shared = platform && (location.hostname === platform || location.hostname.slice(-platform.length - 1) === "." + platform);
  function parse(text) {
    try { var v = JSON.parse(text || "{}"); return v && typeof v === "object" ? v : {}; } catch (e) { return {}; }
  }
  function load() {
    if (shared) {
      var match = document.cookie.match(/(?:^|; )favsalons=([^;]*)/);
      return parse(match ? decodeURIComponent(match[1]) : "");
    }
    try { return parse(localStorage.getItem(KEY)); } catch (e) { return {}; }
  }
  function save(v) {
    var text = JSON.stringify(v);
    if (shared) {
      document.cookie = KEY + "=" + encodeURIComponent(text) + "; domain=" + platform + "; path=/; max-age=31536000; samesite=lax" + (location.protocol === "https:" ? "; secure" : "");
      return;
    }
    try { localStorage.setItem(KEY, text); } catch (e) { /* storage disabled */ }
  }

  document.querySelectorAll("[data-fav]").forEach(function (button) {
    var slug = button.getAttribute("data-fav");
    var favs = load();
    var labelOn = button.textContent;
    function render() { button.setAttribute("aria-pressed", favs[slug] ? "true" : "false"); button.textContent = (favs[slug] ? "♥ " : "♡ ") + labelOn; }
    button.hidden = false;
    render();
    button.addEventListener("click", function () {
      favs = load();
      if (favs[slug]) { delete favs[slug]; }
      else { favs[slug] = { name: button.getAttribute("data-name"), url: window.location.origin + "/" }; }
      save(favs);
      render();
    });
  });

  var list = document.querySelector("[data-favourites]");
  if (list) {
    var favs = load();
    var keys = Object.keys(favs);
    keys.forEach(function (slug) {
      var entry = favs[slug];
      if (!entry || typeof entry.url !== "string" || !/^https?:\/\//.test(entry.url)) return;
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.href = entry.url;
      a.textContent = String(entry.name || slug);
      li.appendChild(a);
      list.appendChild(li);
    });
    if (list.children.length) list.closest("section").hidden = false;
  }
})();
