"""Round 96, a phone's width is the true width (Rulings 5106, 5122-5126).

docs/superpowers/specs/2026-12-17-loose-ends-design.md

Every Chromium visit up to 430 px is launched as a phone shows a page, with scrollbars that take
no room, so 320 lays out at 320. Wider visits keep a desktop's 15 px bars. One harness does it,
tidy's VISIT: no test hides the bars its own way.
"""
import re
from pathlib import Path

import pytest
from django.urls import reverse

from tests.factories import make_session
from tests.test_organisers_pages_tidy import PHONES, VISIT, in_chromium, needs_chromium, site

pytestmark = pytest.mark.django_db
TESTS = Path(__file__).resolve().parent
# Built in two parts, so that this file does not find itself.
FLAG = "--hide" + "-scrollbars"
HIDDEN_BY_A_STYLE = re.compile(r"webkit-scrollbar\s*\{\s*display\s*:\s*none")
OWN = {"test_organisers_pages_tidy.py", Path(__file__).name}


def others():
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(TESTS.glob("test_*.py")) if path.name not in OWN}


def test_the_flag_is_named_only_in_tidys_visit():
    assert PHONES == 430
    assert VISIT.count(FLAG) == 1
    assert [name for name, text in others().items() if FLAG in text] == []


def test_no_test_hides_the_scrollbars_with_a_style_of_its_own():
    assert [name for name, text in {**others(), "tidy": VISIT}.items() if HIDDEN_BY_A_STYLE.search(text)] == []


def test_every_script_built_from_the_visit_found_its_anchor():
    from tests.test_button_style import FORCED_VISIT
    from tests.test_colours_that_stay_alive import SCHEME_VISIT
    from tests.test_notice_band_dark import SCHEMED_VISIT
    from tests.test_the_session_page import PLAYED

    for script in (FORCED_VISIT, SCHEME_VISIT, SCHEMED_VISIT, PLAYED):
        assert script != VISIT and script.count(FLAG) == 1, script[:80]
    # A visit that says it is a phone is laid out at its width, or the run stops.
    assert "document.documentElement.clientWidth" in VISIT and "throw new Error" in VISIT


@needs_chromium
def test_a_phone_lays_out_at_its_width_and_a_desktop_keeps_its_bar(client):
    """A page taller than the window: up to 430 px no bar takes room; from 431 the desktop's 15 px
    bar does, unless the visit asks for a phone's."""
    session = make_session(title="Waldnachmittag", description="\n\n".join(["Bring boots."] * 200))
    url = reverse("session_detail", args=[session.public_id])
    measure = "() => document.documentElement.clientWidth"
    visits = [{"site": "page", "url": url, "width": width, "measure": measure} for width in (320, 430, 431, 600, 1280)]
    visits.append({"site": "page", "url": url, "width": 1280, "overlay": True, "measure": measure})
    assert in_chromium({"page": site(client, [url])}, visits) == [320, 430, 416, 585, 1265, 1280]
