"""Round 31: a header with the logo alone (Rulings 351-359, §7)."""
import importlib
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import translation

from theming.models import Appearance, EarlierLook
from theming.theme import current_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10
LABEL = "Logo only in the header"
HELP = ("Tick this if your logo already contains the club name. The header then shows the logo "
        "larger, without the name beside it; screen readers still read the name. Without a logo "
        "the header shows the club name.")


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the field and the theme (Ruling 351, §7.5) -----------------------------------------------

def test_the_field_is_a_tick_that_starts_off():
    field = Appearance._meta.get_field("logo_alone")
    assert field.get_internal_type() == "BooleanField" and field.default is False
    with translation.override("en"):
        assert str(field.verbose_name) == LABEL
        assert str(field.help_text) == HELP
    assert Appearance.load().logo_alone is False


def test_the_field_comes_right_after_the_club_name():
    names = [field.name for field in Appearance._meta.get_fields()]
    assert names[names.index("club_name") + 1] == "logo_alone"


def test_earlier_looks_do_not_keep_it():
    """Part of the club's identity, not its look (Ruling 352)."""
    assert "logo_alone" not in [field.name for field in EarlierLook._meta.get_fields()]


def test_the_migration_follows_the_text_size():
    migration = importlib.import_module("theming.migrations.0013_logo_alone").Migration
    assert migration.dependencies == [("theming", "0012_text_size")]
    assert [(op.model_name, op.name) for op in migration.operations] == [("appearance", "logo_alone")]
    assert migration.operations[0].field.default is False


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_off():
    """The real migration, backwards and forwards: an older row gets False."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0012_text_size")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, club_name="Verein Nord")
        migrate([("theming", "0013_logo_alone")])
        assert list(Appearance.objects.values_list("club_name", "logo_alone")) == [("Verein Nord", False)]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


def test_the_theme_carries_it():
    assert current_theme().logo_alone is False
    set_appearance(logo_alone=True)
    assert current_theme().logo_alone is True
    assert theme_from(Appearance()).logo_alone is False


def test_the_theme_carries_the_tick_without_a_logo_too():
    """The tick is kept without a logo, so a new logo brings the choice back (Ruling 353);
    the header decides with the logo's address."""
    set_appearance(logo_alone=True)
    theme = current_theme()
    assert theme.logo_alone is True and theme.logo_url is None
    set_appearance(logo=PNG, logo_type="image/png")
    theme = current_theme()
    assert theme.logo_alone is True and theme.logo_url.startswith("/brand/logo?v=")


def test_saving_clears_the_cached_appearance():
    assert Appearance.load().logo_alone is False  # now cached
    set_appearance(logo_alone=True)
    assert Appearance.load().logo_alone is True
    cache.clear()
    assert Appearance.load().logo_alone is True


# --- the form and its place (Ruling 351, §7.4) ------------------------------------------------

import re  # noqa: E402
from html import unescape  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, form_data, staff_client  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402
from theming.history import LOOK  # noqa: E402


def editor_page(client):
    Appearance.load()  # the one row the page edits
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def rows(html):
    """The editor's field rows in page order, by their field name."""
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


def test_the_form_has_it_after_the_look_and_before_the_club_name():
    fields = AppearanceForm.Meta.fields
    assert tuple(fields[:len(LOOK)]) == LOOK
    assert fields[len(LOOK):] == ["logo_alone", "club_name", "welcome_text"]


def test_without_a_logo_it_follows_the_logo_upload(admin_client):
    order = rows(editor_page(admin_client))
    start = order.index("logo_upload")
    assert order[start:start + 3] == ["logo_upload", "logo_alone", "club_name"]
    assert order[start - 1] == "dark_mode"


def test_with_a_logo_it_follows_the_remove_box(admin_client):
    set_appearance(logo=PNG, logo_type="image/png")
    order = rows(editor_page(admin_client))
    start = order.index("current_logo")
    assert order[start:start + 5] == ["current_logo", "logo_upload", "remove_logo", "logo_alone", "club_name"]


def test_the_tick_has_its_label_and_help(admin_client):
    html = editor_page(admin_client)
    box = re.search(r'<input type="checkbox" name="logo_alone"[^>]*>', html).group(0)
    assert 'id="id_logo_alone"' in box and "checked" not in box
    assert 'aria-describedby="id_logo_alone_helptext"' in box
    assert re.search(r'<label[^>]*for="id_logo_alone"[^>]*>Logo only in the header</label>', html)
    help_text = re.search(r'<div class="help" id="id_logo_alone_helptext">\s*<div>(.*?)</div>', html, re.S)
    assert unescape(help_text.group(1)) == HELP
    set_appearance(logo_alone=True)
    assert re.search(r'<input type="checkbox" name="logo_alone"[^>]*\bchecked\b', editor_page(admin_client))


def test_the_editor_saves_and_clears_the_tick(admin_client):
    set_appearance(logo=PNG, logo_type="image/png")
    assert admin_client.post(CHANGE_URL, form_data(logo_alone="on")).status_code == 302
    assert Appearance.objects.get().logo_alone is True
    assert admin_client.post(CHANGE_URL, form_data()).status_code == 302
    assert Appearance.objects.get().logo_alone is False


def test_removing_the_logo_keeps_the_tick(admin_client):
    """Without a logo the header shows the name; a new logo brings the choice back (Ruling 353)."""
    set_appearance(logo=PNG, logo_type="image/png")
    admin_client.post(CHANGE_URL, form_data(logo_alone="on", remove_logo="on"))
    appearance = Appearance.objects.get()
    assert appearance.logo_alone is True and appearance.logo_type == ""


def test_a_view_only_user_sees_it_without_a_box(client):
    set_appearance(logo=PNG, logo_type="image/png", logo_alone=True)
    html = editor_page(staff_client(client, "view_appearance"))
    order = rows(html)
    assert order[order.index("current_logo"):order.index("current_logo") + 3] == [
        "current_logo", "logo_alone", "club_name"]
    assert 'name="logo_alone"' not in html
    row = html[html.index("field-logo_alone"):html.index("field-club_name")]
    assert "Logo only in the header" in row
    assert re.search(r'<img src="[^"]*/admin/img/icon-yes\.svg" alt="True">', row)
    Appearance.objects.update(logo=None, logo_type="", logo_alone=False)
    cache.clear()
    order = rows(editor_page(client))
    assert "current_logo" not in order
    assert order[order.index("dark_mode"):order.index("dark_mode") + 3] == [
        "dark_mode", "logo_alone", "club_name"]
