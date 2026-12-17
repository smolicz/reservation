"""Round 72: a moment of joy (Rulings 2801-2809; the builder check 2821-2831 binds; 2850a…)."""
import re
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db.migrations.loader import MigrationLoader
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "A small celebration when a sign-up is confirmed"
HELP = ("When a family confirms their sign-up, the tick draws itself and a few pieces of confetti in "
        "the club's colours fly out, once. Never for visitors whose device asks for less motion.")


# --- the setting (Rulings 2806, 2822, 2827, 2829, 2831; plan task 1) ---------------------------

def test_the_field_is_a_tick_that_starts_on():
    field = Appearance._meta.get_field("celebrate")
    assert field.get_internal_type() == "BooleanField" and field.default is True
    with translation.override("en"):
        assert str(field.verbose_name) == LABEL
        assert str(field.help_text) == HELP
    assert Appearance.load().celebrate is True


def test_the_field_follows_the_month_overview_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("celebrate") == names.index("month_overview") + 1


def the_migration():
    """The one migration that adds the field, found by what it does: the main session
    renumbers it when it merges (Ruling 2831), so no test names it."""
    loader = MigrationLoader(None, ignore_no_migrations=True)
    found = [migration for (app, _name), migration in loader.disk_migrations.items()
             if app == "theming" and any(getattr(operation, "name", None) == "celebrate"
                                         for operation in migration.operations)]
    assert len(found) == 1
    return found[0]


def test_the_migration_adds_the_one_field():
    migration = the_migration()
    assert len(migration.dependencies) == 1 and migration.dependencies[0][0] == "theming"
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "celebrate")
    assert operation.field.default is True
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_it_is_not_part_of_the_look():
    """A page setting, like the month overview (Rulings 900, 2806, 2829): no stored look keeps it."""
    assert "celebrate" not in LOOK and len(LOOK) == 16  # round 84 added the buttons, round 88 the headings
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "celebrate" not in [field.name for field in model._meta.get_fields()]


def test_the_theme_carries_it_after_the_month_overview():
    names = list(Theme.__dataclass_fields__)
    assert names[names.index("month_overview") + 1] == "celebrate"
    assert Theme.__dataclass_fields__["celebrate"].default is True
    assert theme_from(Appearance()).celebrate is True
    assert theme_from(Appearance(celebrate=False)).celebrate is False
    assert current_theme().celebrate is True
    set_appearance(celebrate=False)
    assert current_theme().celebrate is False


def test_a_planned_look_keeps_the_clubs_own_choice():
    set_appearance(celebrate=False)
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards")
    theme = current_theme()
    assert theme.layout == "cards" and theme.celebrate is False


# --- the editor (Ruling 2827) ------------------------------------------------------------------

def editor(client):
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_form_has_it_right_after_the_month_overview():
    fields = AppearanceForm.Meta.fields
    assert tuple(fields[:len(LOOK)]) == LOOK
    assert fields[len(LOOK):len(LOOK) + 2] == ["month_overview", "celebrate"]


def test_shapes_and_header_has_it_after_the_motion(admin_client):
    Appearance.load()
    html = editor(admin_client)
    rows = re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)
    assert rows[rows.index("motion") + 1] == "celebrate"
    assert rows[rows.index("celebrate") + 1] == "header"
    tick = re.search(r'<input type="checkbox" name="celebrate"[^>]*>', html).group(0)
    assert "checked" in tick
    assert f'<label class="vCheckboxLabel" for="id_celebrate">{LABEL}</label>' in html
    assert html.count(f"<div>{HELP}</div>") == 1  # the admin writes help texts as they are


def test_the_editor_saves_the_tick_without_an_earlier_look(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data()).status_code == 302
    assert Appearance.objects.get().celebrate is False
    assert not EarlierLook.objects.exists()  # not a change of look
    assert admin_client.post(CHANGE_URL, form_data(celebrate="on")).status_code == 302
    assert Appearance.objects.get().celebrate is True
    assert not EarlierLook.objects.exists()


def test_a_saved_style_does_not_carry_it(admin_client):
    Appearance.load()
    data = form_data(save_style_as="Summer", layout="cards")  # the tick off
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "celebrate")
    assert "data-celebrate" not in editor(admin_client)


@pytest.mark.parametrize("tick", [False, True])
def test_a_pasted_code_leaves_the_tick_alone(admin_client, tick):
    """Ruling 2863: both ways, the tick as the page sends it stays as it was."""
    set_appearance(celebrate=tick)
    other = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"
    data = form_data(apply_code=other, **({"celebrate": "on"} if tick else {}))
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    appearance = Appearance.objects.get()
    assert appearance.layout == "cards" and appearance.celebrate is tick


@pytest.mark.parametrize("tick", [False, True])
def test_the_look_code_is_the_same_with_the_tick_on_or_off(admin_client, tick):
    from tests.test_month_overview import DEFAULT_CODE

    set_appearance(celebrate=tick)
    code = re.search(r'<input type="text" class="look-code" value="([^"]+)"', editor(admin_client)).group(1)
    assert code == DEFAULT_CODE


# --- the flag (Rulings 2802, 2821; plan task 2) ------------------------------------------------

from datetime import timedelta  # noqa: E402

from django.urls import reverse  # noqa: E402

from signups.models import Signup  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402


def pending(**session):
    return make_signup(make_session(**session), status=Signup.Status.PENDING, adults=1, children=1)


def confirm(client, signup):
    response = client.get(reverse("confirm", args=[signup.token]), **EN)
    assert response.status_code == 200
    return response


def later(monkeypatch, start, **delta):
    monkeypatch.setattr(timezone, "now", lambda: start + timedelta(**delta))


def test_the_visit_that_confirms_celebrates(client):
    response = confirm(client, pending())
    assert response.context["outcome"] == "confirmed" and response.context["celebrate"] is True


@pytest.mark.parametrize("minutes, glad", [(1, True), (9, True), (9.99, True), (10, False), (11, False),
                                           (60 * 24, False)])
def test_the_same_link_again_celebrates_only_within_ten_minutes(client, monkeypatch, minutes, glad):
    """A mail scanner may open the link first; the family's visit then reads «already confirmed»."""
    start = timezone.now()
    signup = pending()
    monkeypatch.setattr(timezone, "now", lambda: start)
    assert confirm(client, signup).context["celebrate"] is True
    signup.refresh_from_db()
    assert signup.confirmed_at == start
    later(monkeypatch, start, minutes=minutes)
    response = confirm(client, signup)
    assert response.context["ok"] is True and response.context["celebrate"] is glad


def test_a_confirmed_sign_up_without_a_time_does_not_celebrate(client):
    signup = make_signup(make_session(), confirmed_at=None)
    assert confirm(client, signup).context["celebrate"] is False


def test_the_waiting_list_does_not_celebrate(client):
    session = make_session(max_people=3)
    make_signup(session, adults=1, children=1)
    signup = make_signup(session, status=Signup.Status.PENDING, adults=1, children=1)
    response = confirm(client, signup)
    assert response.context["outcome"] == "waiting" and response.context["celebrate"] is False
    response = confirm(client, signup)  # still waiting: never «already confirmed»
    assert response.context["outcome"] == "waiting" and response.context["celebrate"] is False


def test_the_link_of_a_party_bigger_than_the_session_lands_on_its_page_and_nothing_celebrates(client):
    """Ruling 5103: a party of two never fits a session of one; its link opens its own page."""
    signup = pending(max_people=1)
    response = client.get(reverse("confirm", args=[signup.token]), **EN)
    assert response.status_code == 302 and response.url == reverse("manage", args=[signup.token])
    page = client.get(response.url, **EN)
    assert "celebrate" not in page.context and "joy" not in page.content.decode()


def test_a_closed_session_does_not_celebrate(client):
    start = timezone.now() - timedelta(minutes=5)
    signup = pending(starts_at=start)
    response = confirm(client, signup)
    assert response.context["outcome"] == "closed" and response.context["celebrate"] is False
    # Confirmed a minute ago, and the session has started since: closed, so nothing moves.
    started = make_signup(make_session(starts_at=start), confirmed_at=timezone.now() - timedelta(minutes=1))
    response = confirm(client, started)
    assert response.context["ok"] is False and response.context["celebrate"] is False


def test_with_the_setting_off_nothing_celebrates(client, monkeypatch):
    set_appearance(celebrate=False)
    start = timezone.now()
    signup = pending()
    monkeypatch.setattr(timezone, "now", lambda: start)
    assert confirm(client, signup).context["celebrate"] is False
    later(monkeypatch, start, minutes=1)
    assert confirm(client, signup).context["celebrate"] is False


# --- the page (Rulings 2801, 2804, 2807, 2823; plan task 3) ------------------------------------

from django.test import override_settings  # noqa: E402

# confirm_result.html as it was before this round (commit 7fd96a3), kept here so the page without
# the celebration can be compared with what that template gives, byte for byte (Ruling 2823).
OLD_TEMPLATE = """{% extends "signups/base.html" %}
{% load i18n %}
{# The tab says where you are: the heading, then the session (Ruling 607). #}
{% block title %}{% if ok %}{% translate "You are signed up" %}{% elif outcome == "waiting" %}{% translate "You are on the waiting list" %}{% elif outcome == "full" %}{% translate "This session is full" %}{% else %}{% translate "Sign-up is closed" %}{% endif %} – {{ session.title }} – {{ club_name }}{% endblock %}
{% block content %}
<div data-outcome="{{ outcome }}">
{% if ok %}
  <div class="hero hero-ok">{% include "signups/icons/check.svg" %}</div>
  <h1 class="centred">{% translate "You are signed up" %}</h1>
  <div class="card">
    <p class="title"><a href="{% url 'session_detail' session.public_id %}">{{ session.title }}</a></p>
    {% include "signups/_session_facts.html" %}
    <p class="party">{% include "signups/icons/users.svg" %}<span>{% include "signups/_people.html" %}</span></p>
  </div>
  {# Adding the date is the next step; changing it the exception (Ruling 611). #}
  <p><a class="button" href="{% url 'session_calendar' session.public_id %}">{% include "signups/icons/calendar.svg" %}{% translate "Add to calendar" %}</a></p>
  <p><a class="button secondary" href="{{ manage_path }}">{% translate "Change or deregister" %}</a></p>
  <p class="hint">{% translate "The same link is in the email we sent you." %}</p>
{% elif outcome == "waiting" %}
  <div class="hero hero-wait">{% include "signups/icons/clock.svg" %}</div>
  <h1 class="centred">{% translate "You are on the waiting list" %}</h1>
  <p>{% include "signups/_waiting_number.html" %}</p>
  <div class="card">
    <p class="title"><a href="{% url 'session_detail' session.public_id %}">{{ session.title }}</a></p>
    {% include "signups/_session_facts.html" %}
    <p class="party">{% include "signups/icons/users.svg" %}<span>{% include "signups/_people.html" %}</span></p>
  </div>
  <p><a class="button" href="{{ manage_path }}">{% translate "Change or leave the waiting list" %}</a></p>
  <p class="hint">{% translate "The same link is in the email we sent you." %}</p>
{% elif outcome == "full" %}
  <div class="hero hero-bad">{% include "signups/icons/circle-x.svg" %}</div>
  <h1 class="centred">{% translate "This session is full" %}</h1>
  <p>{% translate "Unfortunately there are not enough places left for your sign-up, so it was not confirmed." %}</p>
  <p><a class="button secondary" href="{% url 'home' %}">{% translate "See other sessions" %}</a></p>
{% else %}
  <div class="hero hero-bad">{% include "signups/icons/circle-x.svg" %}</div>
  <h1 class="centred">{% translate "Sign-up is closed" %}</h1>
  <p>{% translate "This session has already started or was cancelled, so the sign-up could not be confirmed." %}</p>
  <p><a class="button secondary" href="{% url 'home' %}">{% translate "See other sessions" %}</a></p>
{% endif %}
</div>
{% endblock %}
"""
JOY = '<span class="joy" aria-hidden="true">' + "<i></i>" * 10 + "</span>"
LINK = '<link rel="stylesheet" href="/static/signups/joy.css">'
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')


def with_the_old_template(templates):
    """The project's template settings, the old confirmation template served first."""
    engine = {**templates[0], "APP_DIRS": False}
    engine["OPTIONS"] = {**engine["OPTIONS"], "loaders": [
        ("django.template.loaders.locmem.Loader", {"signups/confirm_result.html": OLD_TEMPLATE}),
        "django.template.loaders.app_directories.Loader",
    ]}
    return [engine]


def page(client, signup, settings=None):
    """The confirmation page, the varying CSRF token blanked; from the old template with settings."""
    if settings is None:
        html = confirm(client, signup).content.decode()
    else:
        with override_settings(TEMPLATES=with_the_old_template(settings.TEMPLATES)):
            html = confirm(client, signup).content.decode()
    return CSRF.sub('name="csrfmiddlewaretoken" value=""', html)


def a_waiting_signup():
    session = make_session(max_people=3)
    make_signup(session, adults=1, children=1)
    return make_signup(session, status=Signup.Status.PENDING, adults=1, children=1)


OUTCOMES = {
    "confirmed": pending,
    "waiting": a_waiting_signup,
    "closed": lambda: pending(starts_at=timezone.now() - timedelta(minutes=5)),
}


def test_the_old_template_is_the_one_before_this_round():
    """The string is that file to the byte: its git blob id is the one in commit 7fd96a3."""
    from hashlib import sha1

    data = OLD_TEMPLATE.encode("utf-8")
    assert sha1(b"blob %d\0" % len(data) + data).hexdigest() == "6812de95230f7742e681fbcf7d09e6b451589f74"
    assert "celebrate" not in OLD_TEMPLATE and "joy" not in OLD_TEMPLATE
    assert '  <div class="hero hero-ok">{% include "signups/icons/check.svg" %}</div>\n' in OLD_TEMPLATE


def before_round_89(html: str) -> str:
    """The waiting outcome as before round 89: other sessions came not first, and the manage link
    was the main button (Ruling 4433). Each found exactly once; other outcomes pass unchanged."""
    if 'data-outcome="waiting"' not in html:
        return html
    home = '<p><a class="button" href="/">See other sessions</a></p>\n  '
    assert html.count(home) == 1
    html = html.replace(home, "", 1)
    secondary = re.findall(r'<a class="button secondary" href="(/m/[^"]+/)">Change or leave the waiting list</a>', html)
    assert len(secondary) == 1
    return html.replace(f'<a class="button secondary" href="{secondary[0]}">',
                        f'<a class="button" href="{secondary[0]}">', 1)


ICONS = Path(__file__).resolve().parent.parent / "signups/templates/signups/icons"
WAIT_HERO = '<div class="hero hero-wait">'


def before_round_90(html: str) -> str:
    """The waiting outcome as before round 90: its hero's numbered list the clock again (Ruling
    4504), found exactly once; other outcomes pass unchanged."""
    if 'data-outcome="waiting"' not in html:
        return html
    listed, clock = ((ICONS / f"{name}.svg").read_text(encoding="utf-8") for name in ("list-numbered", "clock"))
    assert html.count(WAIT_HERO + listed) == html.count(WAIT_HERO) == 1
    return html.replace(WAIT_HERO + listed, WAIT_HERO + clock)


@pytest.mark.parametrize("outcome", list(OUTCOMES))
def test_without_the_celebration_the_page_is_byte_for_byte_as_before(client, settings, outcome):
    """The setting off: every outcome, the visit that confirms and the next one (Ruling 2823);
    the waiting outcome with round 89's buttons and round 90's hero icon swapped back."""
    set_appearance(celebrate=False)
    signup = OUTCOMES[outcome]()
    new = before_round_89(before_round_90(page(client, signup)))
    old = page(client, signup, settings)
    assert f'<div data-outcome="{outcome}">' in new
    assert new == old
    assert before_round_89(before_round_90(page(client, signup))) == old
    assert "joy" not in new


@pytest.mark.parametrize("outcome", ["waiting", "closed"])
def test_with_the_setting_on_the_other_outcomes_are_as_before(client, settings, outcome):
    signup = OUTCOMES[outcome]()
    assert before_round_89(before_round_90(page(client, signup))) == page(client, signup, settings)


def test_a_later_visit_is_as_before(client, settings, monkeypatch):
    start = timezone.now()
    signup = pending()
    monkeypatch.setattr(timezone, "now", lambda: start)
    assert JOY in page(client, signup)
    later(monkeypatch, start, minutes=11)
    assert page(client, signup) == page(client, signup, settings)


def test_with_the_celebration_the_page_gains_the_link_and_the_pieces_only(client, settings, monkeypatch):
    start = timezone.now()
    signup = pending()
    monkeypatch.setattr(timezone, "now", lambda: start)
    new = page(client, signup)  # the visit that confirms
    old = page(client, signup, settings)  # a minute later from the old template: the same context
    later(monkeypatch, start, minutes=1)
    again = page(client, signup)  # «already confirmed» a minute later: glad too
    assert new == again
    assert new.count(LINK) == 1 and new.count(JOY) == 1 and new.count('class="joy"') == 1
    assert new.replace(LINK, "", 1).replace(JOY, "", 1) == old


def test_the_link_comes_last_in_the_head(client):
    html = page(client, pending())
    head = html[:html.index("</head>")]
    assert head.rstrip().endswith(LINK)
    assert head.index('href="/static/signups/site.css"') < head.index(LINK)


def test_the_pieces_sit_in_the_hero_after_the_tick(client):
    from tests.test_editor_sections import find, outline

    html = page(client, pending())
    assert re.search(r'<div class="hero hero-ok"><svg class="icon" [^>]*><path d="M20 6 9 17l-5-5"/></svg>'
                     + re.escape(JOY) + "</div>", html)
    elements = outline(html)
    [(_s, span, span_at)] = find(elements, lambda node: node[0] == "span" and "joy" in node[2])
    assert span[3] == {"class": "joy", "aria-hidden": "true"}
    assert span_at[-1][2] == ("hero", "hero-ok")
    pieces = find(elements, lambda node: node[0] == "i")
    assert len(pieces) == 10 and all(at[-1] == span and node[3] == {} for _i, node, at in pieces)
    # Nothing the page says moves: the heading, the card and the buttons follow the hero as before.
    assert html.index(JOY) < html.index('<h1 class="centred">You are signed up</h1>')


# --- the sheet (Rulings 2801, 2803, 2805, 2807, 2824-2826) -------------------------------------

from hashlib import sha256  # noqa: E402
from math import hypot, isclose, sqrt  # noqa: E402
from pathlib import Path  # noqa: E402

from django.contrib.staticfiles import finders  # noqa: E402

from tests.test_card_style import rules  # noqa: E402
from tests.test_month_overview import SITE_CSS_SHA256  # noqa: E402
from tests.test_motion import tree  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JOY_CSS = ROOT / "signups/static/signups/joy.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
CHECK_SVG = ROOT / "signups/templates/signups/icons/check.svg"
MOVING = "@media screen and (prefers-reduced-motion: no-preference)"
NEVER = "@media (forced-colors: active), print"


def joy_sheet() -> str:
    """The sheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", JOY_CSS.read_text(encoding="utf-8"), flags=re.S)


def moving() -> list:
    """What the one reduced-motion block holds, as (prelude, children or declarations)."""
    [(first, hidden), (media, inner), (last, _never)] = tree(joy_sheet())
    assert (first, hidden, media, last) == (".joy", [("display", "none")], MOVING, NEVER)
    return inner


def keyframes() -> dict:
    return {prelude: frames for prelude, frames in moving() if prelude.startswith("@keyframes")}


def declared() -> dict:
    """Each rule in the block by its selector, its declarations as a dict."""
    found = {}
    for selector, declarations in moving():
        if not selector.startswith("@"):
            found.setdefault(selector, {}).update(dict(declarations))
    return found


def test_the_sheet_is_found_and_within_its_cap():
    assert finders.find("signups/joy.css") == str(JOY_CSS)
    assert len(JOY_CSS.read_bytes()) <= 2000
    assert "url(" not in joy_sheet() and "//" not in joy_sheet()


def test_the_pieces_are_hidden_outside_the_one_block_and_in_forced_colours_and_print():
    assert tree(joy_sheet())[2] == (NEVER, [(".joy", [("display", "none")])])
    assert joy_sheet().count("@media") == 2 and "@supports" not in joy_sheet()
    outside = [(context, selector, declarations) for context, selector, declarations in rules(joy_sheet())
               if context[:1] != (MOVING,)]
    assert outside == [((), ".joy", [("display", "none")]), ((NEVER,), ".joy", [("display", "none")])]


def test_every_animation_is_in_the_block_and_none_repeats():
    text = joy_sheet()
    assert text.count("@keyframes") == len(keyframes()) == 3
    for context, selector, declarations in rules(text):
        if any(name.startswith("animation") for name, _value in declarations):
            assert context == (MOVING,), selector
    animations = {selector: values["animation"] for selector, values in declared().items() if "animation" in values}
    # The circle in 350 ms, the tick from 150 to 600 ms, the pieces gone by 1,000 ms (Ruling 2801).
    assert animations == {
        ".hero-ok": "joy-pop .35s cubic-bezier(.3,1.5,.6,1) both",
        ".hero-ok .icon path": "joy-tick .45s .15s ease-out both",
        ".joy i": "joy-fly 1s cubic-bezier(.2,.6,.3,1) both",
    }
    assert "infinite" not in text and "transition" not in text and "will-change" not in text


def test_only_transforms_opacity_and_the_ticks_dash_move():
    moved = {name for frames in keyframes().values() for _step, declarations in frames
             for name, _value in declarations}
    assert moved == {"transform", "opacity", "stroke-dashoffset"}
    frames = keyframes()
    assert frames["@keyframes joy-pop"] == [("from", [("transform", "scale(.6)")]),
                                            ("to", [("transform", "scale(1)")])]
    # From the end of the path back to its start: the short arm first, as a hand writes it (2850d).
    assert frames["@keyframes joy-tick"] == [("from", [("stroke-dashoffset", "-23")]),
                                             ("to", [("stroke-dashoffset", "0")])]
    [(start, first), (middle, held), (end, last)] = frames["@keyframes joy-fly"]
    assert (start, middle, end) == ("from", "55%", "to")
    assert first == [("transform", "rotate(var(--a)) translateX(0) rotate(0)")]
    assert held == [("opacity", "1")]
    assert last == [("transform", "rotate(var(--a)) translateX(var(--d)) rotate(200deg)"), ("opacity", "0")]


def test_the_tick_is_whole_without_animations():
    """2824, 2850d: the dash is longer than the path, so a browser that ignores the keyframes
    draws the tick as today; the shared icon does not change."""
    assert CHECK_SVG.read_text(encoding="utf-8").count('<path d="M20 6 9 17l-5-5"/>') == 1
    assert sha256(CHECK_SVG.read_bytes()).hexdigest() == (
        "e7cfb157448e3d010a1e69faadb3f3e60b961ec9c5bbbe29df051aaddac9f115")
    length = hypot(20 - 9, 6 - 17) + hypot(5, 5)
    assert isclose(length, 16 * sqrt(2)) and length < 23
    assert declared()[".hero-ok .icon path"]["stroke-dasharray"] == "23"


def test_the_pieces_sit_behind_the_circle_and_never_in_the_way():
    """2824, 2850b: the hero is a stacking context, the circle's colour a layer of its own at
    -1 and the pieces at -2 behind it; site.css stays as it is."""
    rule = declared()
    assert rule[".hero-ok"] | {"animation": ""} == {"position": "relative", "isolation": "isolate",
                                                    "background": "none", "animation": ""}
    assert rule[".hero-ok::before"] == {"content": '""', "position": "absolute", "inset": "0", "z-index": "-1",
                                        "border-radius": "50%", "background": "var(--ok-bg)"}
    assert ".hero-ok { color: var(--ok); background: var(--ok-bg); }" in SITE_CSS.read_text(encoding="utf-8")
    assert sha256(SITE_CSS.read_bytes()).hexdigest() == SITE_CSS_SHA256
    assert rule[".joy"] == {"display": "block", "position": "absolute", "inset": "0", "z-index": "-2",
                            "pointer-events": "none"}


def rem(value: str) -> float:
    assert value.endswith("rem")
    return float(value[:-3])


def test_ten_pieces_at_even_angles_within_the_box():
    """2801, 2824, 2850c: 36° apart; each ends outside the circle (2rem) and, with its 9 px,
    inside 6rem of the centre (the 12rem box); the two nearest straight down stop short of the
    heading."""
    rule = declared()
    pieces = [rule[f".joy i:nth-child({n})"] for n in range(1, 11)]
    angles = [float(piece["--a"].removesuffix("deg")) for piece in pieces]
    assert [b - a for a, b in zip(angles, angles[1:])] == [36] * 9
    distances = [rem(piece["--d"]) for piece in pieces]
    assert all(2.5 <= distance <= 5 for distance in distances)
    assert distances == distances[::-1]  # the same on both sides
    below = [distance for angle, distance in zip(angles, distances) if 54 < angle < 126]
    assert below == [2.5, 2.5]


def test_the_colours_take_turns():
    """2805, 2825: the club colour, the second (else the club colour's edge) and the green."""
    rule = declared()
    assert rule[".joy i"]["background"] == "var(--accent)"
    assert rule[".joy i:nth-child(3n+2)"] == {"background": "var(--second,var(--accent-edge))"}
    assert rule[".joy i:nth-child(3n)"] == {"background": "var(--ok)"}


def test_dots_bars_and_one_triangle_of_6_to_9_px():
    rule = declared()
    assert (rule[".joy i"]["width"], rule[".joy i"]["height"], rule[".joy i"]["border-radius"]) == ("7px", "7px", "50%")
    assert (rule[".joy i:nth-child(even)"]["width"], rule[".joy i:nth-child(even)"]["height"]) == ("4px", "9px")
    triangle = rule[".joy i:nth-child(5)"]
    assert (triangle["width"], triangle["height"]) == ("9px", "8px")
    assert triangle["clip-path"] == "polygon(50% 0,100% 100%,0 100%)"
