"""Round 30: larger text (Rulings 337-344, §8)."""
import importlib

import pytest
from django.utils import timezone, translation

from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = ("Larger makes all text on the members' pages about an eighth bigger, for clubs with many "
        "older members. Members can still zoom further in their browser.")
# The look as test_earlier_looks keeps it.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


@pytest.fixture(autouse=True)
def appearance():
    return Appearance.load()


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the field (Ruling 337, §8.7) --------------------------------------------------------

def test_the_field_offers_standard_and_larger():
    field = Appearance._meta.get_field("text_size")
    assert (field.max_length, field.default) == (10, "standard")
    assert Appearance.TextSize.values == ["standard", "larger"]
    assert [value for value, _label in field.choices] == ["standard", "larger"]
    with translation.override("en"):
        assert str(field.verbose_name) == "Text size"
        assert str(field.help_text) == HELP
        assert [str(label) for label in Appearance.TextSize.labels] == ["Standard", "Larger"]
    assert Appearance.load().text_size == "standard"


def test_an_earlier_look_has_the_field_without_choices():
    field = EarlierLook._meta.get_field("text_size")
    assert (field.max_length, field.default) == (10, "standard") and not field.choices
    assert EarlierLook.objects.create(used_until=timezone.now()).text_size == "standard"


def test_the_migration_follows_the_heading_font():
    migration = importlib.import_module("theming.migrations.0012_text_size").Migration
    assert migration.dependencies == [("theming", "0011_heading_font")]
    added = {(op.model_name, op.name) for op in migration.operations}
    assert added == {("appearance", "text_size"), ("earlierlook", "text_size")}
    assert all(op.field.default == "standard" for op in migration.operations)


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_standard():
    """The real migration, backwards and forwards: older rows get "standard"."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0011_heading_font")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, layout="cards")
        old.get_model("theming", "EarlierLook").objects.create(layout="cards", used_until=timezone.now())
        migrate([("theming", "0012_text_size")])
        assert list(Appearance.objects.values_list("layout", "text_size")) == [("cards", "standard")]
        assert list(EarlierLook.objects.values_list("layout", "text_size")) == [("cards", "standard")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the look (Ruling 341, §8.7) ---------------------------------------------------------

def test_the_text_size_is_part_of_the_look_right_after_the_layout():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 61 added the edge, round 84 the buttons, round 88 the headings' style
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_an_earlier_look_keeps_its_text_size():
    now = timezone.now()
    record_earlier_look({**BASE, "text_size": "larger"}, BASE, now)
    assert list(EarlierLook.objects.values_list("text_size", flat=True)) == ["larger"]
    # Back to Larger: the Standard look is kept, the Larger entry is current and dropped.
    record_earlier_look(BASE, {**BASE, "text_size": "larger"}, now)
    assert list(EarlierLook.objects.values_list("text_size", flat=True)) == ["standard"]


def test_a_text_size_change_alone_is_a_change_of_look():
    from theming.admin import _look_changed

    assert _look_changed(BASE, {**BASE, "text_size": "larger"})
    assert not _look_changed(BASE, dict(BASE))


# --- the theme's CSS (Rulings 338, 339, §8.1, §8.2) --------------------------------------

import re  # noqa: E402

from django.core.cache import cache  # noqa: E402
from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups import messages  # noqa: E402
from signups.models import Signup  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_email_html import DEFAULT_NOTE, fixed_signup  # noqa: E402
from tests.test_error_pages import render_500  # noqa: E402
from tests.test_dark_mode_choice import with_print  # noqa: E402
from tests.test_second_colour import DEFAULT_CSS, SUNNY, SUNNY_LIGHT_ONLY  # noqa: E402
from theming.theme import current_theme  # noqa: E402

RULE = "html{font-size:112.5%}"
PREVIEW_URL = "/admin/theming/appearance/preview/"


def inline_css(html):
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1)


def with_rule(css):
    """``css`` with the rule right after its first block, the base ``:root{…}``."""
    css = str(css)
    end = css.index("}") + 1
    return css[:end] + RULE + css[end:]


def member_pages(client):
    """The members' pages that use the theme (Ruling 338), and the 404 and 403 pages (§8.2)."""
    session = make_session()
    signup = make_signup(session, status=Signup.Status.PENDING)
    paths = ["/", reverse("session_detail", args=[session.public_id]),
             reverse("signup_sent", args=[session.public_id]), reverse("confirm", args=[signup.token]),
             reverse("manage", args=[signup.token]), reverse("privacy"), "/nothing-here/"]
    pages = [client.get(path, follow=True, **EN) for path in paths]
    assert pages[-1].status_code == 404
    expired = Client(enforce_csrf_checks=True).post(paths[1], {"name": "A"}, **EN)
    assert expired.status_code == 403
    return [response.content.decode() for response in [*pages, expired]]


def test_with_standard_the_css_is_byte_for_byte_as_before(client):
    set_appearance(text_size="standard")
    theme = current_theme()
    assert theme.text_size == "standard"
    assert str(theme.css) == DEFAULT_CSS
    for mode, only in (("light", False), ("dark", False), ("light", True)):
        assert str(theme.css_for_mode(mode, only, text=True)) == str(theme.css_for_mode(mode, only))
    # Round 40 adds only the light colours for paper (Ruling 540).
    assert all(inline_css(html) == with_print(DEFAULT_CSS) for html in member_pages(client))
    set_appearance(**SUNNY)
    assert all(inline_css(html) == with_print(SUNNY_LIGHT_ONLY) for html in member_pages(client))


def test_larger_adds_the_rule_once_between_the_base_block_and_the_dark_block():
    set_appearance(text_size="larger")
    theme = current_theme()
    assert theme.text_size == "larger"
    css = str(theme.css)
    assert css == DEFAULT_CSS.replace("@media", RULE + "@media", 1) == with_rule(DEFAULT_CSS)
    assert css.count("font-size") == 1
    assert RULE not in css.split("@media", 1)[1]  # not repeated in the dark block


def test_the_rule_comes_before_the_font_faces():
    set_appearance(text_size="larger", font="modern", heading_font="classic")
    theme = current_theme()
    css = str(theme.css)
    assert css.index(RULE) < css.index("@media") < css.index("@font-face")
    set_appearance(text_size="standard")
    assert css == with_rule(current_theme().css)


@pytest.mark.parametrize("mode, only", [("light", False), ("dark", False), ("light", True)])
def test_css_for_mode_adds_the_rule_only_when_asked(mode, only):
    set_appearance(text_size="larger", font="rounded")
    theme = current_theme()
    plain = str(theme.css_for_mode(mode, only))
    assert "font-size" not in plain  # the programme and the poster keep their sizes (§8.1)
    assert str(theme.css_for_mode(mode, only, text=True)) == with_rule(plain)
    assert plain.startswith(":root{") and with_rule(plain).count(RULE) == 1


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_members_pages_follow_it(client, layout):
    set_appearance(text_size="larger", layout=layout)
    for html in member_pages(client):
        assert inline_css(html) == with_print(with_rule(DEFAULT_CSS))


def test_an_always_light_club_gets_it_too(client):
    set_appearance(**SUNNY, text_size="larger")
    for html in member_pages(client):
        assert inline_css(html) == with_print(SUNNY_LIGHT_ONLY + RULE)
        assert "prefers-color-scheme" not in inline_css(html)


def test_the_500_page_keeps_its_own_size():
    set_appearance(text_size="larger")
    assert "112.5%" not in render_500()


def test_the_programme_and_the_poster_never_grow(admin_client):
    set_appearance(text_size="larger", font="modern")
    session = make_session()
    for url in (reverse("admin:signups_session_programme"),
                reverse("admin:signups_session_poster", args=[session.pk])):
        response = admin_client.get(url, **EN)
        assert response.status_code == 200
        html = response.content.decode()
        assert inline_css(html) == str(current_theme().css_for_mode("light"))
        assert "112.5%" not in html, url


def test_the_organiser_area_and_emails_keep_their_sizes(admin_client):
    set_appearance(text_size="larger")
    for url in ("/admin/", reverse("admin:signups_session_changelist")):
        assert "112.5%" not in admin_client.get(url, **EN).content.decode(), url
    assert "112.5%" not in messages.build_message(messages.CONFIRM, fixed_signup(), note=DEFAULT_NOTE).html


@pytest.mark.parametrize("stored", ["huge", "", "</style>"])
def test_a_text_size_this_version_does_not_know_counts_as_standard(stored):
    set_appearance(text_size="larger")
    Appearance.objects.update(text_size=stored)  # written outside save()
    cache.clear()
    theme = current_theme()
    assert theme.text_size == "standard"
    assert str(theme.css) == DEFAULT_CSS
    assert str(theme.css_for_mode("light", text=True)) == str(theme.css_for_mode("light"))


@pytest.mark.parametrize("page", ["home", "session"])
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_the_editor_previews_follow_the_saved_text_size(admin_client, page, mode):
    """The previews are iframes: the root size applies inside them (Ruling 342)."""
    set_appearance(text_size="larger")
    html = admin_client.get(PREVIEW_URL, {"page": page, "mode": mode}).content.decode()
    css = inline_css(html)
    assert css.count(RULE) == 1 and css.index(RULE) == css.index("}") + 1
    set_appearance(text_size="standard")
    html = admin_client.get(PREVIEW_URL, {"page": page, "mode": mode}).content.decode()
    assert "font-size" not in inline_css(html)


# --- the steppers' buttons (§8.3) --------------------------------------------------------

from pathlib import Path  # noqa: E402

SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"


def test_the_stepper_buttons_match_the_number_box_at_every_text_size():
    """3rem, as the number box is: 48px at the usual size, as before, and 54px with Larger."""
    css = SITE_CSS.read_text(encoding="utf-8")
    step = re.search(r"\n\.step \{([^}]*)\}", css).group(1)
    assert "width: 3rem; min-height: 3rem; height: 3rem; padding: 0;" in step
    assert "px" not in step
    box = re.search(r"\ninput\[type=text\], input\[type=email\], input\[type=number\] \{([^}]*)\}", css).group(1)
    assert "min-height: 3rem;" in box


# --- the editor (Rulings 341, 342, §8.7) -------------------------------------------------

from datetime import timedelta  # noqa: E402
from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, form_data  # noqa: E402
from tests.test_earlier_looks import MODERN, entries, labels, row_buttons  # noqa: E402
from tests.test_earlier_looks import BASE as LOOK_BASE  # noqa: E402
from tests.test_earlier_looks import page as editor_page  # noqa: E402
from tests.test_two_colour_styles import ALPINE  # noqa: E402
from theming.presets import PRESETS  # noqa: E402

SCRIPT = (Path(__file__).resolve().parent.parent / "theming/static/theming/appearance-admin.js").read_text(
    encoding="utf-8")
LOOKS = 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];'


def test_the_editor_shows_the_field_last_among_the_letters(admin_client):
    html = editor_page(admin_client)
    # Each name once: a group of cards' radios share theirs (round 94, Ruling 4932).
    names = list(dict.fromkeys(re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)))
    start = names.index("font")
    # Round 36: "Letters" holds the two fonts and the text size (Ruling 429); round 88 adds the
    # headings' style after their font (Ruling 4342); round 95 the upload of their own (Ruling 5028).
    assert names[start:start + 6] == ["font", "heading_font", "heading_font_upload", "heading_style", "text_size",
                                      "corners"]
    assert re.search(r'<label[^>]*for="id_text_size"[^>]*>Text size:</label>', html)
    select = re.search(r'<select name="text_size"[^>]*>(.*?)</select>', html, re.S)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select.group(1)) == [
        ("standard", "Standard"), ("larger", "Larger")]
    assert '<option value="standard" selected>' in select.group(1)
    assert 'aria-describedby="id_text_size_helptext"' in select.group(0)
    assert unescape(HELP) in unescape(html)


def test_save_reload_and_refuse_an_unknown_size(admin_client):
    assert admin_client.post(CHANGE_URL, form_data(text_size="larger")).status_code == 302
    assert Appearance.objects.get().text_size == "larger"
    select = re.search(r'<select name="text_size"[^>]*>(.*?)</select>', editor_page(admin_client), re.S)
    assert '<option value="larger" selected>' in select.group(1)
    response = admin_client.post(CHANGE_URL, form_data(text_size="huge"), **EN)
    assert response.status_code == 200 and "Select a valid choice." in response.content.decode()
    assert Appearance.objects.get().text_size == "larger"


def test_the_preview_follows_the_unsaved_text_size(admin_client):
    from theming.admin import _CHOICES

    assert _CHOICES["text_size"] == ["standard", "larger"]
    for mode in ("light", "dark"):
        for page in ("home", "session"):
            html = admin_client.get(PREVIEW_URL, {"text_size": "larger", "mode": mode, "page": page}).content.decode()
            assert inline_css(html).count(RULE) == 1
    set_appearance(text_size="larger")
    html = admin_client.get(PREVIEW_URL, {"text_size": "standard"}).content.decode()
    assert "font-size" not in inline_css(html)
    # An unknown value keeps the saved size.
    assert RULE in inline_css(admin_client.get(PREVIEW_URL, {"text_size": "</style>"}).content.decode())
    assert Appearance.objects.get().text_size == "larger"  # nothing saved


def test_the_previews_open_with_the_saved_text_size(admin_client):
    set_appearance(text_size="larger")
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', editor_page(admin_client))]
    pages = [src for src in sources if src.startswith(PREVIEW_URL + "?")]
    assert len(pages) == 2
    assert all(parse_qs(urlsplit(src).query)["text_size"] == ["larger"] for src in pages)


def test_the_script_sends_it_after_the_layout():
    assert LOOKS in SCRIPT
    assert 'const names = ["accent", "background", "font", "corners", "header"];' in SCRIPT
    # The looks drive the preview's parameters, the listeners and the buttons' loop, which
    # skips a part a button does not carry.
    assert "new URLSearchParams(looks.map((name) => [name, fields[name].value]))" in SCRIPT
    assert "form.addEventListener(type, (e) => looks.includes(e.target.name) && reloadSoon());" in SCRIPT  # Ruling 4922: on the form, as a radio group has no listeners
    assert ("const value = button.dataset[name];\n          if (value === undefined) {\n"
            "            continue;") in SCRIPT
    assert len(SCRIPT.encode()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 915, 1425 and 1347 before)


def test_ready_made_styles_leave_the_text_size(admin_client):
    assert all("text_size" not in preset for preset in PRESETS)
    set_appearance(text_size="larger")
    html = editor_page(admin_client)
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    assert ready_made.count("data-header=") == len(PRESETS) and "data-text_size" not in ready_made


# earlier looks (Ruling 341, §8.7)

def test_a_text_size_change_alone_records_the_old_look(admin_client):
    admin_client.post(CHANGE_URL, form_data(text_size="larger"))
    assert entries() == [LOOK_BASE]
    admin_client.post(CHANGE_URL, form_data())
    assert entries() == [{**LOOK_BASE, "text_size": "larger"}]


def test_an_earlier_look_names_its_text_size_only_where_the_rows_differ(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "text_size": "larger", "dark_mode": "off"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "layout": "cards"}, used_until=now - timedelta(hours=1))
    # After the layout and before dark mode, as in the form.
    assert labels(admin_client) == ["Larger text · Always light", "Picture cards"]  # the saved look's: Ruling 4810
    first, second = row_buttons(editor_page(admin_client))
    assert 'data-text_size="larger"' in first and 'data-text_size="standard"' in second
    assert first.index("data-layout=") < first.index("data-text_size=") < first.index("data-dark_mode=")
    # Where the saved look has it too, nothing is said.
    EarlierLook.objects.filter(text_size="larger").delete()
    assert labels(admin_client) == ["Picture cards"]


def test_with_larger_text_now_a_standard_row_says_so(admin_client):
    set_appearance(**{**MODERN, "text_size": "larger"})
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=timezone.now())
    assert labels(admin_client) == ["Round corners · Standard text size"]  # Ruling 4810


def test_after_a_styles_name_the_text_size_may_follow(admin_client):
    """Styles do not set it, so a style's name does not say it (Rulings 350, 378)."""
    from theming.admin import _NOT_IN_A_STYLE

    assert _NOT_IN_A_STYLE == ("heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout",
                               "text_size", "dark_mode")  # the headings since round 88 (Ruling 4341)
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**ALPINE, "text_size": "larger"}, used_until=now)
    EarlierLook.objects.create(**ALPINE, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Alpine · Larger text", "Alpine"]  # the saved look's size: Ruling 4810
    first, _second = row_buttons(editor_page(admin_client))
    for name, value in {**ALPINE, "text_size": "larger"}.items():
        assert f'data-{name}="{value}"' in first


def test_an_unknown_text_size_in_history_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "text_size": "huge"}, used_until=timezone.now())
    assert labels(admin_client) == ["huge"]  # Ruling 4810
