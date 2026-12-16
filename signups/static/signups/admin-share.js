(function () {
  "use strict";
  var link = document.getElementById("share-link");
  if (link) {
    link.addEventListener("keydown", function (e) {
      if (e.key === "Enter") e.preventDefault();
    });
  }
  var status = document.querySelector(".share-status");
  function say(text) {
    // Empty first, so a second copy is announced again.
    status.textContent = "";
    setTimeout(function () { status.textContent = text; }, 50);
  }

  function canSharePictures() {
    try {
      return Boolean(window.File && navigator.canShare &&
        navigator.canShare({files: [new File([""], "x.png", {type: "image/png"})]}));
    } catch (e) {
      return false;
    }
  }

  // The share picture goes to the phone's share sheet where the browser can share
  // files; everyone else has the download link.
  var shareFile = document.querySelector("[data-share-file]");
  if (shareFile && canSharePictures()) {
    var download = document.getElementById(shareFile.dataset.download);
    var file = null;
    // Fetched ahead: Safari opens the share sheet only straight from the tap.
    fetch(shareFile.dataset.shareFile, {credentials: "same-origin"}).then(function (response) {
      if (!response.ok) throw new Error(String(response.status));
      return response.blob();
    }).then(function (blob) {
      file = new File([blob], download.getAttribute("download"), {type: "image/png"});
      shareFile.hidden = false;
    }, function () {
      // The button stays hidden; the download link still works.
    });
    var message = document.getElementById("share-text");
    shareFile.addEventListener("click", function () {
      if (!file) return;
      // The message goes along when the browser can share both: its link is tappable.
      var data = {files: [file], title: shareFile.dataset.title};
      var withText = {files: [file], title: shareFile.dataset.title, text: message ? message.value : ""};
      if (withText.text && navigator.canShare(withText)) data = withText;
      navigator.share(data).then(function () {}, function (error) {
        if (error && error.name === "AbortError") return; // the sheet was closed
        download.click();
      });
    });
  }

  if (!navigator.clipboard) return;
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () {
      var field = document.getElementById(button.dataset.copy);
      navigator.clipboard.writeText(field.value).then(function () {
        say(button.dataset.done);
      }, function () {
        field.select();
        say(button.dataset.failed);
      });
    });
  });
})();
