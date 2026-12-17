// Rulings 3422, 3452a: the bar hides while the form is in view, unless it has focus.
{
  const bar = document.querySelector(".signup-bar"), form = document.getElementById("signup");
  let near, hide = () => bar.style.visibility = near && document.activeElement != bar ? "hidden" : "";
  if (bar && form && "IntersectionObserver" in window) bar.onblur = hide, new IntersectionObserver(
    (seen) => hide(near = seen[seen.length - 1].isIntersecting), { rootMargin: "0px 0px 16px" }).observe(form);
}
