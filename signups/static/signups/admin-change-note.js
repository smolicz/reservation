// The note above Save (Rulings 665, 707, 708, 882). Django's calendar and clock set a
// box without an event, from outside the form: any event on the page checks again after.
(function () {
  var d = document, note = d.querySelector(".change-note"), told;
  var date = d.getElementById("id_starts_at_0"), time = d.getElementById("id_starts_at_1");
  var place = d.getElementById("id_place");
  if (!note || !date || !time || !place) return;
  var saved = note.dataset;
  // "14:00" and "14:00:00" are the same time.
  function minutes(value) {
    return value.trim().replace(/^(\d+:\d+):00$/, "$1");
  }
  function check() {
    note.hidden = date.value.trim() === saved.savedDate &&
      minutes(time.value) === minutes(saved.savedTime) &&
      place.value.trim() === saved.savedPlace.trim();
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
  addEventListener("pageshow", check); // typed values come back on reload and back
  check();
})();
