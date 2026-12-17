"""The dark mode choice in the theme editor: the select, the preview clamp and the note."""
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, staff_client
from tests.test_preview_home import EN, PREVIEW, get
from theming.palette import build_palettes

pytestmark = pytest.mark.django_db
SCRIPT = (Path(__file__).resolve().parent.parent / "theming/static/theming/appearance-admin.js").read_text()
NOTE = "Dark mode is off: devices in dark mode get the light page too."


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def change_page(client):
    set_appearance()  # the single row must exist
    return client.get(CHANGE_URL, **EN).content.decode()


def test_the_select_closes_the_colours_with_its_help(admin_client):
    html = change_page(admin_client)
    # Each name once: a group of cards' radios share theirs (round 94, Ruling 4932).
    names = list(dict.fromkeys(re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)))
    start = names.index("accent")
    # Round 36: the last of the "Colours" section, before "Letters" (Ruling 429).
    assert names[start:start + 5] == ["accent", "second_colour", "background", "dark_mode", "font"]
    # Round 40 (Rulings 528, 544, 545, 655): the help names "Always dark"; round 77 (Ruling 3225):
    # a dark logo gets its plate, so the help no longer asks it to read on dark.
    assert (
        "Choose “Always light” if your logo or cover picture does not suit a dark page, "
        "or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark pages."
    ) in html
    assert '<option value="auto" selected>' in html and "Always light" in html
    assert '<option value="on">Always dark</option>' in html


def test_a_view_only_organiser_gets_no_select_but_the_note(client):
    set_appearance(dark_mode="off")
    html = change_page(staff_client(client, "view_appearance"))
    assert 'name="dark_mode"' not in html
    assert f"<p>{NOTE}</p>" in note_of(html)


def note_of(html):
    match = re.search(r'<div class="appearance-dark-note" aria-live="polite">(.*?)</div>', html, re.S)
    assert match, "the live region is always present"
    return match.group(1)


def test_the_note_is_hidden_for_auto_and_shown_for_off(admin_client):
    html = change_page(admin_client)
    assert f"<p hidden>{NOTE}</p>" in note_of(html)
    set_appearance(dark_mode="off")
    shown = note_of(change_page(admin_client))
    assert f"<p>{NOTE}</p>" in shown and "hidden" not in shown


def test_the_note_sits_above_the_previews_so_the_frames_line_up(admin_client):
    # Inside the dark column it pushed the dark frame below the light one.
    html = change_page(admin_client)
    previews = re.findall(r'<div class="appearance-preview[ "].*?</iframe>', html, re.S)
    assert not any("appearance-dark-note" in p for p in previews)
    switch = html.index('id="appearance-page-switch"')
    note = html.index('<div class="appearance-dark-note"')
    row = html.index('<div class="appearance-preview-row">')
    assert switch < note < row
    assert html.count('<div class="appearance-dark-note"') == 1


def test_a_failed_save_keeps_the_typed_note_state(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="off", accent="nonsense"), **EN)
    assert response.status_code == 200
    assert f"<p>{NOTE}</p>" in note_of(response.content.decode())


@pytest.mark.parametrize("page", ["home", "session"])
def test_the_dark_preview_of_an_always_light_club_is_light(admin_client, page):
    light, dark = build_palettes("#1d5fa8")
    html = get(admin_client, accent="#1d5fa8", mode="dark", page=page, dark_mode="off")
    assert '<html lang="en" data-mode="light">' in html
    assert f"--accent:{light.accent};" in html
    assert f"--accent:{dark.accent};" not in html
    followed = get(admin_client, accent="#1d5fa8", mode="dark", page=page, dark_mode="auto")
    assert 'data-mode="dark"' in followed and f"--accent:{dark.accent};" in followed


def test_a_bogus_choice_keeps_the_saved_value(admin_client):
    set_appearance(dark_mode="off")
    assert 'data-mode="light"' in get(admin_client, mode="dark", dark_mode="bogus")
    set_appearance(dark_mode="auto")
    assert 'data-mode="dark"' in get(admin_client, mode="dark", dark_mode="bogus")


@pytest.mark.parametrize("saved", ["auto", "off"])
def test_the_first_preview_addresses_carry_the_choice(admin_client, saved):
    set_appearance(dark_mode=saved)
    html = change_page(admin_client)
    sources = re.findall(r'<iframe src="([^"]+)"', html)
    assert len(sources) == 3
    assert all(parse_qs(urlsplit(s.replace("&amp;", "&")).query)["dark_mode"] == [saved] for s in sources)


def test_the_script_watches_the_choice_but_presets_leave_it_alone():
    assert 'const names = ["accent", "background", "font", "corners", "header"];' in SCRIPT
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in SCRIPT
    assert "looks.map(" in SCRIPT and "looks.some(" in SCRIPT
    assert "form.addEventListener(type, (e) => looks.includes(e.target.name) && reloadSoon());" in SCRIPT  # Ruling 4922: on the form, as a radio group has no listeners
    # One handler for presets and earlier looks: a button without a value (presets
    # carry no dark_mode) leaves that field alone.
    assert "for (const name of looks) {\n          const value = button.dataset[name];" in SCRIPT
    assert "if (value === undefined) {\n            continue;" in SCRIPT
    assert "appearance-dark-note" in SCRIPT
    # A value the browser restores on reload shows the note at once too.
    assert 'fields.dark_mode.addEventListener("change", syncNote);\n  syncNote();' in SCRIPT
    # Round 16 (earlier looks) raised the cap from 10240, round 27 (the second colour) from 12288.
    assert len(SCRIPT.encode()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 915, 1425 and 1347 before)
