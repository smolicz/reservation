// Shows the "Tell others" button where the phone can share or copy.
// Without JavaScript, or without either API, the button stays hidden.
(function () {
  "use strict";

  var button = document.querySelector("[data-share]");
  if (!button) return;
  var status = button.parentNode.querySelector(".share-status");
  var url = button.getAttribute("data-url");

  function say(text) {
    if (!status) return;
    // Empty first, so a second copy is announced again.
    status.textContent = "";
    setTimeout(function () { status.textContent = text; }, 50);
  }

  function copy() {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(url).then(function () {
      say(button.getAttribute("data-done"));
    }, function () {});
  }

  if (navigator.share) {
    button.hidden = false;
    button.addEventListener("click", function () {
      navigator.share({
        title: button.getAttribute("data-title"),
        text: button.getAttribute("data-text"),
        url: url
      }).catch(function (error) {
        // Closing the share sheet is not an error; anything else falls back to copying.
        if (!error || error.name !== "AbortError") copy();
      });
    });
  } else if (navigator.clipboard) {
    button.hidden = false;
    button.addEventListener("click", copy);
  }
})();
