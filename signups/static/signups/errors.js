// An error goes when its field changes (Ruling 3604): its message, aria-invalid and id in
// aria-describedby; the people's with either number. The summary stays until a submit.
(function () {
  "use strict";
  function drop(field, id) {
    var list = document.getElementById(id);
    if (list) list.remove();
    var rest = (field.getAttribute("aria-describedby") || "").split(" ").filter(function (t) { return t && t !== id; });
    if (rest.length) field.setAttribute("aria-describedby", rest.join(" "));
    else field.removeAttribute("aria-describedby");
  }
  document.addEventListener("input", function (e) {
    var field = e.target;
    if (field.getAttribute("aria-invalid") === "true") {
      field.removeAttribute("aria-invalid");
      drop(field, field.id + "_error");
    }
    if (field.hasAttribute("data-stepper") && document.getElementById("people-error"))
      document.querySelectorAll("[data-stepper]").forEach(function (n) { drop(n, "people-error"); });
  });
})();
