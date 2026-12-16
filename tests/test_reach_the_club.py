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


# --- the form (Rulings 361, 376, §7.8) --------------------------------------------------------

import re  # noqa: E402
from html import unescape  # noqa: E402

from django.contrib.admin.widgets import AdminTextareaWidget  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, form_data, staff_client  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402


def links_errors(text):
    """The links' errors after a save, in English."""
    form = AppearanceForm(data=form_data(links=text), instance=Appearance.load())
    with translation.override("en"):
        form.is_valid()
        return [str(message) for message in form.errors.get("links", [])]


def cleaned_links(text):
    form = AppearanceForm(data=form_data(links=text), instance=Appearance.load())
    assert form.is_valid(), form.errors
    return form.cleaned_data["links"]


def test_the_form_has_the_two_fields_last():
    fields = AppearanceForm.Meta.fields
    assert tuple(fields[:len(LOOK)]) == LOOK
    assert fields[len(LOOK):] == ["logo_alone", "club_name", "welcome_text", "contact_email", "links"]


def test_the_links_box_has_three_rows():
    widget = AppearanceForm().fields["links"].widget
    assert isinstance(widget, AdminTextareaWidget) and widget.attrs["rows"] == 3


def test_three_links_are_kept_one_per_line_stripped():
    text = "  https://verein.example  \r\n\r\nhttps://instagram.com/verein\r\n   \r\nhttps://wa.me/41790000000\r\n"
    assert cleaned_links(text) == "https://verein.example\nhttps://instagram.com/verein\nhttps://wa.me/41790000000"
    assert cleaned_links("") == "" and cleaned_links("\n  \n") == ""


def test_a_fourth_link_is_refused():
    text = "https://a.example\nhttps://b.example\nhttps://c.example\nhttps://d.example"
    assert links_errors(text) == ["At most three links, one per line."]
    assert links_errors("\n".join(text.splitlines()[:3]) + "\n\n\n") == []


@pytest.mark.parametrize("line", [
    "ftp://files.example/club",
    "javascript:alert(1)",
    "JavaScript://example.com/%0Aalert(1)",
    "mailto:info@verein.example",
    "www.verein.example",
    "verein.example",
    "https://",
    "https://verein example",
    "https://instagram.com@evil.example",
    "https://user:secret@verein.example",
    "data:text/html,hi",
])
def test_an_address_that_is_not_a_web_address_is_refused(line):
    assert links_errors(f"https://verein.example\n{line}") == ["Line 2 is not a web address."]


def test_http_and_https_are_accepted_in_any_case():
    assert links_errors("http://verein.example\nHTTPS://Verein.Example/Start?a=1#b") == []


def test_line_numbers_count_the_lines_as_typed():
    """Blank lines included (§7.8), so the number is the line the organiser sees."""
    assert links_errors("\n\nhttps://ok.example\n\nftp://bad.example\n") == ["Line 5 is not a web address."]
    assert links_errors("ftp://a.example\nhttps://ok.example\ngopher://b.example") == [
        "Line 1 is not a web address.", "Line 3 is not a web address."]


def test_an_address_longer_than_200_characters_is_refused():
    long = "https://verein.example/" + "a" * (200 - len("https://verein.example/"))
    assert len(long) == 200 and links_errors(long) == []
    assert links_errors(f"https://ok.example\n{long}b") == [
        "Line 2 is too long: at most 200 characters."]


def test_too_many_and_a_bad_line_are_both_named():
    text = "https://a.example\nftp://b.example\nhttps://c.example\nhttps://d.example"
    assert links_errors(text) == ["At most three links, one per line.", "Line 2 is not a web address."]


def test_the_email_is_stripped_and_checked():
    form = AppearanceForm(data=form_data(contact_email="  fragen@verein.example "), instance=Appearance.load())
    assert form.is_valid() and form.cleaned_data["contact_email"] == "fragen@verein.example"
    form = AppearanceForm(data=form_data(contact_email="fragen at verein"), instance=Appearance.load())
    assert not form.is_valid() and "contact_email" in form.errors


# --- the fieldset (Ruling 377, §7.7) ---------------------------------------------------------

CONTACT = ("Contact", {"fields": ["contact_email", "links"]})


def fieldsets_of(client):
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    with translation.override("en"):
        return [(str(name) if name else None, options) for name, options in response.context["adminform"].fieldsets]


def give_a_cover():
    from signups.pictures import process
    from tests.factories import jpeg_bytes

    appearance = Appearance.load()
    appearance.set_cover(process(jpeg_bytes((1600, 600))))
    appearance.save()


def test_the_contact_fieldset_comes_last_for_editors(admin_client):
    fieldsets = fieldsets_of(admin_client)
    assert len(fieldsets) == 3 and fieldsets[2] == CONTACT
    assert fieldsets[1][0] == "Cover picture"


def test_it_comes_after_the_cover_picture_with_a_cover(admin_client):
    give_a_cover()
    fieldsets = fieldsets_of(admin_client)
    assert fieldsets[1][0] == "Cover picture" and fieldsets[1][1]["fields"][0] == "cover_previews"
    assert fieldsets[2] == CONTACT


def test_viewers_see_it_read_only(client):
    set_appearance(contact_email=ADDRESS, links="https://verein.example\nhttps://wa.me/4179")
    viewer = staff_client(client, "view_appearance")
    assert fieldsets_of(viewer)[-1] == CONTACT
    html = viewer.get(CHANGE_URL, **EN).content.decode()
    assert 'name="contact_email"' not in html and 'name="links"' not in html
    row = html[html.index("field-contact_email"):]
    assert ADDRESS in row and "https://verein.example<br>https://wa.me/4179" in row


def test_the_editor_shows_the_labels_and_help(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    order = re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)
    assert order[order.index("cover_focus") + 1:] == ["contact_email", "links"]
    assert re.search(r'<h2[^>]*>Contact</h2>', html)
    assert re.search(r'<label[^>]*for="id_contact_email"[^>]*>Email for questions:</label>', html)
    assert re.search(r'<input type="email" name="contact_email"[^>]*>', html)
    assert re.search(r'<label[^>]*for="id_links"[^>]*>Links:</label>', html)
    assert re.search(r'<textarea name="links" cols="40" rows="3" class="vLargeTextField"', html)
    for field, text in (("contact_email", EMAIL_HELP), ("links", LINKS_HELP)):
        found = re.search(rf'<div class="help" id="id_{field}_helptext">\s*<div>(.*?)</div>', html, re.S)
        assert unescape(found.group(1)) == text


def test_the_editor_saves_both_and_refuses_a_bad_line(admin_client):
    Appearance.load()
    data = form_data(contact_email=ADDRESS, links="https://verein.example\r\n\r\nhttps://fb.com/verein\r\n")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    saved = Appearance.objects.get()
    assert (saved.contact_email, saved.links) == (ADDRESS, "https://verein.example\nhttps://fb.com/verein")
    response = admin_client.post(CHANGE_URL, form_data(contact_email=ADDRESS, links="javascript:alert(1)"), **EN)
    assert response.status_code == 200 and "Line 1 is not a web address." in response.content.decode()
    assert Appearance.objects.get().links == "https://verein.example\nhttps://fb.com/verein"


# --- the footer (Ruling 363 as amended, §7.3) -------------------------------------------------

from datetime import timedelta  # noqa: E402
from pathlib import Path  # noqa: E402

from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from tests.factories import make_session, make_signup  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PREVIEW_URL = "/admin/theming/appearance/preview/"


def footer_line(html):
    """The footer's row: the club name, the contact, Privacy."""
    footer = re.search(r'<footer class="site-footer"[^>]*>(.*?)</footer>', html, re.S).group(1)
    return re.search(r"<p>.*?</p>", footer, re.S).group(0)


def member_pages(client):
    session = make_session()
    signup = make_signup(session)
    return {
        "home": client.get("/", **EN),
        "session": client.get(reverse("session_detail", args=[session.public_id]), **EN),
        "privacy": client.get(reverse("privacy"), **EN),
        "manage": client.get(reverse("manage", args=[signup.token]), **EN),
        "sent": client.get(reverse("signup_sent", args=[session.public_id]), **EN),
        "not found": client.get("/s/nope/", **EN),
    }


def test_without_the_fields_the_footer_is_as_before(client):
    set_appearance(club_name="Verein Nord")
    for name, response in member_pages(client).items():
        assert footer_line(response.content.decode()) == (
            '<p><span>Verein Nord</span> <a href="/privacy/">Privacy</a></p>'), name


def test_the_footer_shows_the_email_then_the_links_then_privacy(client):
    set_appearance(club_name="Verein Nord", contact_email=ADDRESS, links=LINKS)
    expected = (
        '<p><span>Verein Nord</span>'
        f' <a href="mailto:{ADDRESS}">{ADDRESS}</a>'
        ' <a href="https://www.turnverein-muster.ch">turnverein-muster.ch</a>'
        ' <a href="https://instagram.com/tv_muster">Instagram</a>'
        ' <a href="https://www.facebook.com/tvmuster">Facebook</a>'
        ' <a href="/privacy/">Privacy</a></p>'
    )
    for name, response in member_pages(client).items():
        assert response.status_code in (200, 404), name
        assert footer_line(response.content.decode()) == expected, name


def test_the_email_alone_and_the_links_alone(client):
    set_appearance(club_name="Verein Nord", contact_email=ADDRESS)
    assert footer_line(client.get("/", **EN).content.decode()) == (
        f'<p><span>Verein Nord</span> <a href="mailto:{ADDRESS}">{ADDRESS}</a> <a href="/privacy/">Privacy</a></p>')
    set_appearance(contact_email="", links="https://wa.me/41790000000")
    assert footer_line(client.get("/", **EN).content.decode()) == (
        '<p><span>Verein Nord</span> <a href="https://wa.me/41790000000">WhatsApp</a>'
        ' <a href="/privacy/">Privacy</a></p>')


def test_the_footer_links_carry_no_rel_or_target_and_have_no_dot(client):
    set_appearance(contact_email=ADDRESS, links=LINKS)
    line = footer_line(client.get("/", **EN).content.decode())
    assert "rel=" not in line and "target=" not in line and "·" not in line


def test_the_addresses_are_escaped_and_the_mailto_encoded(client):
    set_appearance(contact_email="tv+fragen@verein.example",
                   links="https://verein.example/?a=1&b=<2>")
    line = footer_line(client.get("/", **EN).content.decode())
    assert '<a href="mailto:tv+fragen@verein.example">tv+fragen@verein.example</a>' in line
    assert '<a href="https://verein.example/?a=1&amp;b=&lt;2&gt;">verein.example</a>' in line
    # A question mark or an ampersand in the address cannot add a subject or a copy.
    Appearance.objects.update(contact_email="a?cc=x&subject=y@verein.example")
    from django.core.cache import cache
    cache.clear()
    line = footer_line(client.get("/", **EN).content.decode())
    assert 'href="mailto:a%3Fcc%3Dx%26subject%3Dy@verein.example"' in line


def test_a_long_address_may_wrap_in_the_footer():
    css = (ROOT / "signups/static/signups/site.css").read_text()
    rule = re.search(r"^\.site-footer a \{([^}]*)\}", css, re.M).group(1)
    assert "overflow-wrap: anywhere;" in rule


# --- the session page line (Ruling 364 as amended, §7.4) --------------------------------------

LINE = re.compile(r'<p class="hint">Questions\? Write to the club: <a href="mailto:([^"]*)">([^<]*)</a></p>')


def session_page(client, session):
    response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
    assert response.status_code == 200
    return response.content.decode()


def sessions_in_every_state():
    now = timezone.now()
    full = make_session(max_people=2)
    make_signup(full, adults=1, children=1)
    return {
        "open": (make_session(), '<p class="rule">'),
        "full": (full, '<p class="rule">'),
        "closed": (make_session(starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1)),
                   "Sign-up for this session is closed."),
        "over": (make_session(starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1)),
                 '<p class="way-on">'),
        "cancelled": (make_session(cancelled_at=now), '<p class="way-on">'),
    }


def test_the_session_page_line_shows_in_every_state_after_its_content(client):
    set_appearance(contact_email=ADDRESS)
    for state, (session, last) in sessions_in_every_state().items():
        html = session_page(client, session)
        found = LINE.search(html)
        assert found and found.groups() == (ADDRESS, ADDRESS), state
        assert html.rindex(last) < found.start(), state
        main = re.search(r"<main[^>]*>(.*)</main>", html, re.S).group(1)
        assert main.rstrip().endswith(found.group(0)), state


def test_the_full_state_has_the_line_below_the_waiting_list_form(client):
    set_appearance(contact_email=ADDRESS)
    session, _last = sessions_in_every_state()["full"]
    html = session_page(client, session)
    assert "Join the waiting list" in html and html.index("</form>") < LINE.search(html).start()


def test_no_line_without_an_email(client):
    set_appearance(links=LINKS)
    for state, (session, _last) in sessions_in_every_state().items():
        assert "Questions?" not in session_page(client, session), state


# --- the previews (Rulings 364, 375, §7.5) -----------------------------------------------------

def test_the_previews_show_the_saved_contact(admin_client):
    set_appearance(club_name="Verein Nord", contact_email=ADDRESS, links=LINKS)
    session = admin_client.get(PREVIEW_URL, {"page": "session"}).content.decode()
    assert LINE.search(session).groups() == (ADDRESS, ADDRESS)
    home = admin_client.get(PREVIEW_URL, {"page": "home", "contact_email": "x@y.example",
                                          "links": "https://other.example"}).content.decode()
    line = footer_line(home)
    assert ADDRESS in line and ">Instagram<" in line and "other.example" not in line and "x@y" not in line


def test_the_previews_have_no_contact_without_one(admin_client):
    Appearance.load()
    session = admin_client.get(PREVIEW_URL, {"page": "session"}).content.decode()
    assert "Questions?" not in session and "mailto:" not in session
