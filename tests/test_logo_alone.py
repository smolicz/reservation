"""Round 31: a header with the logo alone (Rulings 351-359, §7)."""
import importlib
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone, translation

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
    # Round 32 appends the contact fields (Ruling 360), round 38 the notice's before them (Ruling 481).
    assert fields[len(LOOK):] == ["month_overview", "celebrate", "logo_alone", "club_name", "welcome_text", "notice_text",
                                  "notice_until", "contact_email", "links"]  # round 53 (Ruling 915), 72 (2827)


def test_without_a_logo_it_follows_the_logo_upload(admin_client):
    order = rows(editor_page(admin_client))
    start = order.index("logo_upload")
    # Round 36: "Your club" opens with the name; the icons follow the tick (Ruling 448).
    assert order[start:start + 3] == ["logo_upload", "logo_alone", "home_screen_icons"]
    assert order[start - 1] == "club_name"


def test_with_a_logo_it_follows_the_remove_box(admin_client):
    set_appearance(logo=PNG, logo_type="image/png")
    order = rows(editor_page(admin_client))
    start = order.index("current_logo")
    assert order[start:start + 5] == ["current_logo", "logo_upload", "remove_logo", "logo_alone",
                                      "home_screen_icons"]
    assert order[start - 1] == "club_name"  # round 36 (Ruling 448)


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
    assert order[order.index("current_logo") - 1:order.index("current_logo") + 3] == [
        "club_name", "current_logo", "logo_alone", "home_screen_icons"]  # round 36 (Ruling 448)
    assert 'name="logo_alone"' not in html
    row = html[html.index("field-logo_alone"):html.index("field-home_screen_icons")]
    assert "Logo only in the header" in row
    assert re.search(r'<img src="[^"]*/admin/img/icon-yes\.svg" alt="True">', row)
    Appearance.objects.update(logo=None, logo_type="", logo_alone=False)
    cache.clear()
    order = rows(editor_page(client))
    assert "current_logo" not in order
    assert order[order.index("club_name"):order.index("club_name") + 3] == [
        "club_name", "logo_alone", "home_screen_icons"]


# --- the header (Rulings 353-356, §7.1-§7.3) --------------------------------------------------

from pathlib import Path  # noqa: E402

from django.conf import settings  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.test_text_size import member_pages  # noqa: E402

SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"
RULE = ".brand-alone img { height: 56px; max-width: 100%; object-fit: contain; }"


def header(html):
    """What is inside the member header, as sent."""
    return re.search(r'<header class="site-header[^"]*"[^>]*>\n    (.*?)\n  </header>', html, re.S).group(1)


def logo_url():
    return current_theme().logo_url


def test_with_a_logo_and_the_tick_the_link_holds_the_logo_alone(client):
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png", logo_alone=True)
    pages = member_pages(client)
    assert len(pages) == 8  # home, session, sent, confirm, manage, privacy, 404, expired form
    for html in pages:
        assert header(html) == (
            f'<a class="brand brand-alone" href="/"><img src="{logo_url()}" alt="FC Sonnenberg" height="56"></a>'
        )
        assert "<span>FC Sonnenberg</span></a>" not in html  # left out, not hidden


def test_the_alt_text_is_the_name_in_use(client):
    set_appearance(club_name="", logo=PNG, logo_type="image/png", logo_alone=True)
    html = client.get("/", **EN).content.decode()
    assert f'alt="{settings.CLUB_NAME}" height="56"' in header(html)
    set_appearance(club_name='<b>&"Verein')
    html = client.get("/", **EN).content.decode()
    assert 'alt="&lt;b&gt;&amp;&quot;Verein" height="56"' in header(html)
    assert "<b>&" not in html


def test_without_the_tick_the_header_is_byte_for_byte_as_before(client):
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png")
    before = (f'<a class="brand" href="/"><img src="{logo_url()}" alt="" height="40">'
              "<span>FC Sonnenberg</span></a>")
    for html in member_pages(client):
        assert header(html) == before
        assert "brand-alone" not in html


@pytest.mark.parametrize("tick", [False, True])
def test_without_a_logo_the_tick_changes_nothing(client, tick):
    """Ruling 353: no logo saved, so the name, whatever the tick says."""
    set_appearance(club_name="FC Sonnenberg", logo_alone=tick)
    for html in member_pages(client):
        assert header(html) == '<a class="brand" href="/"><span>FC Sonnenberg</span></a>'


def test_removing_the_logo_shows_the_name_again(admin_client, client):
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png", logo_alone=True)
    assert "brand-alone" in client.get("/", **EN).content.decode()
    admin_client.post(CHANGE_URL, form_data(club_name="FC Sonnenberg", logo_alone="on", remove_logo="on"))
    html = client.get("/", **EN).content.decode()
    assert header(html) == '<a class="brand" href="/"><span>FC Sonnenberg</span></a>'
    # A new logo later brings the choice back.
    set_appearance(logo=PNG, logo_type="image/png")
    assert 'class="brand brand-alone"' in client.get("/", **EN).content.decode()


def test_the_coloured_header_and_a_pattern_keep_the_logo_alone(client):
    set_appearance(logo=PNG, logo_type="image/png", logo_alone=True, header="colour", pattern="waves")
    html = client.get("/", **EN).content.decode()
    assert '<header class="site-header site-header-colour site-header-pattern-waves" style="--col:64rem">' in html
    assert header(html).startswith('<a class="brand brand-alone" href="/"><img ')


def test_the_pictures_and_printouts_still_name_the_club(admin_client):
    """Ruling 356: the programme and the poster keep the name in text."""
    from tests.factories import make_session

    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png", logo_alone=True)
    session = make_session()
    for url in (reverse("admin:signups_session_programme"),
                reverse("admin:signups_session_poster", args=[session.pk])):
        html = admin_client.get(url, **EN).content.decode()
        assert "FC Sonnenberg" in html and "brand-alone" not in html, url


def test_the_500_page_has_no_header():
    from tests.test_error_pages import render_500

    set_appearance(logo=PNG, logo_type="image/png", logo_alone=True)
    assert "brand" not in render_500()


def test_site_css_sizes_the_logo_alone_after_the_brand_image():
    css = SITE_CSS.read_text(encoding="utf-8")
    assert css.count(RULE) == 1
    # Equal specificity, later wins: width: auto carries over from the rule before it, and the
    # logo alone may take the whole width where the logo beside the name takes half (Ruling 439).
    assert "\n.brand img { height: 40px; width: auto; max-width: 50%; object-fit: contain; }\n" + RULE + "\n" in css
    assert css.count("brand-alone") == 1
    assert len(css.encode()) <= 20200  # the shared budget (see test_member_pictures)


# --- not a look (Rulings 352, 359) ------------------------------------------------------------

from tests.test_earlier_looks import BASE as LOOK_BASE  # noqa: E402
from tests.test_earlier_looks import entries  # noqa: E402
from tests.test_first_steps import card, progress  # noqa: E402
from theming.presets import PRESETS  # noqa: E402


def test_it_is_not_part_of_the_look():
    assert "logo_alone" not in LOOK
    assert all("logo_alone" not in preset for preset in PRESETS)


def test_ticking_alone_records_no_earlier_look(admin_client):
    set_appearance(logo=PNG, logo_type="image/png")
    admin_client.post(CHANGE_URL, form_data(logo_alone="on"))
    assert Appearance.objects.get().logo_alone is True
    assert entries() == []
    admin_client.post(CHANGE_URL, form_data())
    assert entries() == []
    # With a change of look, the entry is the look alone.
    admin_client.post(CHANGE_URL, form_data(logo_alone="on", corners="round"))
    assert entries() == [LOOK_BASE]


def test_neither_styles_nor_earlier_looks_carry_it(admin_client):
    set_appearance(logo=PNG, logo_type="image/png", logo_alone=True)
    EarlierLook.objects.create(**{**LOOK_BASE, "corners": "round"}, used_until=timezone.now())
    html = editor_page(admin_client)
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    assert "Recently used" in ready_made and "logo_alone" not in ready_made


def test_first_steps_do_not_count_the_tick_alone(admin_client, settings):
    """Set through the model, the tick does not make a look (Rulings 352, 359)."""
    settings.LANGUAGE_CODE = "en"
    set_appearance(logo_alone=True)
    assert progress(card(admin_client)) == ("0", "3")


def test_first_steps_count_a_save_of_the_page_with_the_tick(admin_client, settings):
    """Any save of the Appearance page counts, as saving the club name does (Ruling 359)."""
    settings.LANGUAGE_CODE = "en"
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(logo_alone="on")).status_code == 302
    assert progress(card(admin_client)) == ("1", "3")


# --- the previews (Ruling 357 as amended) -----------------------------------------------------

from urllib.parse import parse_qs, urlsplit  # noqa: E402

PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
SCRIPT = (Path(__file__).resolve().parent.parent / "theming/static/theming/appearance-admin.js").read_text(
    encoding="utf-8")
ALONE = '<a class="brand brand-alone" href="/"><img src="{}" alt="{}" height="56"></a>'
NAMED = '<a class="brand" href="/"><img src="{}" alt="" height="40"><span>{}</span></a>'


def preview(client, **params):
    from tests.test_point_at_the_preview import unmarked  # round 65's marks are tested there
    response = client.get(PREVIEW_URL, params)
    assert response.status_code == 200
    return header(unmarked(response.content.decode()))


@pytest.mark.parametrize("page", ["home", "session"])
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_the_preview_follows_an_unsaved_tick(admin_client, page, mode):
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png")
    url = logo_url()
    assert preview(admin_client, page=page, mode=mode) == NAMED.format(url, "FC Sonnenberg")
    assert preview(admin_client, page=page, mode=mode, logo_alone="1") == ALONE.format(url, "FC Sonnenberg")
    assert preview(admin_client, page=page, mode=mode, logo_alone="0") == NAMED.format(url, "FC Sonnenberg")
    assert Appearance.objects.get().logo_alone is False  # nothing saved


def test_without_the_parameter_the_preview_shows_the_saved_choice(admin_client):
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png", logo_alone=True)
    url = logo_url()
    assert preview(admin_client) == ALONE.format(url, "FC Sonnenberg")
    assert preview(admin_client, logo_alone="0") == NAMED.format(url, "FC Sonnenberg")
    # A value that is neither keeps the saved choice, like the other parameters.
    for odd in ("", "on", "true", "2"):
        assert preview(admin_client, logo_alone=odd) == ALONE.format(url, "FC Sonnenberg"), odd


def test_the_preview_names_the_logo_with_the_typed_club_name(admin_client):
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png")
    assert preview(admin_client, logo_alone="1", club_name="  Neu  ") == ALONE.format(logo_url(), "Neu")
    assert preview(admin_client, logo_alone="1", club_name="") == ALONE.format(logo_url(), settings.CLUB_NAME)


def test_without_a_saved_logo_the_preview_shows_the_name(admin_client):
    set_appearance(club_name="FC Sonnenberg")
    assert preview(admin_client, logo_alone="1") == '<a class="brand" href="/"><span>FC Sonnenberg</span></a>'


def test_the_email_preview_is_the_same_with_or_without_it(admin_client):
    """The emails already show the logo alone (Ruling 358)."""
    set_appearance(club_name="FC Sonnenberg", logo=PNG, logo_type="image/png")
    plain = admin_client.get(EMAIL_PREVIEW_URL).content.decode()
    for value in ("1", "0"):
        assert admin_client.get(EMAIL_PREVIEW_URL, {"logo_alone": value}).content.decode() == plain


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("tick, sent", [(False, "0"), (True, "1")])
def test_the_previews_open_with_the_saved_tick(admin_client, tick, sent):
    set_appearance(logo=PNG, logo_type="image/png", logo_alone=tick)
    pages, email = preview_sources(editor_page(admin_client))
    assert all(query["logo_alone"] == [sent] for query in pages)
    assert "logo_alone" not in email


def test_after_a_failed_save_the_previews_open_with_the_typed_tick(admin_client):
    set_appearance(logo=PNG, logo_type="image/png")
    response = admin_client.post(CHANGE_URL, form_data(logo_alone="on", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["logo_alone"] == ["1"] for query in pages)
    assert Appearance.objects.get().logo_alone is False


def test_the_script_sends_the_tick_and_follows_it_at_once():
    assert ("const { club_name: clubName, welcome_text: welcome, notice_text: notice, cover_focus: focus, "
            "remove_cover: remove, cover_upload: coverUpload, logo_alone: alone } = form.elements;") in SCRIPT
    # Always 1 or 0, to the two page previews only: the email preview takes the look and the name.
    pages_only = SCRIPT[SCRIPT.index('if (!frame.hasAttribute("data-fit-height")) {\n      params.set("page"'):]
    pages_only = pages_only[:pages_only.index("\n    }\n")]
    assert '\n      params.set("logo_alone", alone.checked ? "1" : "0");' in pages_only
    assert SCRIPT.count('"logo_alone"') == 1
    # A tick fires change, like the cover's focus and remove box: the previews reload at once.
    assert ('for (const field of [focus, remove, alone]) {\n'
            '    field?.addEventListener("change", reloadPreviews);') in SCRIPT
    # Not a look: the styles and earlier looks leave it (Ruling 352).
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in SCRIPT
    assert len(SCRIPT.encode()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 915, 1425 and 1347 before)
