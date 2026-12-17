"""Round 61: an edge for the header (Rulings 1701-1716; the builder check, 1721-1746, binds;
1750a- in §4)."""
import importlib
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import record_earlier_look
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.plans import make_plan
from theming.theme import Theme, current_theme, preview_theme, theme_from

LABEL = "Edge of the header"
HELP = "Seen with the header in the club colour."  # Ruling 1745: pinned, full stop included
# Round 85 (Ruling 4035): the shapes show with the second colour's header too; migration 0025 keeps HELP.
HELP_NOW = "Seen with the header in the club colour or the second colour."
CHOICES = [("straight", "Straight"), ("curve", "Curve"), ("slant", "Slant"), ("wave", "Wave")]
SHAPES = ("curve", "slant", "wave")
# The default look, fourteen values (Ruling 1708); fifteen with round 84's buttons (Ruling 3926), sixteen
# with round 88's headings (Ruling 4338).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


# --- the field (Rulings 1701, 1709, 1715, 1724; plan task 1) -----------------------------------

def test_the_field_is_a_choice_of_four_that_starts_straight():
    field = Appearance._meta.get_field("edge")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "straight" == Appearance.Edge.STRAIGHT
    assert Appearance.Edge.values == ["straight", "curve", "slant", "wave"]
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP_NOW)


def test_the_field_follows_the_pattern_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("edge") == names.index("pattern") + 1


def test_the_edge_is_the_fourteenth_value_of_a_look():
    assert len(LOOK) == 16 and LOOK[13] == "edge"  # round 84's buttons after it (Ruling 3926), then round 88's headings
    assert LOOK[:13] == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                         "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode")


def test_the_stored_looks_keep_it_without_choices():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("edge")
        assert (field.max_length, field.choices, field.default) == (10, None, "straight"), model


def test_the_form_has_it_right_after_dark_mode():
    """Ruling 1723: ten tests assert fields[:len(LOOK)] == LOOK."""
    fields = AppearanceForm.Meta.fields
    assert fields.index("edge") == fields.index("dark_mode") + 1
    assert fields.index("month_overview") == fields.index("edge") + 3  # round 84's buttons, round 88's headings between
    assert tuple(fields[:len(LOOK)]) == LOOK


def test_the_migration_adds_the_field_to_the_four_models():
    migration = importlib.import_module("theming.migrations.0025_edge").Migration
    assert migration.dependencies == [("theming", "0024_background_glow")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AddField", "appearance", "edge"), ("AddField", "earlierlook", "edge"),
        ("AddField", "plannedlook", "edge"), ("AddField", "savedstyle", "edge")]
    appearance = operations[0].field
    assert (appearance.default, appearance.max_length) == ("straight", 10)
    assert (appearance.verbose_name, appearance.help_text) == (LABEL, HELP)
    assert appearance.choices == CHOICES
    for operation in operations[1:]:
        assert (operation.field.default, operation.field.max_length, operation.field.choices) == (
            "straight", 10, None)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_read_as_straight():
    """Ruling 1709: the appearance, the earlier looks, the saved styles and the plans saved before
    this round have the straight edge."""
    old = migrate([("theming", "0024_background_glow")])
    try:
        today = timezone.localdate()
        old.get_model("theming", "Appearance").objects.create(pk=1, header="colour", pattern="dots")
        old.get_model("theming", "EarlierLook").objects.create(header="colour", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Winter", name_key="winter")
        old.get_model("theming", "PlannedLook").objects.create(name="Winter", starts_on=today, ends_on=today)
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    assert Appearance.objects.get().edge == "straight"
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert list(model.objects.values_list("edge", flat=True)) == ["straight"], model


# --- the effective edge (Rulings 1702, 1728) ---------------------------------------------------

def test_the_theme_is_straight_by_default():
    assert Theme.__dataclass_fields__["edge"].default == "straight"
    assert theme_from(Appearance()).edge == "straight"


@pytest.mark.parametrize("edge", ["straight", *SHAPES])
def test_the_light_header_is_always_straight(edge):
    assert theme_from(Appearance(header="light", edge=edge)).edge == "straight"


@pytest.mark.parametrize("edge", ["straight", *SHAPES])
def test_the_club_colour_header_wears_the_stored_edge(edge):
    assert theme_from(Appearance(header="colour", edge=edge)).edge == edge


@pytest.mark.parametrize("edge", ["zigzag", "", "WAVE", "curve "])
def test_an_unknown_value_is_straight(edge):
    assert theme_from(Appearance(header="colour", edge=edge)).edge == "straight"


def test_an_unknown_header_is_straight():
    assert theme_from(Appearance(header="dark", edge="wave")).edge == "straight"


@pytest.mark.django_db
def test_the_stored_value_is_kept_under_the_light_header():
    """Nothing normalises it: switching to the club colour later brings the choice back."""
    set_appearance(header="light", edge="wave")
    assert Appearance.objects.get().edge == "wave"
    assert current_theme().edge == "straight"
    set_appearance(header="colour")
    assert current_theme().edge == "wave"


@pytest.mark.django_db
def test_a_plan_and_a_preview_wear_their_own_edge():
    set_appearance(header="colour", edge="curve")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Wavy", starts_on=today, ends_on=today,
                               **{**DEFAULT, "header": "colour", "edge": "wave"})
    assert current_theme().edge == "wave"
    assert preview_theme({**DEFAULT, "header": "colour", "edge": "slant"}).edge == "slant"
    assert preview_theme({**DEFAULT, "edge": "slant"}).edge == "straight"  # light header


# --- the stored looks keep the stored value (Rulings 1702, 1709, 1737) --------------------------

@pytest.mark.django_db
def test_the_editor_saves_the_edge_and_a_style_keeps_it(admin_client):
    """Under the light header too: the stored value, not the effective one."""
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(edge="slant", save_style_as="Slanted"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().edge == "slant"
    assert SavedStyle.objects.get().edge == "slant"
    # The replaced look, with its straight edge, is an earlier look.
    assert list(EarlierLook.objects.values_list("edge", flat=True)) == ["straight"]


@pytest.mark.django_db
def test_the_editor_refuses_an_unknown_edge(admin_client):
    set_appearance(header="colour", edge="curve")
    response = admin_client.post(CHANGE_URL, form_data(header="colour", edge="zigzag"), **EN)
    assert response.status_code == 200
    assert "edge" in response.context["adminform"].form.errors
    assert Appearance.objects.get().edge == "curve"


@pytest.mark.django_db
def test_a_plan_copies_the_styles_edge():
    style = SavedStyle.objects.create(name="Waves", **{**DEFAULT, "header": "colour", "edge": "wave"})
    today = timezone.localdate()
    plan = make_plan(style, today, today + timedelta(days=2))
    assert PlannedLook.objects.get(pk=plan.pk).edge == "wave"


@pytest.mark.django_db
def test_an_earlier_look_keeps_the_stored_edge():
    record_earlier_look({**DEFAULT, "edge": "curve"}, {**DEFAULT, "edge": "wave"}, timezone.now())
    assert list(EarlierLook.objects.values_list("edge", flat=True)) == ["curve"]


@pytest.mark.django_db
def test_an_unknown_stored_edge_loads():
    """No choices on a stored look: a value a later version no longer offers still loads."""
    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "edge": "zigzag"})
    assert SavedStyle.objects.get(pk=style.pk).edge == "zigzag"


# --- the look code, version 2 (Rulings 1708, 1726, 1727) ---------------------------------------

from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, in this round's, in round 84's (Ruling 3926: look3/,
# the buttons after the edge) and in round 88's (Ruling 4338: look4/, the headings' style last).
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
LOOK3 = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
LOOK4 = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"
WAVY = {**DEFAULT, "header": "colour", "edge": "wave"}
WAVY_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/colour/none/list/standard/auto/wave/filled/standard"


def test_codes_are_written_with_the_edge_after_dark_mode():
    """Re-pinned by Ruling 3926: written as look3/, the buttons after the edge; by Ruling 4338:
    look4/, the headings' style after them."""
    assert look_code(DEFAULT) == LOOK4
    assert look_code(WAVY) == WAVY_CODE
    for edge in ("straight", *SHAPES):
        assert look_code({**DEFAULT, "edge": edge}).endswith(f"/auto/{edge}/filled/standard")


def test_the_stored_edge_is_written_not_the_effective_one():
    """Ruling 1702: a light header with a wave keeps its wave in the code."""
    assert look_code({**DEFAULT, "edge": "wave"}).endswith("/light/none/list/standard/auto/wave/filled/standard")


def test_an_unknown_edge_has_no_code():
    assert look_code({**DEFAULT, "edge": "zigzag"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, WAVY, {**DEFAULT, "edge": "slant"}])
def test_the_edge_round_trips(look):
    assert read_look_code(look_code(look)) == look


def test_a_look1_code_is_read_with_the_straight_edge():
    assert read_look_code(LOOK1) == DEFAULT
    assert read_look_code(f"«{LOOK1.upper()}».") == DEFAULT
    assert list(read_look_code(LOOK1)) == list(LOOK)
    other = LOOK1.replace("/light/", "/colour/")
    assert read_look_code(other) == {**DEFAULT, "header": "colour"}
    assert look_code(read_look_code(LOOK1)) == LOOK4  # written again as look4 (Rulings 3926, 4338)
    assert read_look_code(LOOK2) == DEFAULT  # round 61's own code, with filled buttons
    assert read_look_code(LOOK3) == DEFAULT  # round 84's, with standard headings


@pytest.mark.parametrize("text", [
    LOOK1 + "/straight",  # look1 with fourteen values
    LOOK1.rsplit("/", 1)[0],  # look1 with twelve
    LOOK2.rsplit("/", 1)[0],  # look2 with thirteen
    LOOK2 + "/wave",  # look2 with fifteen
    LOOK4.replace("look4/", "look5/"),  # a later version's (re-pinned by Rulings 3926, 4338)
    LOOK1.replace("look1/", "look5/"),
    LOOK2.replace("/straight", "/zigzag"),
    LOOK2.replace("/straight", "/"),
    LOOK2.replace("look2/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


@pytest.mark.django_db
def test_a_preview_link_made_before_still_opens_straight(client):
    """Ruling 1709: its signed code is look1/."""
    from theming.look_preview import COOKIE, make_token, read_token

    set_appearance(header="colour", edge="wave")
    token = make_token(LOOK1.replace("/light/", "/colour/"))[0]
    assert read_token(token).look == {**DEFAULT, "header": "colour"}
    client.cookies[COOKIE] = token
    html = client.get("/", **EN).content.decode()
    assert "look-preview-band" in html and "edge-wave" not in html and "edge.css" not in html


# --- the page: the class and the sheet (Rulings 1703, 1706, 1722, 1728, 1738; plan task 2) -----

import re  # noqa: E402
from pathlib import Path  # noqa: E402
from urllib.parse import urljoin  # noqa: E402
from xml.etree import ElementTree  # noqa: E402

from django.conf import settings as django_settings  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.contrib.staticfiles import finders  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.test import Client, override_settings  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import jpeg_bytes, make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import PREVIEW_URL  # noqa: E402
from tests.test_card_style import all_css, rules  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE_HTML = ROOT / "signups/templates/signups/base.html"
EDGE_CSS = ROOT / "signups/static/signups/edge.css"
TILES = ROOT / "theming/static/theming/edges"
SHEET = f'<link rel="stylesheet" href="{static("signups/edge.css")}">'
GUARD = "@supports ((mask-image: url(x)) or (-webkit-mask-image: url(x)))"
# base.html's two lines as round 60 left them: the straight edge's pages are rendered from them too.
# The header keeps the preview's marks that round 65 added (Ruling 2150h) and round 79's wide column
# (Ruling 3424), which are not the edge's.
OLD_HEAD = "  {% block scripts %}{% endblock %}{% block motion %}{% endblock %}\n"
OLD_HEADER = (
    "  <header class=\"site-header{% if theme.header == 'colour' %} site-header-colour{% endif %}"
    "{% if theme.pattern and theme.pattern != 'none' %} site-header-pattern-{{ theme.pattern }}{% endif %}\""
    " style=\"--col:64rem\"{% if preview_mode %} data-pick=\"header\" data-pick-label=\"{% translate 'Header' %}\" inert{% endif %}>\n"
)
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
STRAIGHT_LOOKS = [
    {"header": "light", "edge": "wave"},  # stored, not drawn (Ruling 1702)
    {"header": "light", "edge": "curve", "pattern": "dots"},
    {"header": "colour", "edge": "straight", "pattern": "waves"},
    {"header": "colour", "edge": "zigzag"},  # a value this version does not know
]


def line_of(source, start):
    begin = source.index(start)
    begin = source.rindex("\n", 0, begin) + 1
    return source[begin:source.index("\n", begin) + 1]


def old_base():
    """Templates whose signups/base.html is today's with the two lines of round 60."""
    source = BASE_HTML.read_text(encoding="utf-8")
    source = source.replace(line_of(source, "{% block scripts %}"), OLD_HEAD)
    source = source.replace(line_of(source, '<header class="site-header'), OLD_HEADER)
    engine = django_settings.TEMPLATES[0]
    loaders = [("django.template.loaders.locmem.Loader", {"signups/base.html": source}),
               "django.template.loaders.app_directories.Loader"]
    return override_settings(TEMPLATES=[{**engine, "APP_DIRS": False,
                                         "OPTIONS": {**engine["OPTIONS"], "loaders": loaders}}])


def get(client, url, status=200, **params):
    response = client.get(url, params, **EN)
    assert response.status_code == status, url
    return CSRF.sub("", response.content.decode())


def head(html):
    return html[:html.index("</head>")]


def header_tag(html):
    return re.search(r"<header [^>]*>", html).group(0)


def with_cover(**fields):
    from signups.pictures import process

    appearance = Appearance.objects.defer("logo", "cover_large", "cover_small").get_or_create(pk=1)[0]
    appearance.set_cover(process(jpeg_bytes((1600, 600))))
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    return appearance


@pytest.mark.django_db
@pytest.mark.parametrize("look", STRAIGHT_LOOKS)
def test_the_straight_edge_leaves_every_page_byte_for_byte(admin_client, look):
    """Rulings 1706, 1728: the families' pages, a 404, the editor's previews and the ended
    preview's page, as round 60's base.html renders them."""
    with_cover(cover_style="tall", notice_text="Sommerpause", welcome_text="Willkommen", **look)
    session = make_session(title="Basteln")
    signup = make_signup(session)
    urls = ["/", reverse("session_detail", args=[session.public_id]), "/privacy/", "/my/",
            reverse("manage", args=[signup.token]), "/nowhere/"]
    previews = [{"page": "home", "mode": "light", **look}, {"page": "session", "mode": "dark", **look}]
    now = [get(admin_client, url, 404 if url == "/nowhere/" else 200) for url in urls]
    now += [get(admin_client, PREVIEW_URL, **params) for params in previews]
    with old_base():
        before = [get(admin_client, url, 404 if url == "/nowhere/" else 200) for url in urls]
        before += [get(admin_client, PREVIEW_URL, **params) for params in previews]
    assert now == before
    for html in now:
        assert "edge" not in header_tag(html) and "edge.css" not in html


@pytest.mark.django_db
@pytest.mark.parametrize("edge", SHAPES)
def test_a_shape_with_the_club_colour_header_adds_the_class_and_the_sheet(client, edge):
    set_appearance(header="colour", edge=edge, pattern="dots")
    session = make_session()
    for url in ("/", reverse("session_detail", args=[session.public_id]), "/privacy/", "/my/"):
        html = get(client, url)
        assert header_tag(html) == (
            f'<header class="site-header site-header-colour site-header-pattern-dots edge-{edge}" style="--col:64rem">')
        assert html.count(SHEET) == 1 and SHEET in head(html)


@pytest.mark.django_db
@pytest.mark.parametrize("edge", SHAPES)
def test_the_notice_or_the_cover_follows_the_band_directly(client, edge):
    """Ruling 1762 (the review of round 61): edge.css draws them up with `.site-header +
    .notice-band` and `.site-header + .cover`, so on a page with a shape each must come right
    after the header, with nothing but white space between."""
    with_cover(header="colour", edge=edge, cover_style="band", notice_text="Sommerpause")
    assert re.search(r'</header>\s*<section class="notice-band"', get(client, "/"))
    for style, cover in (("band", '<div class="cover">'), ("tall", '<div class="cover cover-tall">')):
        with_cover(header="colour", edge=edge, cover_style=style, notice_text="")
        assert re.search(r"</header>\s*" + re.escape(cover), get(client, "/")), style


@pytest.mark.django_db
def test_the_sheet_comes_after_cover_css_and_before_motion_css(client):
    """Ruling 1706: between the two blocks, so after the page's own sheets."""
    with_cover(cover_style="tall", layout="cards", month_overview=True, motion="fade", welcome_text="Hi",
               header="colour", edge="wave")
    make_session(title="Soon", spotlight=True)
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', head(get(client, "/")))
    # welcome.css with any welcome text since Ruling 2915, in its place before the tint's.
    # status.css (Ruling 3521), then lines.css (Ruling 3605) right after site.css on every themed
    # page (Ruling 3653a).
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "cover", "welcome", "edge", "motion"]


@pytest.mark.django_db
def test_the_light_header_never_gets_them(client):
    for edge in SHAPES:
        set_appearance(header="light", edge=edge)
        html = get(client, "/")
        assert "edge-" not in header_tag(html) and "edge.css" not in html


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["home", "session"])
def test_the_editors_previews_show_the_edge(admin_client, page):
    """Ruling 1712: the previews read it through _CHOICES; an unknown value keeps the saved one."""
    set_appearance(header="colour", edge="curve")
    for params, edge in (({"edge": "wave"}, "wave"), ({"edge": "zigzag"}, "curve"), ({}, "curve"),
                         ({"edge": "wave", "header": "light"}, None)):
        html = get(admin_client, PREVIEW_URL, page=page, mode="light", **params)
        if edge:
            assert f" edge-{edge}\"" in header_tag(html) and SHEET in head(html), params
        else:
            assert "edge" not in header_tag(html) and "edge.css" not in html, params


@pytest.mark.django_db
def test_the_editor_opens_its_previews_with_the_edge(admin_client):
    set_appearance(header="colour", edge="slant")
    html = get(admin_client, CHANGE_URL)
    frames = re.findall(r'<iframe[^>]*src="([^"]+)"', html)
    assert len(frames) == 3 and all("edge=slant" in src for src in frames)


@pytest.mark.django_db
def test_a_previewed_look_on_a_phone_wears_its_edge(client):
    from theming.look_preview import COOKIE, make_token

    set_appearance()
    client.cookies[COOKIE] = make_token(WAVY_CODE)[0]
    html = get(client, "/")
    assert "look-preview-band" in html and " edge-wave\"" in header_tag(html) and SHEET in head(html)


@pytest.mark.django_db
def test_the_500_page_the_poster_and_the_programme_stay_straight(admin_client):
    """Ruling 1703: the 500 page links only site.css; the printable pages have no band."""
    page = (ROOT / "signups/templates/500.html").read_text(encoding="utf-8")
    assert "edge.css" not in page and "edge-" not in page.replace("--accent-edge", "")
    set_appearance(header="colour", edge="wave")
    session = make_session()
    for url in (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/"):
        html = get(admin_client, url)
        assert "edge.css" not in html and "edge-wave" not in html and "edges/" not in html


@pytest.mark.django_db
def test_emails_the_manifest_and_the_pictures_ignore_the_edge(client, settings):
    """Ruling 1703: the same bytes with and without it."""
    from signups import link_card, messages
    from signups.share_picture import share_picture_png
    from tests.test_email_html import DEFAULT_NOTE, fixed_signup

    settings.LANGUAGE_CODE = "en"
    session = make_session(title="Basteln")
    signup = fixed_signup()

    def made():
        theme = current_theme()
        return (messages.build_message(messages.CONFIRM, signup, note=DEFAULT_NOTE).html,
                client.get("/manifest.webmanifest").content,
                share_picture_png(session), link_card.draw(session, theme, None))

    set_appearance(header="colour", edge="straight")
    straight = made()
    # Not saved through the model: the same updated_at, so the same versions in the icons' URLs.
    Appearance.objects.filter(pk=1).update(edge="wave")
    cache.clear()
    assert current_theme().edge == "wave"
    assert made() == straight


@pytest.mark.parametrize("edge", SHAPES)
def test_the_edge_is_never_in_the_themes_css(edge):
    """Rulings 1703, 1734: css, page_css and css_for_mode (the poster's and the programme's)."""
    look = {"header": "colour", "pattern": "dots", "accent": "#a23b72"}
    assert all_css({**look, "edge": edge}) == all_css(look)


# --- edge.css (Rulings 1704-1707, 1713, 1729, 1730, 1746) ----------------------------------------

def edge_css():
    return EDGE_CSS.read_text(encoding="utf-8")


def declared(selector, inner=()):
    """The declarations of ``selector`` inside the two guards and then ``inner``."""
    found = [dict(declarations) for context, chosen, declarations in rules(edge_css())
             if chosen == selector and context[2:] == tuple(inner)]
    assert len(found) == 1, (selector, inner, found)
    return found[0]


def test_the_sheet_stays_within_its_cap():
    assert 0 < EDGE_CSS.stat().st_size <= 1600


def test_every_rule_is_on_screen_and_behind_the_mask_guard():
    """Rulings 1706, 1746: no padding and no shape on paper or without masks; no gate on
    forced-colors: none, which a browser without the feature would never match."""
    found = rules(edge_css())
    assert found
    for context, _selector, _declarations in found:
        assert context[:2] == ("@media screen", GUARD), context
    css = re.sub(r"/\*.*?\*/", "", edge_css(), flags=re.S)
    assert "forced-colors: none" not in css and "print" not in css and "!important" not in css
    assert "animation" not in css and "transition" not in css  # nothing moves (Ruling 1713)


def test_no_left_or_right():
    """Ruling 1730: only left to right, and the tiles sit at the foot, centred."""
    css = re.sub(r"/\*.*?\*/", "", edge_css(), flags=re.S)
    assert not re.search(r"\b(left|right)\b", css)


def test_the_depth_is_1rem_and_1_75rem_from_48rem():
    assert declared(":root") == {"--edge": "1rem"}
    assert declared(":root", ["@media (min-width: 48rem)"]) == {"--edge": "1.75rem"}


def test_the_band_grows_by_the_depth_drops_its_line_and_paints_on_top():
    """Rulings 1704, 1707, 1729: its text stays where it was."""
    band = declared(".site-header")
    assert band["padding-bottom"] == "calc(1rem + var(--edge))"
    assert band["border-bottom"] == "0"
    assert (band["position"], band["z-index"]) == ("relative", "1")


def test_what_follows_the_band_is_drawn_up_under_it():
    """Ruling 1704: the notice keeps its text in place, the cover its height; main is not drawn up."""
    notice = declared(".site-header + .notice-band")
    assert notice == {"margin-top": "calc(-1 * var(--edge))", "padding-top": "calc(.6rem + var(--edge))"}
    assert declared(".site-header + .cover") == {"margin-top": "calc(-1 * var(--edge))"}
    assert "main" not in edge_css() and ".welcome" not in edge_css()


MASK = "linear-gradient(#000 0 0) top / 100% calc(100% - var(--edge) + 1px) no-repeat"
FOOT = {
    "curve": 'url("../theming/edges/curve.svg") bottom / 100% var(--edge) no-repeat',
    "slant": 'url("../theming/edges/slant.svg") bottom / 100% var(--edge) no-repeat',
    "wave": 'url("../theming/edges/wave.svg") bottom / calc(4 * var(--edge)) var(--edge) repeat-x',
}


def test_the_band_is_a_two_layer_mask_prefixed_and_unprefixed():
    """Ruling 1707: solid over the top less the depth, with 1px of overlap against seams; then
    the shape's tile (Ruling 1750g: written once, each shape names its tile)."""
    band = declared(".site-header")
    assert band["-webkit-mask"] == band["mask"] == f"{MASK}, var(--edge-shape)"
    text = edge_css()
    assert text.index("-webkit-mask: ") < text.index(" mask: ")


@pytest.mark.parametrize("edge", SHAPES)
def test_each_shape_puts_its_tile_at_the_foot(edge):
    """The depth's height; the curve and the slant stretched across, the wave four depths wide."""
    assert declared(f".edge-{edge}") == {"--edge-shape": FOOT[edge]}


@pytest.mark.parametrize("edge", SHAPES)
def test_the_sheet_finds_each_tile_beside_the_static_files(edge):
    """Ruling 1739: static collection picks up theming/edges/."""
    [url] = re.findall(r'url\("([^"]+)"\)', FOOT[edge])
    assert finders.find(f"theming/edges/{edge}.svg")
    assert urljoin(static("signups/edge.css"), url) == static(f"theming/edges/{edge}.svg")


def test_forced_colours_take_the_mask_off_and_bring_the_line_back():
    """Ruling 1746 (and 1750h): a straight band, its thin line drawn again."""
    rule = declared(".site-header", ["@media (forced-colors: active)"])
    assert rule == {"-webkit-mask": "none", "mask": "none", "border-bottom": "1px solid"}


# --- the tiles (Rulings 1707, 1739) ------------------------------------------------------------

SVG = "{http://www.w3.org/2000/svg}"


def tile(edge):
    return ElementTree.parse(TILES / f"{edge}.svg").getroot()


def test_there_are_exactly_three_tiles():
    assert sorted(path.name for path in TILES.iterdir()) == ["curve.svg", "slant.svg", "wave.svg"]


@pytest.mark.parametrize("edge", SHAPES)
def test_a_tile_is_one_small_black_path(edge):
    text = (TILES / f"{edge}.svg").read_text(encoding="utf-8")
    assert len(text.encode()) <= 300
    assert "<!DOCTYPE" not in text and "<!ENTITY" not in text
    root = tile(edge)
    assert root.tag == SVG + "svg"
    [path] = list(root)
    assert path.tag == SVG + "path" and list(path) == []
    assert set(path.attrib) == {"d"} and root.get("fill") == "#000"
    for element in root.iter():
        for attribute in element.attrib:
            assert attribute.lower() not in {"style", "href", "src", "class", "opacity"}, attribute
            assert not attribute.lower().startswith("on"), attribute


# Ruling 1761 (the review of round 61): the shapes themselves, pinned. Each path runs along the
# top, then back along its lower edge: the curve's control point at x 50 and twice the depth,
# so the arc is deepest in the middle and meets the top at both ends; the slant at full depth
# on the right only; the wave leaves and meets the next tile at half depth, its crest at
# x 30 and its trough at x 10, so the tiles join without a seam.
PATHS = {"curve": "M0 0H100Q50 20 0 0Z", "slant": "M0 0H100V10Z", "wave": "M0 0H40V5Q30 -5 20 5T0 5Z"}


@pytest.mark.parametrize("edge", SHAPES)
def test_each_tile_draws_its_own_shape(edge):
    [path] = list(tile(edge))
    assert path.get("d") == PATHS[edge]


def test_the_curve_and_the_slant_stretch_and_the_wave_is_four_depths_wide():
    for edge in ("curve", "slant"):
        assert tile(edge).get("preserveAspectRatio") == "none"
    wave = tile("wave")
    width, height = int(wave.get("width")), int(wave.get("height"))
    assert width == 4 * height and wave.get("viewBox") == f"0 0 {width} {height}"
    assert wave.get("preserveAspectRatio") is None


@pytest.mark.parametrize("edge", SHAPES)
def test_whitenoise_serves_the_tiles_as_svg(settings, edge):
    settings.WHITENOISE_USE_FINDERS = True
    settings.WHITENOISE_AUTOREFRESH = True
    response = Client().get(static(f"theming/edges/{edge}.svg"))
    assert response.status_code == 200
    assert response["Content-Type"].startswith("image/svg+xml")
    assert b"".join(response.streaming_content) == (TILES / f"{edge}.svg").read_bytes()


# --- the editor: earlier looks, buttons and its script (Rulings 1711, 1712, 1725, 1732) ---------

from hashlib import sha256  # noqa: E402

from tests.test_earlier_looks import MODERN, labels, row_buttons  # noqa: E402
from tests.test_earlier_looks import page as editor_page  # noqa: E402
from tests.test_two_colour_styles import ALPINE  # noqa: E402
from theming.admin import _DIFFERENCES, _NOT_IN_A_STYLE  # noqa: E402

EDGE_LABELS = {"straight": "Straight edge", "curve": "Curved edge", "slant": "Slanted edge", "wave": "Wavy edge"}
EDITOR_JS = ROOT / "theming/static/theming/appearance-admin.js"


def test_the_earlier_look_labels_come_right_after_the_pattern():
    assert list(_DIFFERENCES) == ["background", "heading_style", "corners", "card_style", "buttons", "motion",
                                  "pattern", "edge", "layout", "text_size", "dark_mode"]  # Rulings 3931, 4342
    with translation.override("en"):
        assert {value: str(label) for value, label in _DIFFERENCES["edge"].items()} == EDGE_LABELS
    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    for label in EDGE_LABELS.values():
        assert f'pgettext_lazy("earlier look", "{label}")' in source


@pytest.mark.django_db
def test_a_row_that_differs_in_the_edge_says_so(admin_client):
    set_appearance(**{**MODERN, "edge": "wave"})
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "edge": "curve"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round", "edge": "wave"}, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Modern · Club-colour header · Soft corners · Curved edge",
                                    "Modern · Club-colour header · Round corners · Wavy edge"]
    first, second = row_buttons(editor_page(admin_client))
    assert 'data-edge="curve"' in first and 'data-edge="wave"' in second
    assert first.index("data-pattern=") < first.index("data-edge=")
    # Where no row differs in it, nothing is said.
    EarlierLook.objects.filter(edge="curve").delete()
    assert labels(admin_client) == ["Modern · Club-colour header · Round corners"]


@pytest.mark.django_db
def test_after_a_styles_name_the_edge_may_follow(admin_client):
    """Ruling 1711: the ready-made styles do not set it, so their names do not say it."""
    assert _NOT_IN_A_STYLE.index("edge") == _NOT_IN_A_STYLE.index("pattern") + 1
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**ALPINE, "edge": "slant"}, used_until=now)
    EarlierLook.objects.create(**ALPINE, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Alpine · Slanted edge", "Alpine · Straight edge"]


@pytest.mark.django_db
def test_an_unknown_edge_in_history_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "edge": "zigzag"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · zigzag"]


@pytest.mark.django_db
def test_the_ready_made_buttons_leave_the_edge_alone(admin_client):
    """Ruling 1711: only their own fields; a saved style's button carries the edge (1725)."""
    set_appearance(**MODERN)
    SavedStyle.objects.create(name="Wellen", **{**MODERN, "edge": "wave"})
    html = editor_page(admin_client)
    section = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    ready = section[:section.index('id="appearance-styles-heading"')]
    own = section[section.index('id="appearance-styles-heading"'):]
    assert ready.count('class="appearance-preset"') == 9 and "data-edge" not in ready
    assert 'data-edge="wave"' in own


def test_the_editor_script_sends_the_edge_with_the_look():
    data = EDITOR_JS.read_bytes()
    text = data.decode()
    assert ('const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", '
            '"text_size", "dark_mode"];') in text
    assert "// Ready-made styles set the heading font too and carry none of the other nine." in text
    assert len(data) == 17576 <= 17600  # re-pinned by Ruling 4370a; Ruling 4241 which raised the cap (Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before; 3052d and 3002 raised it before)
    assert sha256(data).hexdigest() == "9ef511ccd90c520fa5d8b73f19f310adaf542c9bc624c155f246f9817c000697"  # Ruling 4370a (4241 before)


def test_try_a_new_look_knows_the_edge():
    """Ruling 1710: in «Shapes and header», after the pattern; the script within its new cap."""
    script = ROOT / "theming/static/theming/look-mix.js"
    text = script.read_text(encoding="utf-8")
    assert 'shapes: ["corners", "card_style", "header", "pattern", "edge", "buttons"]' in text  # the buttons last (Ruling 3939)
    # Either coloured header gets an edge (round 85, Ruling 4025).
    assert 'half("edge", "straight", look.header != "light")' in text
    # Ruling 4051c raised the cap to 8400 for a kept second colour's header (round 85's review); Ruling 4025 to 8350
    # for the second colour's header (round 85); Ruling 3953b to 8250 for the
    # buttons' draw (round 84) on top of Rulings 3852a and 3852c's 8050 for twin swatches and pale creams (7800 by
    # Ruling 3804, 5500 before).
    assert script.stat().st_size <= 8400
