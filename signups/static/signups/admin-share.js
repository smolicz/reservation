(function () {
  "use strict";
  var link = document.getElementById("share-link");
  if (link) {
    link.addEventListener("keydown", function (e) {
      if (e.key === "Enter") e.preventDefault();
    });
  }
  if (!navigator.clipboard) return;
  var status = document.querySelector(".share-status");
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () {
      var field = document.getElementById(button.dataset.copy);
      navigator.clipboard.writeText(field.value).then(function () {
        status.textContent = button.dataset.done;
      }, function () {
        field.select();
        status.textContent = button.dataset.failed;
      });
    });
  });
})();
