// Shows the "Tell others" button where the phone can share or copy.
// Without JavaScript, or without either API, the button stays hidden.
(function () {
  "use strict";

  var button = document.querySelector("[data-share]");
  if (!button) return;
  var status = button.parentNode.querySelector(".share-status");
  var url = button.getAttribute("data-url");

  if (navigator.share) {
    button.hidden = false;
    button.addEventListener("click", function () {
      navigator.share({
        title: button.getAttribute("data-title"),
        text: button.getAttribute("data-text"),
        url: url
      }).catch(function (error) {
        if (error && error.name !== "AbortError") throw error;
      });
    });
  } else if (navigator.clipboard) {
    button.hidden = false;
    button.addEventListener("click", function () {
      navigator.clipboard.writeText(url).then(function () {
        if (status) status.textContent = button.getAttribute("data-done");
      });
    });
  }
})();
