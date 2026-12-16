"""Round 72: a moment of joy (Rulings 2801-2809; the builder check 2821-2831 binds; 2850a…)."""
import re
from io import StringIO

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
    assert "celebrate" not in LOOK and len(LOOK) == 14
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


def test_a_pasted_code_leaves_the_tick_alone(admin_client):
    set_appearance(celebrate=False)
    other = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=other)).status_code == 302
    appearance = Appearance.objects.get()
    assert appearance.layout == "cards" and appearance.celebrate is False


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


def test_a_full_session_does_not_celebrate(client):
    signup = pending(max_people=1)  # a party of two never fits
    response = confirm(client, signup)
    assert response.context["outcome"] == "full" and response.context["celebrate"] is False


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
