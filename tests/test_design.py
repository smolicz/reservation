"""The refreshed member pages: layout, date tiles, capacity, steppers, budgets."""
import re
from pathlib import Path

import pytest
from django.urls import reverse

from signups.models import Signup
from tests.factories import make_session, make_signup
from theming.models import Appearance
from theming.palette import build_palettes, contrast
from theming.presets import PRESETS

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
STEPPERS_JS = ROOT / "signups/static/signups/steppers.js"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
STATUS = ("bad", "warn", "ok")


def page(client, path, **extra):
    response = client.get(path, **{**EN, **extra})
    assert response.status_code == 200
    return response.content.decode()


def session_page(client, session):
    return page(client, reverse("session_detail", args=[session.public_id]))


def test_layout_has_header_footer_and_language_switch(client):
    html = page(client, "/")
    assert 'class="site-header"' in html
    assert 'class="site-footer"' in html
    assert f'action="{reverse("set_language")}"' in html
    assert '<input type="hidden" name="next" value="/">' in html
    assert re.search(r'<button[^>]*name="language" value="de"[^>]*>Deutsch</button>', html)
    assert re.search(
        r'<button[^>]*name="language" value="en"[^>]*aria-current="true"[^>]*>English</button>', html
    )
    assert html.count('aria-current="true"') == 1


def test_language_switch_sets_cookie_and_returns(client, settings):
    settings.LANGUAGE_CODE = "de"
    assert "Upcoming sessions" not in client.get("/").content.decode()
    response = client.post(reverse("set_language"), {"language": "en", "next": "/"})
    assert response.status_code == 302 and response["Location"] == "/"
    assert response.cookies[settings.LANGUAGE_COOKIE_NAME].value == "en"
    assert "Upcoming sessions" in client.get("/").content.decode()


def test_session_page_has_date_tile(client):
    html = session_page(client, make_session())
    assert 'class="date-tile"' in html
    assert '<time datetime="' in html


def test_capacity_shows_taken_of_max(client):
    s = make_session(max_people=20)
    make_signup(s, adults=2, children=3)
    make_signup(s, adults=4, children=4)
    make_signup(s, adults=2, children=2, status=Signup.Status.PENDING)  # holds no place
    html = session_page(client, s)
    assert "13 of 20 places taken" in html
    assert 'style="--fill:65%"' in html


def test_capacity_caps_when_overbooked(client):
    s = make_session(max_people=20)
    make_signup(s, adults=10, children=12, manual=True)  # added by an organiser
    html = session_page(client, s)
    assert "22 of 20 places taken" in html
    assert 'style="--fill:100%"' in html


def test_no_capacity_without_maximum(client):
    s = make_session()
    make_signup(s)
    html = session_page(client, s)
    assert "places taken" not in html and "--fill" not in html


def test_home_shows_welcome_text_and_places(client):
    appearance = Appearance.load()
    appearance.welcome_text = "Hallo <Familien>\nWillkommen"
    appearance.save()
    open_session = make_session(title="Open", max_people=10)
    make_signup(open_session, adults=2, children=3)
    full = make_session(title="Packed", max_people=2)
    make_signup(full, adults=1, children=1)
    make_session(title="No limit")
    html = page(client, "/")
    assert "Hallo &lt;Familien&gt;<br>Willkommen" in html and "<Familien>" not in html
    assert "5 places left" in html
    # Families can still join the waiting list: violet and a clock, not red and a cross (Ruling 3521).
    assert re.search(r'class="chip chip-wait">.*?Full, waiting list open</span>', html, re.S)
    assert html.count('class="date-tile"') == 3
    assert html.count('class="chip ') == 2  # nothing for the session without a maximum


@pytest.mark.parametrize(
    "status,label",
    [
        (Signup.Status.CONFIRMED, "Signed up"),
        (Signup.Status.PENDING, "Waiting for confirmation"),
        (Signup.Status.CANCELLED, "Deregistered"),
    ],
)
def test_manage_page_status_label(client, status, label):
    signup = make_signup(make_session(), status=status)
    html = page(client, reverse("manage", args=[signup.token]))
    chip = re.search(rf'<span class="chip status-{status}">(.*?)</span>', html, re.S)
    assert chip and label in chip.group(1) and "<svg" in chip.group(1)


def test_numbers_are_counted_in_words(client):
    # Ruling 275: "1 adult · 2 children", and the name on its own line on the manage page.
    signup = make_signup(make_session(), name="Anna Muster", adults=1, children=2)
    confirmed = page(client, reverse("confirm", args=[signup.token]))
    assert "<span>1 adult ·\u00a02 children</span>" in confirmed
    manage = page(client, reverse("manage", args=[signup.token]))
    assert "<p>Anna Muster</p>\n    <p>1 adult ·\u00a02 children</p>" in manage


def test_number_inputs_are_steppers(client):
    s = make_session()
    html = session_page(client, s)
    assert html.count("data-stepper") == 2
    assert 'data-less="Fewer adults" data-more="More adults"' in html
    assert 'data-less="Fewer children" data-more="More children"' in html
    assert re.search(r'<script src="[^"]*/signups/steppers\.js" defer></script>', html)
    manage = page(client, reverse("manage", args=[make_signup(s).token]))
    assert manage.count("data-stepper") == 2 and "steppers.js" in manage


def css_rule(css, selector):
    """Body of the first rule whose selector list is exactly ``selector``."""
    match = re.search(r"^" + re.escape(selector) + r"\s*\{([^{}]*)\}", css, re.M)
    assert match, selector
    return match.group(1)


def test_club_colour_shapes_have_a_visible_edge():
    """Light club colours (pastels, white, Sunshine) keep a 3:1 outline."""
    css = SITE_CSS.read_text(encoding="utf-8")
    assert "border: 1.5px solid var(--accent-edge)" in css_rule(css, "button, .button")
    # Round 27: the date tile takes the second colour's edge when there is one.
    assert "inset 0 0 0 1.5px var(--second-edge, var(--accent-edge))" in css_rule(css, ".date-tile")
    assert "inset 0 0 0 1.5px var(--accent-edge)" in css_rule(css, ".steps li::before")


def test_bar_fill_and_header_stripe_use_the_edge_colour():
    css = SITE_CSS.read_text(encoding="utf-8")
    assert "var(--accent-edge)" in css_rule(css, ".site-header").split("border-top:")[1].split(";")[0]
    assert "background: var(--accent-edge)" in css_rule(css, ".bar::before")


def test_stepper_row_can_shrink_and_wrap_on_narrow_large_text():
    css = SITE_CSS.read_text(encoding="utf-8")
    assert "grid-template-columns: minmax(0, 1fr)" in css_rule(css, ".numbers")
    assert "min-width: 0" in css_rule(css, ".number input")
    assert "max-width: 100%" in css_rule(css, ".stepper")
    assert "flex-wrap: wrap" in css_rule(css, ".lang")


def font_sizes(css):
    """(selector, size in px at a 16 px root) for every font-size in ``css``."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for value, unit in re.findall(r"font(?:-size)?:\s*([\d.]+)(rem|em|px)", body):
            found.append((selector.strip(), float(value) * (1 if unit == "px" else 16)))
    return found


def test_running_text_is_at_least_16px():
    """Only the date tile's captions (which carry a hidden full date) and the
    error badge's "!" (an icon, silent for screen readers) may be smaller."""
    smaller = {sel for sel, px in font_sizes(SITE_CSS.read_text(encoding="utf-8")) if px < 16}
    assert smaller == {".date-tile .wd", ".date-tile .mon", ".errorlist li::before"}


def test_long_words_wrap_without_breaking_short_ones():
    css = SITE_CSS.read_text(encoding="utf-8")
    # Only a whole mail address may break anywhere: it has no words to wrap at (Ruling 303).
    # Round 32: so may the footer's links, the club's address among them (Ruling 363 as amended).
    # And the reason a session was called off: an organiser may paste a link (Ruling 885).
    assert css.count("anywhere") == 3
    assert css_rule(css, ".mail-hint button, .sent-to strong").strip() == "overflow-wrap: anywhere;"
    assert css_rule(css, ".site-footer a").strip().endswith("; overflow-wrap: anywhere;")
    assert css_rule(css, ".cancel-reason").strip() == "overflow-wrap: anywhere;"
    body = css_rule(css, "body")
    assert "overflow-wrap: break-word" in body and "hyphens: auto" in body
    assert "flex-wrap: wrap" in css_rule(css, ".facts")
    assert "flex-wrap: wrap" in css_rule(css, ".session-card")


def test_error_badge_is_silent_for_screen_readers():
    rule = css_rule(SITE_CSS.read_text(encoding="utf-8"), ".errorlist li::before")
    # Browsers without alternative text for generated content keep the first.
    assert re.search(r'content: "!"; content: "!" / "";', rule)


def test_date_tile_carries_the_full_date_for_screen_readers(client):
    from django.utils import formats, timezone
    from django.utils.dateformat import format as dformat
    from django.utils import translation

    s = make_session()
    start = timezone.localtime(s.starts_at)
    with translation.override("en"):
        full = f"{dformat(start, 'l')}, {formats.date_format(start, 'DATE_FORMAT')}"
    signup = make_signup(s)
    for html in (
        session_page(client, s),
        page(client, "/"),
        page(client, reverse("manage", args=[signup.token])),
        page(client, reverse("confirm", args=[signup.token])),
    ):
        tile = re.search(r'<time datetime="[^"]+" class="date-tile"[^>]*>(.*?)</time>', html, re.S).group(1)
        assert f'<span class="vh">{full}</span>' in tile
        for part in ("wd", "day", "mon"):
            assert f'<span class="{part}" aria-hidden="true">' in tile


def test_session_list_keeps_list_semantics(client):
    make_session()
    assert '<ul class="session-list" role="list">' in page(client, "/")


def test_home_shows_no_places_once_a_session_has_started(client):
    from datetime import timedelta
    from django.utils import timezone

    now = timezone.now()
    running = make_session(title="Running", max_people=10,
                           starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1))
    make_signup(running, adults=1, children=1)
    html = page(client, "/")
    assert "Running" in html
    assert html.count('class="chip ') == 1  # only the day word, no places
    assert re.search(r'class="chip chip-soon">.*?Happening now</span>', html, re.S)


def test_stepper_announces_the_field_label_with_the_number():
    js = STEPPERS_JS.read_text(encoding="utf-8")
    assert "var field = input.labels" in js
    assert 'status.textContent = field ? field + ": " + value : value;' in js
    # "label" is the buttons' own aria-label inside button(); do not shadow it.
    assert "var label" not in js


def test_static_budgets():
    assert SITE_CSS.stat().st_size <= 20_200
    assert STEPPERS_JS.stat().st_size < 4_000


def test_no_external_urls_in_static_or_templates():
    files = [
        *(ROOT / "signups/static").rglob("*.*"),
        *(ROOT / "theming/static").rglob("*.*"),
        *(ROOT / "signups/templates/signups").rglob("*.*"),
    ]
    assert files
    binary = {".png", ".ico", ".woff2", ".jpg", ".webp"}
    offenders = []
    for path in files:
        licence = path.name.endswith("-OFL.txt") and path.parent.name == "fonts"
        if path.suffix.lower() in binary or licence:
            continue  # a font licence names web pages; nothing loads them
        text = re.sub(r"\{\{.*?\}\}", "", path.read_text(encoding="utf-8"))
        # An SVG file names its namespace with an address; nothing loads it.
        text = text.replace('xmlns="http://www.w3.org/2000/svg"', "")
        if "http://" in text or "https://" in text:
            offenders.append(path.relative_to(ROOT))
    assert offenders == []


def status_blocks(css):
    """Every rule in ``css`` that sets status colours, as {name: colour}."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    blocks = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*--bad:[^{}]*)\}", css):
        found = dict(re.findall(r"--((?:bad|warn|ok)(?:-bg)?):\s*(#[0-9a-f]{6})", body))
        blocks.append((selector.strip(), found))
    return blocks


def test_status_colours_meet_contrast():
    blocks = status_blocks(SITE_CSS.read_text(encoding="utf-8"))
    assert [selector for selector, _ in blocks] == [
        ":root", ':root:not([data-mode="light"])', ':root[data-mode="dark"]',
    ]
    light, dark, dark_preview = (found for _, found in blocks)
    assert light == {
        "bad": "#a3322b", "bad-bg": "#fbeceb", "warn": "#6b4e00",
        "warn-bg": "#fdf3d8", "ok": "#1e6b3a", "ok-bg": "#e6f4ea",
    }
    assert dark == dark_preview == {
        "bad": "#f0a39d", "bad-bg": "#3a201f", "warn": "#f1d38a",
        "warn-bg": "#3a3118", "ok": "#8fd6a6", "ok-bg": "#173222",
    }
    for colours in (light, dark):
        for name in STATUS:
            assert contrast(colours[name], colours[f"{name}-bg"]) >= 4.5, name


@pytest.mark.parametrize("preset", PRESETS, ids=lambda p: p["key"])
@pytest.mark.parametrize("tinted", [False, True])
def test_error_colour_is_readable_on_every_page_background(preset, tinted):
    """Field errors and the deregister button use --bad on cards and the page."""
    light, dark = build_palettes(preset["accent"], tinted=tinted)
    blocks = dict(status_blocks(SITE_CSS.read_text(encoding="utf-8")))
    for palette, colours in ((light, blocks[":root"]), (dark, blocks[':root[data-mode="dark"]'])):
        assert contrast(colours["bad"], palette.card) >= 4.5
        assert contrast(colours["bad"], palette.bg) >= 4.5


def test_preview_sets_the_mode_for_fixed_colours(admin_client):
    preview = "/admin/theming/appearance/preview/"
    dark = admin_client.get(preview, {"mode": "dark", "page": "session"}).content.decode()
    assert re.search(r'<html lang="[a-z-]+" data-mode="dark">', dark)
    assert 'style="--fill:65%"' in dark  # the sample session is 13 of 20 full
    light = admin_client.get(preview, {"mode": "light", "page": "session"}).content.decode()
    assert 'data-mode="light"' in light
    assert "data-mode" not in page(admin_client, "/")


def test_every_icon_is_hidden_from_screen_readers():
    icons = sorted((ROOT / "signups/templates/signups/icons").glob("*.svg"))
    assert icons
    for path in icons:
        svg = path.read_text(encoding="utf-8")
        assert 'aria-hidden="true"' in svg, path.name
        assert 'focusable="false"' in svg, path.name


def test_view_transition_is_opt_in_for_motion_only():
    css = SITE_CSS.read_text()
    assert css.count("@view-transition") == 1
    match = re.search(r"@media \(prefers-reduced-motion: no-preference\) \{(.*?)\n\}", css, re.S)
    inner = match.group(1)
    assert "@view-transition { navigation: auto; }" in inner
    for selector in ("::view-transition-group(*)", "::view-transition-old(root)",
                     "::view-transition-new(root)"):
        assert selector in inner
    assert "animation-duration: .25s" in inner


def test_date_tile_name_matches_between_list_and_detail(client):
    from signups.models import Session

    a = make_session(title="A")
    b = make_session(title="B")
    home = page(client, "/")
    names = re.findall(r'class="date-tile" style="view-transition-name:(date-[^"]+)"', home)
    assert sorted(names) == sorted(f"date-{s.public_id}" for s in (a, b))
    assert len(set(names)) == len(names)
    for s, other in ((a, b), (b, a)):
        detail = session_page(client, s)
        # Its own date tile only: a row of more sessions carries no name, or every session on
        # both pages would fly between them, not only the one clicked (Ruling 577).
        names = re.findall(r'view-transition-name:([^"]+)"', detail)
        assert names == [f"date-{s.public_id}"]
        assert f'date-{other.public_id}' not in detail
    signup = make_signup(a)
    for path in (reverse("manage", args=[signup.token]), reverse("confirm", args=[signup.token])):
        assert f'style="view-transition-name:date-{a.public_id}"' in page(client, path)


@pytest.mark.parametrize("public_id", ["-abc", "9xyz", "_q-1"])
def test_date_tile_name_is_a_valid_identifier_for_odd_public_ids(client, public_id):
    s = make_session()
    s.public_id = public_id
    s.save()
    assert f'style="view-transition-name:date-{public_id}"' in session_page(client, s)
    assert re.fullmatch(r"date-[A-Za-z0-9_-]+", f"date-{public_id}")


def test_poster_tile_has_no_transition_name(client, django_user_model):
    s = make_session()
    admin = django_user_model.objects.create_superuser("root", "r@example.com", "pw")
    client.force_login(admin)
    response = client.get(reverse("admin:signups_session_poster", args=[s.pk]), **EN)
    assert response.status_code == 200
    html = response.content.decode()
    assert 'class="date-tile"' in html
    assert "view-transition-name" not in html
