(function () {
  "use strict";
  var options = document.currentScript.dataset;
  var focus = document.getElementById(options.focus || "id_picture_focus");
  if (!focus) return;
  var where = { top: "center top", bottom: "center bottom" };
  function show() {
    var images = document.querySelectorAll(options.frames || ".picture-frame img");
    for (var i = 0; i < images.length; i++) {
      images[i].style.objectPosition = where[focus.value] || "center";
    }
  }
  focus.addEventListener("change", show);
  // After a failed save, or when the browser restores the form, the select can
  // already show another choice than the saved picture.
  show();
})();
