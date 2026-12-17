"""Round 96, a phone's width is the true width (Rulings 5106, 5122-5126, 5161b, 5161c).

docs/superpowers/specs/2026-12-17-loose-ends-design.md

Every Chromium visit up to 430 px is launched as a phone shows a page, with scrollbars that take
no room, so 320 lays out at 320. Wider visits keep a desktop's 15 px bars. One harness does it,
tidy's VISIT: no test hides the bars its own way, and no phone visit opts out.
"""
import re
from pathlib import Path

import pytest
from django.urls import reverse

from tests.factories import make_session
from tests.test_organisers_pages_tidy import FIND_CHROMIUM, PHONES, VISIT, in_chromium, needs_chromium, site

pytestmark = pytest.mark.django_db
TESTS = Path(__file__).resolve().parent
TIDY = TESTS / "test_organisers_pages_tidy.py"
# Built in two parts, so that this file does not find itself.
FLAG = "--hide" + "-scrollbars"
HIDDEN_BY_A_STYLE = re.compile(r"webkit-scrollbar\s*\{\s*display\s*:\s*none")
# A visit that says it is no phone: VISIT reads only true (Ruling 5161b), so it would do nothing.
OPTED_OUT = re.compile(r"""overlay["']?\s*[:=]\s*False\b""")
# VISIT's own text in tidy's file: what follows FIND_CHROMIUM and the line that sets PHONES.
VISITS_OWN = VISIT[len(FIND_CHROMIUM + f"const PHONES = {PHONES};"):]


def others() -> dict:
    """Every Python file under tests/ but this one, conftest.py and the helpers too, and tidy's
    file apart from VISIT (Ruling 5161c)."""
    files = {}
    for path in sorted(TESTS.rglob("*.py")):
        if path.name == Path(__file__).name:
            continue
        text = path.read_text(encoding="utf-8")
        if path == TIDY:
            assert text.count(VISITS_OWN) == 1
            text = text.replace(VISITS_OWN, "")
        files[path.relative_to(TESTS).as_posix()] = text
    return files


def test_the_guard_reads_every_python_file_under_tests():
    """Ruling 5161c: the helpers and the rest of tidy's file too, not only the test files."""
    files = others()
    assert {"conftest.py", "factories.py", "fontfile.py", "__init__.py", TIDY.name} <= set(files)
    assert "def site(" in files[TIDY.name] and "chromium.launch(" not in files[TIDY.name]


def test_the_flag_is_named_only_in_tidys_visit():
    assert PHONES == 430
    assert VISIT.count(FLAG) == 1
    assert [name for name, text in others().items() if FLAG in text] == []


def test_no_test_hides_the_scrollbars_with_a_style_of_its_own():
    assert [name for name, text in {**others(), "VISIT": VISIT}.items() if HIDDEN_BY_A_STYLE.search(text)] == []


def test_no_phone_visit_opts_out():
    """Ruling 5161b: up to 430 px a visit is a phone's whatever it says; "overlay" asks for a
    phone's above that, and only true does."""
    assert "const overlay = visit.width <= PHONES || visit.overlay === true;" in VISIT
    assert [name for name, text in others().items() if OPTED_OUT.search(text)] == []


NEW_PAGE = "const page = await context.newPage();"
VIEWPORT = "{ viewport: { width: visit.width, height: 900 } }"
SEEN = "seen.push(await page.evaluate(`(${visit.measure})()`));"
# Each script built from VISIT: every anchor it replaces, and what it puts there (Rulings 5126, 5161c).
BUILT = {
    "FORCED_VISIT": [(NEW_PAGE, NEW_PAGE + ' await page.emulateMedia({ forcedColors: "active", colorScheme: visit.scheme });')],
    "SCHEME_VISIT": [(NEW_PAGE, NEW_PAGE + " if (visit.scheme) await page.emulateMedia({ colorScheme: visit.scheme });")],
    "SCHEMED_VISIT": [(VIEWPORT, "{ viewport: { width: visit.width, height: 900 }, colorScheme: visit.scheme }")],
    "PLAYED": [(VIEWPORT, "{ viewport: { width: visit.width, height: visit.height || 900 } }"),
               (SEEN, 'seen.push(await new (async () => {}).constructor("page", visit.play)(page));')],
}


def test_every_script_built_from_the_visit_found_each_of_its_anchors():
    from tests.test_button_style import FORCED_VISIT
    from tests.test_colours_that_stay_alive import SCHEME_VISIT
    from tests.test_notice_band_dark import SCHEMED_VISIT
    from tests.test_the_session_page import PLAYED

    scripts = {"FORCED_VISIT": FORCED_VISIT, "SCHEME_VISIT": SCHEME_VISIT, "SCHEMED_VISIT": SCHEMED_VISIT,
               "PLAYED": PLAYED}
    for name, replacements in BUILT.items():
        script, expected = scripts[name], VISIT
        for anchor, replacement in replacements:
            assert VISIT.count(anchor) == 1 and replacement in script, (name, replacement)
            expected = expected.replace(anchor, replacement)
        assert script == expected and script.count(FLAG) == 1, name
    # A visit that says it is a phone is laid out at its width, or the run stops.
    assert "document.documentElement.clientWidth" in VISIT and "throw new Error" in VISIT


@needs_chromium
def test_a_phone_lays_out_at_its_width_and_a_desktop_keeps_its_bar(client):
    """A page taller than the window: up to 430 px no bar takes room, even for a visit that says
    "overlay": False (Ruling 5161b); from 431 the desktop's 15 px bar does, unless the visit asks
    for a phone's."""
    session = make_session(title="Waldnachmittag", description="\n\n".join(["Bring boots."] * 200))
    url = reverse("session_detail", args=[session.public_id])
    measure = "() => document.documentElement.clientWidth"
    visits = [{"site": "page", "url": url, "width": width, "measure": measure} for width in (320, 430, 431, 600, 1280)]
    visits.append({"site": "page", "url": url, "width": 1280, "overlay": True, "measure": measure})
    visits.append({"site": "page", "url": url, "width": 320, "overlay": False, "measure": measure})
    assert in_chromium({"page": site(client, [url])}, visits) == [320, 430, 416, 585, 1265, 1280, 320]
