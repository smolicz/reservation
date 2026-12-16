// The note above Save (Rulings 665, 707, 708): shown while the start or the place differs
// from the saved session. Django's calendar and clock set a box without any event, and
// hang from the body, outside the form: every event on the page checks again just after.
(function () {
  var note = document.querySelector(".change-note");
  var date = document.getElementById("id_starts_at_0");
  var time = document.getElementById("id_starts_at_1");
  var place = document.getElementById("id_place");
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
  ["input", "change", "focusin", "focusout", "click"].forEach(function (type) {
    document.addEventListener(type, function () { setTimeout(check, 0); });
  });
  // Browsers bring typed values back on reload and on the way back.
  window.addEventListener("pageshow", check);
  check();
})();
