// At the door (Rulings 676, 690): a tick saves without a reload. Without this script
// each form posts and the page comes back at its row. The server writes every word.
(function () {
  var live = document.querySelector(".attendance-live");
  if (!live) return;
  document.addEventListener("submit", function (event) {
    var form = event.target;
    var button = form.querySelector("button.arrive");
    if (!button) return;
    event.preventDefault();
    if (button.disabled) return;
    var fd = new FormData(form);
    fd.set("arrived", button.value);
    var focused = document.activeElement === button;
    button.disabled = true;
    fetch(form.action, {
      method: "POST",
      body: fd,
      headers: { "X-Requested-With": "fetch" },
      credentials: "same-origin"
    }).then(function (response) {
      if (!response.ok) throw new Error(response.status);
      return response.json();
    }).then(function (data) {
      if (typeof data.line !== "string") throw new Error("line");
      var next = data.arrived ? "0" : "1";
      button.setAttribute("aria-pressed", String(!!data.arrived));
      button.value = next;
      form.querySelector("input[name=arrived]").value = next;
      // Paper says what the button says (Ruling 975).
      var square = form.parentNode.querySelector(".tick");
      if (square) square.textContent = data.arrived ? "\u2713" : "";
      live.textContent = data.line;
      var step = document.querySelector(".attendance-no-shows button");
      if (step) { step.textContent = data.step; step.disabled = !data.absent; }
    }).catch(function () {
      // A tick that did not save never looks saved: the button stays as it was.
      live.textContent = live.dataset.error;
    }).then(function () {
      button.disabled = false;
      // Disabling a button can take the keyboard's focus away; give it back.
      if (focused && document.activeElement === document.body) button.focus();
    });
  });
})();
