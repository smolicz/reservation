"""Round 96, loose ends («Lose Enden»): Rulings 5101-5108; the builder check's 5121-5137 bind
over them, the main session's 5140-5142 over both; what the build decided is 5160a-.

docs/superpowers/specs/2026-12-17-loose-ends-design.md

The harness (5106) has its own file, tests/test_true_width.py.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_organisers_pages_tidy import needs_chromium, site

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


# --- task 2: the capacity bar in forced colours (Rulings 5101, 5127) -----------------------------

from tests.test_button_style import FORCED_VISIT  # noqa: E402

# Every capacity bar on the page as Chromium draws it, and what Highlight and CanvasText are in
# the system's colours: a probe that keeps its own (Ruling 5127).
BARS_FORCED = r"""() => {
  const probe = document.createElement("span");
  probe.style.cssText = "color: CanvasText; background: Highlight; forced-color-adjust: none";
  document.body.append(probe);
  const system = getComputedStyle(probe);
  const out = {
    forced: matchMedia("(forced-colors: active)").matches,
    highlight: system.backgroundColor, canvasText: system.color,
    families: [...document.querySelectorAll(".bar")].map((bar) => {
      const s = getComputedStyle(bar);
      return { kind: bar.className, fill: getComputedStyle(bar, "::before").backgroundColor,
               outline: [s.outlineStyle, s.outlineWidth, s.outlineColor], height: bar.getBoundingClientRect().height };
    }),
    admin: [...document.querySelectorAll(".cu-bar > span, .fs-bar > span")].map((fill) => {
      const s = getComputedStyle(fill.parentElement);
      return { kind: fill.parentElement.className, fill: getComputedStyle(fill).backgroundColor,
               border: [s.borderTopStyle, s.borderTopWidth, s.borderTopColor] };
    }),
  };
  probe.remove();
  return out;
}"""


def in_forced_colours(sites, visits) -> list:
    """What each visit found, each page in forced colours in the scheme the visit names."""
    out = subprocess.run(["node", "-e", FORCED_VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def the_three_states():
    """A session with room (3 of 15), one with few places left (4 of 7) and a full one (7 of 7)."""
    room = make_session(title="Basteln", max_people=15)
    make_signup(room, adults=2, children=1)
    few = make_session(title="Waldtag", max_people=7)
    make_signup(few, adults=2, children=2)
    full = make_session(title="Kinderflohmarkt", max_people=7)
    make_signup(full, adults=3, children=4)
    return {"room": room, "few": few, "full": full}


@needs_chromium
def test_in_forced_colours_the_families_bar_keeps_its_edge_and_a_highlight_fill(client):
    """Ruling 5101: in the system's light and dark colours, the bar on the session page with room,
    with few places left and full is outlined 1 px in CanvasText and filled in Highlight; before,
    it had no edge and its fill was Canvas, so it disappeared."""
    sessions = the_three_states()
    sites, visits = {}, []
    for state, session in sessions.items():
        url = reverse("session_detail", args=[session.public_id])
        sites[state] = site(client, [url])
        visits += [{"site": state, "url": url, "width": 390, "scheme": scheme, "measure": BARS_FORCED}
                   for scheme in ("light", "dark")]
    for visit, seen in zip(visits, in_forced_colours(sites, visits), strict=True):
        where = (visit["site"], visit["scheme"])
        assert seen["forced"] and len(seen["families"]) == 1, where
        (bar,) = seen["families"]
        assert bar["kind"] == {"room": "bar", "few": "bar is-few", "full": "bar is-full"}[visit["site"]], where
        assert bar["fill"] == seen["highlight"], (where, bar, seen["highlight"])
        assert bar["outline"] == ["solid", "1px", seen["canvasText"]], (where, bar)
        assert bar["height"] > 0, where


@needs_chromium
def test_in_forced_colours_the_admin_bars_fill_in_highlight(admin_client):
    """Ruling 5101: «Coming up» (room, few, full and an empty one), «First steps» and the sessions
    list: every bar keeps its 1 px CanvasText border and fills in Highlight, not Canvas."""
    the_three_states()
    make_session(title="Leer", max_people=10)
    cache.clear()
    urls = ["/admin/", reverse("admin:signups_session_changelist")]
    sites = {"admin": site(admin_client, urls)}
    visits = [{"site": "admin", "url": url, "width": 390, "scheme": scheme, "measure": BARS_FORCED}
              for url in urls for scheme in ("light", "dark")]
    for visit, seen in zip(visits, in_forced_colours(sites, visits), strict=True):
        where = (visit["url"], visit["scheme"])
        kinds = sorted(bar["kind"] for bar in seen["admin"])
        if visit["url"] == "/admin/":
            assert kinds == ["cu-bar", "cu-bar", "cu-bar gl-few", "cu-bar gl-full", "fs-bar"], (where, kinds)
        else:
            assert kinds == ["cu-bar", "cu-bar", "cu-bar gl-few", "cu-bar gl-full"], (where, kinds)
        for bar in seen["admin"]:
            assert bar["fill"] == seen["highlight"], (where, bar, seen["highlight"])
            assert bar["border"] == ["solid", "1px", seen["canvasText"]], (where, bar)


FORCED_BLOCK = """/* Forced colours (Ruling 5101): the bar keeps an edge and its fill in the system's own colours. */
@media (forced-colors: active) {
  .bar { outline: 1px solid CanvasText; }
  .bar[class]::before { background: Highlight; }
}
"""


def test_the_forced_rules_come_last_and_hold_only_the_edge_and_the_fill():
    """The forced block comes last in status.css and holds only the edge and the fill; the
    admin's rule sits in admin-glance's own forced block (Ruling 5101)."""
    from tests.test_card_style import rules

    css = (ROOT / "signups/static/signups/status.css").read_text(encoding="utf-8")
    forced = [(head, body) for where, head, body in rules(css) if where == ("@media (forced-colors: active)",)]
    assert forced == [(".bar", [("outline", "1px solid CanvasText")]),
                      (".bar[class]::before", [("background", "Highlight")])]
    # Last in the sheet, so its fill wins over .bar.is-few::before and .bar.is-full::before.
    assert css[css.index("/* Forced colours"):] == FORCED_BLOCK
    glance = (ROOT / "signups/static/signups/admin-glance.css").read_text(encoding="utf-8")
    assert glance.count("@media (forced-colors:active)") == 1
    assert re.search(r"@media \(forced-colors:active\)\{[^@]*\.cu-bar\[class\] span,\.first-steps \.fs-bar\[class\] span"
                     r"\{background:Highlight\}", glance)

