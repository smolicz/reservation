// The note above Save (Rulings 665, 707, 708, 882, 883). The calendar and clock set a box
// without an event, from outside the form: any event on the page checks again after.
(function () {
  var d = document, note = d.querySelector(".change-note"), told;
  var date = d.getElementById("id_starts_at_0"), time = d.getElementById("id_starts_at_1");
  var place = d.getElementById("id_place");
  if (!note || !date || !time || !place) return;
  var saved = note.dataset;
  // As numbers: "9:00" is "09:00:00", "2026-12-09" (year first) is "9.12.26" (20yy).
  function at(v, day) {
    var n = v.match(/\d+/g) || [];
    if (n.length < 2 + day || n[3]) return v;
    if (day && n[0].length < 4) n.reverse(), n[0] < 100 && (n[0] = +n[0] + 2000);
    return [+n[0], +n[1], +n[2] || 0] + "";
  }
  function check() {
    note.hidden = at(date.value, 1) == at(saved.savedDate, 1) &&
      at(time.value, 0) == at(saved.savedTime, 0) && place.value.trim() == saved.savedPlace;
  }
  ["input", "change", "focusin", "focusout", "click"].forEach(function (type, i) {
    d.addEventListener(type, function (e) {
      // Typed or ticked in the sign-ups table, not in the count.
      if (i < 2 && !told && e.target.closest("#signups-group")) {
        note.firstElementChild.after(told = d.createElement("p"));
        told.textContent = saved.notCounted;
      }
      setTimeout(check, 0);
    });
  });
  addEventListener("pageshow", check); // reload and back bring typed values back
  check();
})();
