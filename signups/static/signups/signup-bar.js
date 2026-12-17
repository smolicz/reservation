/* Round 79 (Ruling 3422): the sign-up bar hides, keeping its room, while any of the
   form is on screen. */
(() => {
  const bar = document.querySelector(".signup-bar"), form = document.getElementById("signup");
  if (bar && form && "IntersectionObserver" in window) new IntersectionObserver((seen) => {
    bar.style.visibility = seen[seen.length - 1].isIntersecting ? "hidden" : "";
  }, { rootMargin: "0px 0px 16px" }).observe(form);
})();
