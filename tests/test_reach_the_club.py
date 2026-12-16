"""Round 32: a way to reach the club (Rulings 360-377, §7)."""
import importlib
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import translation

from theming.history import LOOK
from theming.links import link_name, links_of
from theming.models import Appearance, EarlierLook
from theming.theme import current_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
EMAIL_LABEL = "Email for questions"
EMAIL_HELP = ("Families see it at the foot of every page and below the sign-up form, and their "
              "replies to the club's emails go there. Use a club address rather than a private "
              "one: it is shown publicly.")
LINKS_LABEL = "Links"
LINKS_HELP = ("Up to three addresses, one per line: the club's website, Instagram or Facebook "
              "page. They appear at the foot of every page.")
ADDRESS = "fragen@turnverein-muster.ch"
LINKS = "https://www.turnverein-muster.ch\nhttps://instagram.com/tv_muster\nhttps://www.facebook.com/tvmuster"


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the fields and the migration (Ruling 360, §7.11) -----------------------------------------

def test_the_fields_are_blank_by_default():
    email = Appearance._meta.get_field("contact_email")
    links = Appearance._meta.get_field("links")
    assert email.get_internal_type() == "CharField" and email.__class__.__name__ == "EmailField"
    assert links.get_internal_type() == "TextField"
    assert email.blank and links.blank and not email.null and not links.null
    with translation.override("en"):
        assert (str(email.verbose_name), str(email.help_text)) == (EMAIL_LABEL, EMAIL_HELP)
        assert (str(links.verbose_name), str(links.help_text)) == (LINKS_LABEL, LINKS_HELP)
    appearance = Appearance.load()
    assert (appearance.contact_email, appearance.links) == ("", "")


def test_the_fields_come_after_the_welcome_text():
    names = [field.name for field in Appearance._meta.fields]
    start = names.index("welcome_text")
    assert names[start:start + 3] == ["welcome_text", "contact_email", "links"]


def test_they_are_not_part_of_the_look():
    assert "contact_email" not in LOOK and "links" not in LOOK
    earlier = [field.name for field in EarlierLook._meta.get_fields()]
    assert "contact_email" not in earlier and "links" not in earlier


def test_the_migration_follows_the_logo_alone():
    migration = importlib.import_module("theming.migrations.0014_contact").Migration
    assert migration.dependencies == [("theming", "0013_logo_alone")]
    assert [(op.model_name, op.name) for op in migration.operations] == [
        ("appearance", "contact_email"), ("appearance", "links")]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_blank():
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0013_logo_alone")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, club_name="Verein Nord")
        migrate([("theming", "0014_contact")])
        assert list(Appearance.objects.values_list("club_name", "contact_email", "links")) == [
            ("Verein Nord", "", "")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the theme (Ruling 360) -------------------------------------------------------------------

def test_the_theme_has_no_contact_by_default():
    theme = current_theme()
    assert theme.contact_email == "" and theme.links == ()
    assert theme_from(Appearance()).links == ()


def test_the_theme_carries_the_email_and_the_named_links_in_order():
    set_appearance(contact_email=ADDRESS, links=LINKS)
    theme = current_theme()
    assert theme.contact_email == ADDRESS
    assert theme.links == (
        ("turnverein-muster.ch", "https://www.turnverein-muster.ch"),
        ("Instagram", "https://instagram.com/tv_muster"),
        ("Facebook", "https://www.facebook.com/tvmuster"),
    )


def test_the_theme_trusts_no_line_the_form_would_refuse():
    """A row written outside the form: only addresses a save would keep, at most three."""
    text = "\n".join([
        "javascript:alert(1)", "  https://a.example  ", "", "ftp://files.example",
        "https://instagram.com@evil.example", "https://b.example", "https://c.example",
        "https://d.example", "https://" + "e" * 200 + ".example",
    ])
    assert [address for _name, address in links_of(text)] == [
        "https://a.example", "https://b.example", "https://c.example"]
    assert links_of("") == () and links_of(None) == ()


# --- the names of the links (Ruling 362, §7.9) ------------------------------------------------

@pytest.mark.parametrize("address, name", [
    ("https://instagram.com/club", "Instagram"),
    ("https://www.instagram.com/club", "Instagram"),
    ("https://facebook.com/club", "Facebook"),
    ("https://m.facebook.com/club", "Facebook"),
    ("https://fb.com/club", "Facebook"),
    ("https://youtube.com/@club", "YouTube"),
    ("https://www.youtube.com/@club", "YouTube"),
    ("https://youtu.be/abc", "YouTube"),
    ("https://www.tiktok.com/@club", "TikTok"),
    ("https://ch.linkedin.com/company/club", "LinkedIn"),
    ("https://linkedin.com/company/club", "LinkedIn"),
    ("https://whatsapp.com/channel/abc", "WhatsApp"),
    ("https://chat.whatsapp.com/AbCdEf", "WhatsApp"),
    ("https://wa.me/41790000000", "WhatsApp"),
    ("HTTPS://WWW.INSTAGRAM.COM/Club", "Instagram"),
])
def test_known_sites_get_their_name(address, name):
    assert link_name(address) == name


@pytest.mark.parametrize("address, name", [
    ("https://notinstagram.com/club", "notinstagram.com"),
    ("https://instagram.com.evil.example/club", "instagram.com.evil.example"),
    ("https://www.turnverein-muster.ch", "turnverein-muster.ch"),
    ("https://turnverein-muster.ch/", "turnverein-muster.ch"),
    ("http://verein.example:8080/start", "verein.example"),
    ("https://www2.verein.example", "www2.verein.example"),
    ("https://www.xn--mnchen-3ya.de/verein", "münchen.de"),
    ("https://www.münchen.de/verein", "münchen.de"),
])
def test_other_addresses_show_their_host_without_www(address, name):
    assert link_name(address) == name
