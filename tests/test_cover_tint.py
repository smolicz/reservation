"""Round 62: a cover in the club's colours (Rulings 1801-1812; the builder check, 1821-1833,
binds; 1850a- in §4)."""
import importlib
import re
from io import StringIO

import pytest
from django import forms
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone, translation

from signups.pictures import process
from tests.factories import jpeg_bytes
from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, staff_client
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.look_code import look_code
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Cover, cover_tint_of, current_theme, preview_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "Colours of the picture"
HELP = "Drawn by the browser: the file stays as it is, and link previews show it as taken."
CHOICES = [("none", "As taken"), ("soft", "Soft tint"), ("duo", "Club colours")]
TINTS = ("none", "soft", "duo")
DEFAULT_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"  # look3/: Ruling 3926; look4/: Ruling 4338


def with_cover(**fields) -> Appearance:
    appearance = Appearance.objects.defer("logo", "cover_large", "cover_small").get_or_create(pk=1)[0]
    appearance.set_cover(process(jpeg_bytes((1600, 600))))
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    cache.clear()
    return appearance


def stored() -> Appearance:
    return Appearance.objects.get(pk=1)


def upload():
    return SimpleUploadedFile("cover.jpg", jpeg_bytes((1600, 600)), content_type="image/jpeg")


# --- the field (Rulings 1801, 1809; plan task 1) -------------------------------------------------

def test_the_field_is_a_choice_of_three_that_starts_as_taken():
    field = Appearance._meta.get_field("cover_tint")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "none" == Appearance.CoverTint.NONE
    assert Appearance.CoverTint.values == list(TINTS)
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert [(value, str(label)) for value, label in Appearance.CoverTint.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().cover_tint == "none"


def test_the_field_follows_how_the_picture_sits_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("cover_tint") == names.index("cover_style") + 1


def test_the_migration_adds_the_one_field_after_round_61():
    migration = importlib.import_module("theming.migrations.0026_cover_tint").Migration
    assert migration.dependencies == [("theming", "0025_edge")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "cover_tint")
    assert (operation.field.default, operation.field.max_length) == ("none", 10)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form: a select saved like how the picture sits (Ruling 1809) ----------------------------

def test_the_form_declares_it_like_how_the_picture_sits():
    field = AppearanceForm.declared_fields["cover_tint"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False  # empty means unchanged
    assert list(field.choices) == list(Appearance.CoverTint.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "cover_tint" not in AppearanceForm.Meta.fields
    assert "cover_tint" not in OPTIONAL_FIELDS
    declared = list(AppearanceForm.declared_fields)
    assert declared.index("cover_tint") == declared.index("cover_style") + 1
    assert AppearanceForm(instance=with_cover(cover_tint="duo"))["cover_tint"].initial == "duo"


@pytest.mark.parametrize("tint", TINTS)
def test_the_editor_saves_the_tint_and_leaves_the_file_alone(admin_client, tint):
    with_cover(cover_tint="soft" if tint != "soft" else "duo")
    before = (bytes(stored().cover_large), bytes(stored().cover_small))
    assert admin_client.post(CHANGE_URL, form_data(cover_tint=tint)).status_code == 302
    after = stored()
    assert (after.cover_tint, (bytes(after.cover_large), bytes(after.cover_small))) == (tint, before)


def test_a_post_without_the_tint_keeps_the_stored_one(admin_client):
    with_cover(cover_tint="duo", cover_style="tall", cover_focus="top")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    after = stored()
    assert (after.club_name, after.cover_tint, after.cover_style, after.cover_focus) == (
        "Renamed", "duo", "tall", "top")
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="")).status_code == 302
    assert stored().cover_tint == "duo"


def test_the_tint_and_the_style_are_saved_together(admin_client):
    with_cover()
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="soft", cover_style="beside")).status_code == 302
    assert (stored().cover_tint, stored().cover_style) == ("soft", "beside")


def test_replacing_the_cover_keeps_the_tint_and_an_upload_can_set_it(admin_client):
    """Ruling 1809: the tint belongs to any cover, like how it sits."""
    with_cover(cover_tint="duo")
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload())).status_code == 302
    assert (stored().cover_tint, bool(stored().cover_width)) == ("duo", True)
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload(), cover_tint="soft")).status_code == 302
    assert stored().cover_tint == "soft"


def test_removing_the_cover_keeps_the_tint_for_the_next_one(admin_client):
    with_cover(cover_tint="soft")
    assert admin_client.post(CHANGE_URL, form_data(remove_cover="on")).status_code == 302
    assert (stored().cover_width, stored().cover_tint) == (0, "soft")
    assert current_theme().cover is None
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload())).status_code == 302
    assert current_theme().cover.tint == "soft"


def test_a_tint_can_be_chosen_before_there_is_a_cover(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="duo")).status_code == 302
    assert stored().cover_tint == "duo" and current_theme().cover is None


def test_an_unknown_tint_is_refused_and_changes_nothing(admin_client):
    with_cover(cover_tint="soft")
    response = admin_client.post(CHANGE_URL, form_data(cover_tint="sepia", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. sepia is not one of the available choices." in response.content.decode()
    assert (stored().cover_tint, stored().club_name) == ("soft", "")


def test_a_new_tint_keeps_the_sample_flag_and_records_no_earlier_look(admin_client):
    """Ruling 1809, as Ruling 1440a: the tint is how any cover is drawn, not a new picture."""
    with_cover(cover_is_sample=True)
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="duo")).status_code == 302
    assert (stored().cover_tint, stored().cover_is_sample) == ("duo", True)
    assert not EarlierLook.objects.exists()  # not a change of look


# --- shown right after how the picture sits (Rulings 1801, 1826) ---------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


@pytest.mark.parametrize("cover", [False, True])
def test_the_editor_shows_it_right_after_how_the_picture_sits(admin_client, cover):
    if cover:
        with_cover(cover_tint="soft")
    else:
        set_appearance(cover_tint="soft")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("cover_style") + 1] == "cover_tint"
    assert found[found.index("cover_tint") + 1] == ("remove_cover" if cover else "contact_email")
    select = re.search(r'<select name="cover_tint"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_cover_tint"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("none", "", "As taken"), ("soft", " selected", "Soft tint"), ("duo", "", "Club colours")]
    assert re.search(r'<label[^>]*for="id_cover_tint"[^>]*>Colours of the picture:</label>', html)
    assert '<div class="help" id="id_cover_tint_helptext">' in html
    assert HELP in html


def test_a_viewer_sees_no_tint_field(client):
    with_cover(cover_tint="duo")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="cover_tint"' not in html and "field-cover_tint" not in html and LABEL not in html


# --- not part of a look (Rulings 1802, 1809, as 1434) --------------------------------------------

def test_it_is_not_part_of_the_look():
    assert "cover_tint" not in LOOK and len(LOOK) == 16  # round 84 added the buttons, round 88 the headings
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "cover_tint" not in [field.name for field in model._meta.get_fields()]


@pytest.mark.parametrize("tint", TINTS)
def test_the_look_code_is_the_same_for_every_tint(admin_client, tint):
    with_cover(cover_tint=tint)
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<input type="text" class="look-code" value="([^"]+)"', html).group(1) == DEFAULT_CODE


def test_a_pasted_code_leaves_the_tint_alone(admin_client):
    with_cover(cover_tint="duo")
    other = "look2/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on/wave"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=other)).status_code == 302
    assert (stored().layout, stored().edge, stored().cover_tint) == ("cards", "wave", "duo")


def test_a_saved_style_neither_carries_nor_changes_it(admin_client):
    with_cover(cover_tint="soft")
    assert admin_client.post(CHANGE_URL, form_data(save_style_as="Summer", layout="cards")).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "cover_tint")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-cover_tint" not in html
    assert stored().cover_tint == "soft"


def test_a_planned_look_leaves_it_as_saved():
    with_cover(cover_tint="duo")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards" and theme.cover.tint == "duo"


def test_a_preview_of_a_look_leaves_it_as_saved():
    with_cover(cover_tint="soft")
    look = {name: getattr(stored(), name) for name in LOOK} | {"layout": "cards", "edge": "wave"}
    assert preview_theme(look).cover.tint == "soft"


# --- the theme carries the tint (Rulings 1809, 1829) ---------------------------------------------

def test_the_cover_carries_the_tint_after_the_style():
    names = list(Cover.__dataclass_fields__)
    assert names[names.index("style") + 1] == "tint"
    assert Cover.__dataclass_fields__["tint"].default == "none"
    # The positional call of the editor's preview keeps working.
    assert Cover("a", "b", 640, 240, 640, 240, "center").tint == "none"


def theme_with(**fields):
    appearance = Appearance(cover_width=1600, cover_height=600, cover_small_width=640, cover_small_height=240)
    for name, value in fields.items():
        setattr(appearance, name, value)
    return theme_from(appearance)


@pytest.mark.parametrize("stored_tint, effective", [
    ("none", "none"), ("soft", "soft"), ("duo", "duo"),
    ("sepia", "none"), ("", "none"), ("DUO", "none"), (" duo", "none"),  # a row written outside the form
])
def test_the_tint_the_page_draws(stored_tint, effective):
    assert cover_tint_of(Appearance(cover_tint=stored_tint)) == effective
    assert theme_with(cover_tint=stored_tint).cover.tint == effective


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_every_style_keeps_its_tint(style):
    cover = theme_with(cover_tint="duo", cover_style=style, welcome_text="Hello").cover
    assert (cover.style, cover.tint) == (style, "duo")


def test_no_cover_no_tint():
    assert theme_from(Appearance(cover_tint="duo")).cover is None


def test_the_saved_tint_reaches_the_families_theme():
    with_cover(cover_tint="soft")
    assert current_theme().cover.tint == "soft"
    set_appearance(cover_tint="duo")
    assert current_theme().cover.tint == "duo"


# --- the editor's previews (Rulings 1807, 1826) --------------------------------------------------

from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from theming.admin import _CHOICES, BLANK, preview_appearance  # noqa: E402

PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"


def test_the_preview_checks_it_against_the_three_values():
    assert _CHOICES["cover_tint"] == ["none", "soft", "duo"]


def test_the_preview_follows_a_valid_parameter_and_keeps_the_saved_tint_otherwise():
    assert preview_appearance({}).cover_tint == "none"
    with_cover(cover_tint="soft")
    assert preview_appearance({}).cover_tint == "soft"  # the saved tint
    for tint in TINTS:
        assert preview_appearance({"cover_tint": tint}).cover_tint == tint
    for odd in ("", "sepia", "DUO", "duo "):
        assert preview_appearance({"cover_tint": odd}).cover_tint == "soft", odd
    assert stored().cover_tint == "soft"  # nothing saved


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("tint", TINTS)
def test_the_previews_open_with_the_saved_tint(admin_client, tint):
    with_cover(cover_tint=tint)
    pages, email = preview_sources(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert all(query["cover_tint"] == [tint] for query in pages)
    assert "cover_tint" not in email  # the email has no cover


def test_after_a_failed_save_the_previews_open_with_the_typed_tint(admin_client):
    with_cover()
    response = admin_client.post(CHANGE_URL, form_data(cover_tint="duo", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["cover_tint"] == ["duo"] for query in pages)
    assert stored().cover_tint == "none"


# --- the home page (Rulings 1803, 1804, 1806, 1812; plan task 2) ---------------------------------

from datetime import timedelta  # noqa: E402
from pathlib import Path  # noqa: E402
from unittest import mock  # noqa: E402

from django.template import engines  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups import views  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import PNG  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT / "signups/templates/signups/home.html"
TINT_CSS = ROOT / "signups/static/signups/tint.css"
SHEET = f'<link rel="stylesheet" href="{static("signups/tint.css")}">'
# What this round adds to home.html: twice the classes, once the sheet (Ruling 1812).
CLASSES = '{% if theme.cover.tint == "soft" %} cover-soft{% elif theme.cover.tint == "duo" %} cover-duo{% endif %}'
LINK = ('{% if theme.cover and theme.cover.tint != "none" %}'
        "<link rel=\"stylesheet\" href=\"{% static 'signups/tint.css' %}\">{% endif %}")
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
WRAPPER = {"band": "cover", "tall": "cover cover-tall", "beside": "cover cover-beside"}
TINT_CLASS = {"none": "", "soft": " cover-soft", "duo": " cover-duo"}


def home(client, path="/"):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def head(html):
    return html[:html.index("</head>")]


def cover_div(html, classes):
    """The cover's wrapper with its picture; the editor's previews mark it for pointing at,
    which round 65 tests on its own (Ruling 2150b), so the marks are left out here."""
    html = re.sub(r' data-pick="\w+" data-pick-label="[^"]*"', "", html)
    match = re.search(r'<div class="%s"><img [^>]*></div>' % re.escape(classes), html)
    return match.group(0) if match else None


def test_home_html_has_the_additions_once_each():
    source = HOME.read_text(encoding="utf-8")
    assert source.count(CLASSES) == 2 and source.count(LINK) == 1
    assert source.count("cover-soft") == 2 and source.count("cover-duo") == 2 and source.count("tint.css") == 1
    # Inside the two wrappers' class attributes, which end there (the preview's marks for
    # pointing at may follow, Ruling 2150b).
    assert '<div class="cover{% if theme.cover.style == "tall" %} cover-tall{% endif %}' + CLASSES + '"' in source
    assert '<div class="cover cover-beside' + CLASSES + '"' in source
    # The last sheet of the scripts block, after cover.css (Ruling 1804).
    scripts = source[source.index("{% block scripts %}"):]
    scripts = scripts[:scripts.index("{% endblock %}")]
    assert scripts.endswith(LINK) and scripts.index("signups/cover.css") < scripts.index(LINK)


def without_this_round():
    """Today's home.html less this round's additions."""
    return HOME.read_text(encoding="utf-8").replace(CLASSES, "").replace(LINK, "")


def home_now_and_before(client, path="/"):
    before = {}
    real = views.render

    def spy(request, template_name, context=None, *args, **kwargs):
        before["html"] = engines["django"].from_string(without_this_round()).render(context, request)
        return real(request, template_name, context, *args, **kwargs)

    with mock.patch.object(views, "render", spy):
        now = home(client, path)
    return CSRF.sub("", now), CSRF.sub("", before["html"])


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("fields", [
    {}, {"cover_style": "band"}, {"cover_style": "tall", "welcome_text": "Hello"}, {"cover_style": "tall"},
    {"cover_style": "beside", "welcome_text": "Hello"},
    {"cover_style": "beside", "logo": PNG, "logo_type": "image/png"},
    {"cover_style": "tall", "notice_text": "Summer break", "welcome_text": "Hello"},
    {"cover_style": "band", "notice_text": "Summer break", "header": "colour", "edge": "wave"},
])
def test_as_taken_the_page_is_byte_for_byte_as_before(client, layout, fields):
    """Ruling 1806: with «As taken» every addition renders empty."""
    with_cover(layout=layout, cover_tint="none", **fields)
    make_session(title="Soon")
    now, before = home_now_and_before(client)
    assert now == before
    assert "cover-soft" not in now and "cover-duo" not in now and "tint.css" not in now


@pytest.mark.parametrize("tint", ["soft", "duo"])
def test_without_a_cover_a_stored_tint_does_nothing(client, tint):
    set_appearance(cover_tint=tint, welcome_text="Hello")
    now, before = home_now_and_before(client)
    assert now == before
    assert "cover-" not in now and "tint.css" not in now


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
@pytest.mark.parametrize("tint", ["none", "soft", "duo"])
def test_the_wrapper_wears_the_tint_in_every_style(client, style, tint):
    with_cover(cover_style=style, cover_tint=tint, welcome_text="Hello")
    html = home(client)
    div = cover_div(html, WRAPPER[style] + TINT_CLASS[tint])
    assert div and html.count('<div class="cover') == 1
    assert ('alt=""' in div) and html.count("<img ") == 1  # the one picture, decoration (Ruling 1808)
    assert (SHEET in head(html)) is (tint != "none")
    assert html.count("tint.css") == (tint != "none")


def test_the_sheet_is_linked_last_in_the_scripts_block(client):
    """Ruling 1804: after cover.css (and every other sheet of the block); motion.css is its own block."""
    with_cover(cover_style="tall", cover_tint="duo", layout="cards", month_overview=True, motion="fade",
               welcome_text="Hi", header="colour", edge="curve")
    make_session(title="Soon", spotlight=True)
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    html = head(home(client))
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', html)
    # welcome.css with any welcome text since Ruling 2915, in its place before the tint's;
    # status.css (Ruling 3521), then lines.css (Ruling 3605) right after site.css on every themed
    # page (Ruling 3653a).
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "cover", "welcome", "tint", "edge",
                      "motion"]
    set_appearance(cover_style="band")
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', head(home(client)))
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "welcome", "tint", "edge", "motion"]


@pytest.mark.parametrize("tint", ["soft", "duo"])
def test_other_pages_never_show_the_tint(client, tint):
    """Ruling 1803: only the home page draws the cover."""
    with_cover(cover_style="tall", cover_tint=tint, welcome_text="Hello")
    session = make_session()
    signup = make_signup(session)
    for path in (reverse("session_detail", args=[session.public_id]), "/privacy/", "/my/",
                 reverse("manage", args=[signup.token])):
        html = home(client, path)
        assert "cover-soft" not in html and "cover-duo" not in html and "tint.css" not in html, path


def test_the_poster_and_the_programme_ignore_the_tint(admin_client):
    with_cover(cover_tint="duo")
    session = make_session()
    for url in (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/"):
        html = home(admin_client, url)
        assert "tint.css" not in html and "cover-duo" not in html, url


def test_emails_the_manifest_the_pictures_and_the_files_ignore_the_tint(client, settings):
    """Rulings 1803, 1828: the same bytes with and without it; link previews show it as taken."""
    from signups import link_card, messages
    from signups.share_picture import cover_bytes, share_picture_png
    from tests.test_email_html import DEFAULT_NOTE, fixed_signup

    settings.LANGUAGE_CODE = "en"
    with_cover(welcome_text="Hello")
    session = make_session(title="Basteln")
    signup = fixed_signup()

    def made():
        theme = current_theme()
        return (messages.build_message(messages.CONFIRM, signup, note=DEFAULT_NOTE).html,
                client.get("/manifest.webmanifest").content,
                share_picture_png(session), link_card.draw(session, theme, cover_bytes()),
                client.get(theme.cover.large_url).content, client.get(theme.cover.small_url).content,
                CSRF.sub("", home(client, reverse("session_detail", args=[session.public_id]))))

    taken = made()
    for tint in ("soft", "duo"):
        # Not saved through the model: the same updated_at, so the same versions in the URLs.
        Appearance.objects.filter(pk=1).update(cover_tint=tint)
        cache.clear()
        assert current_theme().cover.tint == tint
        assert made() == taken, tint


# --- tint.css (Rulings 1804, 1805, 1821-1825) ----------------------------------------------------

from tests.test_card_style import rules  # noqa: E402

SITE_CSS = ROOT / "signups/static/signups/site.css"
SCREEN = "@media screen"
GUARD = "@supports (color: color-mix(in oklab, red, red))"
DEEP = "color-mix(in oklab, var(--accent) 65%, #000)"
PALE = "color-mix(in oklab, var(--second, var(--accent)) 25%, #fff)"
GREY = "grayscale(1) contrast(1.1)"
DARK_ROOTS = (':root:not([data-mode="light"])', ':root[data-mode="dark"]')
# On dark pages (Rulings 3703, 3703a, 3703b): an off-white ground with a hint of the club colour,
# the second colour when there is one, as the light ground (Ruling 3752b); the deep layer the club
# colour at 45 % in black, the whole cover dimmed to .7.
DARK_GROUND = "color-mix(in oklab, var(--second, var(--accent)) 10%, #cfccc6)"
DARK_DEEP = "color-mix(in oklab, var(--accent) 45%, #000)"
DIMMED = "brightness(var(--dim, .7))"


def tint_css():
    return TINT_CSS.read_text(encoding="utf-8")


def declared(*inner):
    """{selector: declarations} of the rules in exactly ``@media screen``, the guard and ``inner``."""
    found = {}
    for context, selector, declarations in rules(tint_css()):
        if context == (SCREEN, GUARD, *inner):
            found.setdefault(selector, []).extend(declarations)
    return found


def test_the_sheet_stays_within_its_cap_and_its_name():
    assert 0 < TINT_CSS.stat().st_size <= 1400  # Ruling 3703 raised it from 1000
    assert "cover.css" not in TINT_CSS.name  # tests assert that this name is absent from pages


def test_every_rule_is_on_screen_and_behind_the_guard():
    """Ruling 1804: without colour mixes the picture shows as taken; on paper it is hidden."""
    found = rules(tint_css())
    assert found and all(context[:2] == (SCREEN, GUARD) for context, _s, _d in found)
    css = re.sub(r"/\*.*?\*/", "", tint_css(), flags=re.S)
    assert "!important" not in css and "print" not in css
    assert "z-index" not in css  # the welcome card resting on the cover stays above it (Ruling 1822)
    assert "forced-colors: none" not in css  # Ruling 1824
    assert not re.search(r"\b(?:left|right)\b", css)


def test_the_wrapper_and_its_layer():
    screen = declared()
    assert screen[".cover-soft, .cover-duo"] == [("position", "relative"), ("isolation", "isolate")]
    assert screen[".cover-soft::after, .cover-duo::after"] == [
        ("content", '""'), ("position", "absolute"), ("inset", "0"), ("pointer-events", "none")]


def test_the_duotone():
    screen = declared()
    assert screen[".cover-duo"] == [("background", PALE)]  # over site.css's placeholder var(--border)
    # At site.css's dark rules' specificity (0,3,1), and after them, so the grey stays in dark
    # mode too, where the wrapper does the dimming (Ruling 1861; was 1850e).
    assert screen[":root .cover.cover-duo img"] == [("filter", GREY), ("mix-blend-mode", "multiply")]
    # Screen, not lighten: the shadows ramp from the deep colour up (Ruling 1823).
    assert screen[".cover-duo::after"] == [("background", DEEP), ("mix-blend-mode", "screen")]


def test_the_soft_tint():
    soft = dict(declared()[".cover-soft::after"])
    assert (soft["background"], soft["mix-blend-mode"]) == ("var(--accent)", "color")
    assert 0.3 <= float(soft["opacity"]) <= 0.4  # about a third
    assert ".cover-soft img" not in tint_css()  # site.css's dimming stays (Ruling 1805)


def test_site_css_dims_the_picture_as_the_spec_says():
    """Ruling 1821: the two rules tint.css repeats, specificity (0,3,1)."""
    css = SITE_CSS.read_text(encoding="utf-8")
    dark = css[css.index("@media screen and (prefers-color-scheme: dark) {"):]
    assert ':root:not([data-mode="light"]) .cover img { filter: brightness(.85); }' in dark[:dark.index("\n}\n")]
    screen = css[css.index("@media screen {"):]
    assert ':root[data-mode="dark"] .cover img { filter: brightness(.85); }' in screen[:screen.index("\n}\n")]


def test_the_duotone_on_dark_pages():
    """Rulings 3703, 3703a, 3703b (amend 1861): on a dark page the ground is an off-white with a
    hint of the club colour, the deep layer the club colour at 45 % in black, and the wrapper is
    dimmed whole to .7, so the ground, the grey picture and the layer all are; in the same two
    media as site.css's rules. The dimming is read from --dim, which only forced colours set."""
    wrapper = [("background", DARK_GROUND), ("filter", DIMMED)]
    layer = [("background", DARK_DEEP)]
    screen = declared()
    assert screen[':root[data-mode="dark"] .cover-duo'] == wrapper
    assert screen[':root[data-mode="dark"] .cover-duo::after'] == layer
    assert declared("@media (prefers-color-scheme: dark)") == {
        ':root:not([data-mode="light"]) .cover-duo': wrapper,
        ':root:not([data-mode="light"]) .cover-duo::after': layer,
    }
    css = tint_css()
    assert "--grey" not in css and "brightness(.85)" not in css
    assert css.count(DARK_GROUND) == css.count(DARK_DEEP) == css.count(DIMMED) == 2


def test_the_dark_ground_keeps_the_second_colour():
    """Ruling 3752b: the dark ground mixes the colour the light ground mixes, the second colour
    when there is one, else the club colour; the deep layer stays the club colour's, as in light."""
    colour_of = re.compile(r"color-mix\(in oklab, (.*) \d+%, #\w+\)")
    light, dark = colour_of.fullmatch(PALE).group(1), colour_of.fullmatch(DARK_GROUND).group(1)
    assert light == dark == "var(--second, var(--accent))"
    assert colour_of.fullmatch(DEEP).group(1) == colour_of.fullmatch(DARK_DEEP).group(1) == "var(--accent)"
    css = tint_css()
    assert css.count("var(--second, var(--accent))") == 3 and css.count("--second") == 3


from tests.test_notice_band_dark import in_chromium, needs_chromium, site  # noqa: E402

# The duo's ground, and the dark ground of each colour the page has, drawn by the same browser.
GROUND = r"""() => {
  const root = getComputedStyle(document.documentElement);
  const drawn = (name) => {
    const colour = root.getPropertyValue(name).trim();
    if (!colour) return null;
    const probe = document.body.appendChild(document.createElement("div"));
    probe.style.background = `color-mix(in oklab, ${colour} 10%, #cfccc6)`;
    const found = getComputedStyle(probe).backgroundColor;
    probe.remove();
    return found;
  };
  return { ground: getComputedStyle(document.querySelector(".cover-duo")).backgroundColor,
           second: drawn("--second"), accent: drawn("--accent") };
}"""


@needs_chromium
def test_in_chromium_the_dark_ground_mixes_the_second_colour(client):
    """Ruling 3752b, measured: on a dark page, a dark device's and «always dark» on a light one,
    the ground is the second colour at 10 % in the off-white; without one, the club colour's."""
    sites, visits = {}, []
    for second in ("#d52b1e", ""):
        for dark_mode, scheme in (("auto", "dark"), ("on", "light")):
            with_cover(cover_tint="duo", accent="#1f4e8c", second_colour=second, dark_mode=dark_mode)
            name = f"{second or 'one colour'}, {dark_mode}"
            sites[name] = site(client, ["/"])
            visits.append({"site": name, "url": "/", "width": 1280, "scheme": scheme, "measure": GROUND})
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        if visit["site"].startswith("#"):
            assert seen["ground"] == seen["second"] != seen["accent"], visit["site"]
        else:
            assert seen["second"] is None and seen["ground"] == seen["accent"], visit["site"]


def test_the_dark_rules_start_at_a_dark_root_and_follow_the_light_ones():
    """Ruling 3752f: every rule that starts at the root's mode is a duotone rule at a dark root,
    «always dark»'s (data-mode="dark") right behind the guard and the dark device's (not «always
    light») in its media query, so «always light» and a light device keep the light duotone; and
    the dark rules come after the light ones. (At (0,3,0) and (0,3,1) they outweigh the light
    rules' (0,1,0) and (0,1,1) in any order.)"""
    for context, selector, _declarations in rules(tint_css()):
        if selector.startswith(":root[data-mode") or selector.startswith(":root:not"):
            assert selector.startswith(DARK_ROOTS), selector
            assert ".cover-duo" in selector and (context[-1] == GUARD) == selector.startswith(DARK_ROOTS[1])
    css = tint_css()
    assert css.index(":root[data-mode=\"dark\"] .cover-duo {") > css.index(".cover-duo::after { background: " + DEEP)


def test_the_light_rules_are_as_before():
    """Light pages are as before (Ruling 3703): the rules outside the dark and forced media, but
    the two dark ones, are round 62's, in its order."""
    light = [(selector, declarations) for selector, declarations in declared().items()
             if not selector.startswith(DARK_ROOTS[1])]
    assert light == [
        (".cover-soft, .cover-duo", [("position", "relative"), ("isolation", "isolate")]),
        (".cover-soft::after, .cover-duo::after", [("content", '""'), ("position", "absolute"), ("inset", "0"),
                                                   ("pointer-events", "none")]),
        (".cover-soft::after", [("background", "var(--accent)"), ("mix-blend-mode", "color"), ("opacity", ".35")]),
        (".cover-duo", [("background", PALE)]),
        (":root .cover.cover-duo img", [("filter", GREY), ("mix-blend-mode", "multiply")]),
        (".cover-duo::after", [("background", DEEP), ("mix-blend-mode", "screen")]),
    ]


def test_forced_colours_show_the_picture_as_taken():
    """Ruling 1804: no layer, no grey and no blend; at the img rule's specificity and after it.
    In dark mode the wrapper's dimming stands for site.css's (Rulings 1850f, 1861): .85 as
    before, not the duotone's .7, through --dim (Ruling 3750f). The system colours replace the
    wrapper's background either way (Ruling 1850f), the dark ground too."""
    forced = declared("@media (forced-colors: active)")
    assert forced == {".cover::after": [("content", "none")],
                      ":root .cover.cover-duo img": [("filter", "none"), ("mix-blend-mode", "normal")],
                      ".cover-duo": [("--dim", ".85")]}
    assert re.findall(r"--dim\b", tint_css()) == ["--dim"] * 3  # set there only, read by the two dark rules
    css = tint_css()
    assert css.index("@media (forced-colors: active)") > css.index("@media (prefers-color-scheme: dark)")


# --- the editor's home previews draw it (Rulings 1803, 1807) -------------------------------------

def preview(client, url=PREVIEW_URL, **params):
    response = client.get(url, params, **EN)
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_the_home_previews_draw_the_chosen_tint(admin_client, style, mode):
    with_cover(welcome_text="Hello")  # saved as taken
    html = preview(admin_client, cover_style=style, mode=mode)
    assert cover_div(html, WRAPPER[style]) and "tint.css" not in html
    for tint in ("soft", "duo"):
        html = preview(admin_client, cover_style=style, cover_tint=tint, mode=mode)
        assert cover_div(html, WRAPPER[style] + TINT_CLASS[tint]) and SHEET in head(html), tint
        assert f'<html lang="en" data-mode="{mode}"' in html


def test_a_new_file_shows_in_the_chosen_tint(admin_client):
    """Ruling 1807, as 1440e: the placeholder for a file chosen but not saved gets the tint."""
    set_appearance(welcome_text="Hello")  # no saved cover: the first one
    div = cover_div(preview(admin_client, cover="new", cover_tint="duo"), "cover cover-duo")
    assert div and f'src="{BLANK}"' in div
    html = preview(admin_client, cover="new", cover_tint="soft", cover_style="beside")
    assert f'src="{BLANK}"' in cover_div(html, "cover cover-beside cover-soft") and SHEET in head(html)


def test_a_removed_cover_in_the_preview_links_nothing(admin_client):
    with_cover(cover_tint="duo", welcome_text="Hello")
    html = preview(admin_client, cover="none")
    assert "cover-duo" not in html and "tint.css" not in html


def test_the_email_preview_ignores_the_tint(admin_client):
    with_cover(cover_tint="none")
    plain = preview(admin_client, EMAIL_PREVIEW_URL)
    assert preview(admin_client, EMAIL_PREVIEW_URL, cover_tint="duo") == plain
    assert "tint" not in plain


# --- the editor's script (Ruling 1807, builder check 1827; plan task 3) --------------------------

from hashlib import sha256  # noqa: E402

SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
# Re-pinned by Ruling 2725: the welcome's style is sent the same way, one more name in the list;
# and by Ruling 4241 for the session pictures' colours.
COVERS = ('\n  const covers = ["cover_style", "cover_tint", "welcome_style", "session_tint"].map((name) => '
          'form.elements[name]).filter(Boolean); // not looks (Rulings 1402, 1802, 2702)\n')


def test_the_script_handles_the_cover_fields_as_one_list():
    script = SCRIPT.read_text(encoding="utf-8")
    assert COVERS in script  # filtered: a page without one of them still works (Ruling 1424)
    assert script.count('"cover_style"') == script.count('"cover_tint"') == 1
    assert script.count("cover_tint") == 1 and script.count("cover_style") == 1
    # Sent to the two page previews only, after the focus; the email preview has no cover.
    pages_only = script[script.index('if (!frame.hasAttribute("data-fit-height")) {\n      params.set("page"'):]
    pages_only = pages_only[:pages_only.index("\n    }\n")]
    assert ('\n      params.set("cover_focus", focus.value);\n'
            '      for (const field of covers) {\n'
            '        params.set(field.name, field.value);\n'
            '      }\n') in pages_only
    # A choice reloads the previews at once, like the focus and how the picture sits did.
    assert ('\n  month.addEventListener("change", reloadPreviews);\n'
            '  for (const field of covers) {\n'
            '    field.addEventListener("change", reloadPreviews);\n'
            '  }\n') in script
    assert "const style =" not in script and "style?.addEventListener" not in script


def test_the_lines_other_rounds_pin_stay():
    script = SCRIPT.read_text(encoding="utf-8")
    assert ("const { club_name: clubName, welcome_text: welcome, notice_text: notice, cover_focus: focus, "
            "remove_cover: remove, cover_upload: coverUpload, logo_alone: alone } = form.elements;") in script
    assert 'for (const field of [focus, remove, alone]) {\n    field?.addEventListener("change", reloadPreviews);' in script
    assert "const month = form.elements.month_overview; // not a look (Ruling 900)" in script
    # Not a look: styles, earlier looks, ready-made styles and look codes leave it (Ruling 1802).
    assert ('const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", '
            '"text_size", "dark_mode"];') in script
    for other in ("look-mix.js", "look-code.js"):  # «Try a new look» does not draw it
        assert "cover" not in (ROOT / "theming/static/theming" / other).read_text(encoding="utf-8")


def test_the_script_within_its_new_cap():
    data = SCRIPT.read_bytes()
    assert len(data) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Ruling 1347 before)
