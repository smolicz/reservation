(function () {
  "use strict";
  var focus = document.getElementById("id_picture_focus");
  if (!focus) return;
  var where = { top: "center top", bottom: "center bottom" };
  focus.addEventListener("change", function () {
    var images = document.querySelectorAll(".picture-frame img");
    for (var i = 0; i < images.length; i++) {
      images[i].style.objectPosition = where[focus.value] || "center";
    }
  });
})();
