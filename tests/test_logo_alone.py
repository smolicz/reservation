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
