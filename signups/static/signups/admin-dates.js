// The session's dates (Rulings 787-792, 951, 952, 957): a same-day end follows the start's
// date, and «Duration:» sets the end. It sets the end boxes, then sends bubbling events: round
// 45's note listens on the document. Its words are the page's.
(function () {
  var d = document, group = d.querySelector(".durations"), region = d.querySelector(".dates-said");
  var start = d.getElementById("id_starts_at_0"), from = d.getElementById("id_starts_at_1");
  var end = d.getElementById("id_ends_at_0"), until = d.getElementById("id_ends_at_1");
  if (!group || !region || !start || !from || !end || !until) return;
  var words = group.dataset, last = start.value;
  // [year, month, day]; null while a year is typed (0002, 0020, 0202 on the way to 2026).
  function day(value) {
    var n = /^([1-9]\d{3})-(\d\d)-(\d\d)$/.exec(value);
    return n && [+n[1], +n[2], +n[3]];
  }
  function two(n) {
    return (n < 10 ? "0" : "") + n;
  }
  // «21. Dezember 2026» in the page's language (Ruling 792).
  function say(text, date, time) {
    region.textContent = text.replace("{date}", date && new Date(Date.UTC(date[0], date[1] - 1, date[2]))
      .toLocaleDateString(d.documentElement.lang, {day: "numeric", month: "long", year: "numeric", timeZone: "UTC"}))
      .replace("{time}", time);
  }
  function send(box) {
    ["input", "change"].forEach(function (type) {
      box.dispatchEvent(new Event(type, {bubbles: true}));
    });
  }
  // By the last date, not the one at focus: a date box sends each date on the way (Ruling
  // 787). An end on another day stays where it is.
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
    var t = new Date(Date.UTC(date[0], date[1] - 1, date[2], +time[1], +time[2] + +minutes));
    date = [t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate()];
    end.value = date[0] + "-" + two(date[1]) + "-" + two(date[2]);
    until.value = two(t.getUTCHours()) + ":" + two(t.getUTCMinutes());
    send(end);
    send(until);
    say(words.set, date, until.value);
  });
  group.hidden = false;
})();
