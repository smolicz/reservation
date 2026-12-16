// The session's dates (Rulings 787-792, 951, 952, 957): a same-day end follows the start's
// date, and «Duration:» sets the end. It sets the end boxes, then sends bubbling events for
// round 45's note, which listens on the document. Its words are the page's.
(function () {
  var d = document, group = d.querySelector(".durations"), region = d.querySelector(".dates-said");
  var start = d.getElementById("id_starts_at_0"), from = d.getElementById("id_starts_at_1");
  var end = d.getElementById("id_ends_at_0"), until = d.getElementById("id_ends_at_1");
  if (!group || !region || !start || !from || !end || !until) return;
  var words = group.dataset, last = start.value, wait;
  // [year, month, day]; null while a year is typed (0002, 0020, 0202 on the way to 2026).
  function day(value) {
    var n = /^([1-9]\d{3})-(\d\d)-(\d\d)$/.exec(value);
    return n && [+n[1], +n[2], +n[3]];
  }
  // «21. Dezember 2026» in the page's language (Ruling 792), once the typing pauses: a date
  // box sends each date on the way, and only the last is said.
  function say(text, date, time) {
    text = text.replace("{date}", date && new Date(Date.UTC(date[0], date[1] - 1, date[2]))
      .toLocaleDateString(d.documentElement.lang, {day: "numeric", month: "long", year: "numeric", timeZone: "UTC"}))
      .replace("{time}", time);
    clearTimeout(wait);
    wait = setTimeout(function () {
      region.textContent = text;
    }, 500);
  }
  function send(box) {
    ["input", "change"].forEach(function (type) {
      box.dispatchEvent(new Event(type, {bubbles: true}));
    });
  }
  // By the last date, not the one at focus (Ruling 787). An end on another day stays.
  function follow() {
    var date = day(start.value);
    if (!date || start.value == last) return;
    if (!end.value || end.value == last) {
      end.value = start.value;
      send(end);
      say(words.moved, date);
    }
    last = start.value;
  }
  start.addEventListener("input", follow);
  start.addEventListener("change", follow);
  // The start plus the minutes on the clock's own numbers, whatever the device's zone: from
  // 23:00, «2 h» ends at 01:00 the next day (Rulings 790, 957). Seconds are dropped.
  group.addEventListener("click", function (e) {
    var minutes = e.target.dataset.minutes, date = day(start.value), time = /^(\d\d):(\d\d)/.exec(from.value);
    if (!minutes) return;
    if (!date || !time) return say(words.first);
    var t = new Date(Date.UTC(date[0], date[1] - 1, date[2], +time[1], +time[2] + +minutes)).toISOString();
    end.value = t.slice(0, 10);
    until.value = t.slice(11, 16);
    send(end);
    send(until);
    say(words.set, day(end.value), until.value);
  });
  group.hidden = false;
})();
