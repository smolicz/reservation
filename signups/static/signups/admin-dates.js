// The session's dates (Rulings 787-792, 951, 952, 957, 1461, 1463): a same-day or overnight end
// follows the start's date, and «Duration:» sets the end; bubbling events tell round 45's note,
// which listens on the document. Its words are the page's. Text boxes are left alone.
(function () {
  var d = document, group = d.querySelector(".durations"), region = d.querySelector(".dates-said");
  var start = d.getElementById("id_starts_at_0"), from = d.getElementById("id_starts_at_1");
  var end = d.getElementById("id_ends_at_0"), until = d.getElementById("id_ends_at_1");
  if (!group || !region || !start || !from || !end || !until || start.type != "date" || from.type != "time") return;
  var words = group.dataset, last = start.value, wait;
  // False while a year is typed (0002, 0020, 0202 on the way to 2026).
  function day(value) {
    return /^[1-9]\d{3}-\d\d-\d\d$/.test(value) && value;
  }
  // ISO, on the clock's own numbers in any device's zone (Ruling 790).
  function at(date, minutes) {
    return new Date(Date.parse(date) + minutes * 6e4).toISOString();
  }
  // «21. Dezember 2026» (Ruling 792), once the typing pauses: only the last date is said.
  function say(text, date, time) {
    text = text.replace("{date}", date && new Date(date).toLocaleDateString(d.documentElement.lang,
      {day: "numeric", month: "long", year: "numeric", timeZone: "UTC"})).replace("{time}", time);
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
  // By the last date (Ruling 787). An end on its day or the next moves with it, at its own time;
  // a later one stays (Ruling 1461).
  function follow() {
    var date = day(start.value), next;
    if (!date || date == last) return;
    next = end.value ? [last, day(last) && at(last, 1440).slice(0, 10)].indexOf(end.value) : 0;
    if (next >= 0) {
      end.value = at(date, next * 1440).slice(0, 10);
      send(end);
      say(words.moved, end.value);
    }
    last = date;
  }
  start.addEventListener("input", follow);
  start.addEventListener("change", follow);
  // From 23:00, «2 h» ends at 01:00 the next day (Ruling 957); seconds are dropped.
  group.addEventListener("click", function (e) {
    var minutes = e.target.dataset.minutes, date = day(start.value), time = /^(\d\d):(\d\d)/.exec(from.value);
    if (!minutes) return;
    if (!date || !time) return say(words.first);
    var t = at(date, time[1] * 60 + +time[2] + +minutes);
    end.value = t.slice(0, 10);
    until.value = t.slice(11, 16);
    send(end);
    send(until);
    say(words.set, end.value, until.value);
  });
  group.hidden = false;
})();
