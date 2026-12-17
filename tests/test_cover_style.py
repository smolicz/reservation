"""Round 58: a cover that fits (Rulings 1401-1412, 1421-1438; §5 binds; 1440a-)."""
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
from tests.test_appearance_admin import CHANGE_URL, PNG, form_data, set_appearance, staff_client
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.look_code import look_code
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Cover, current_theme, preview_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "How the picture sits"
HELP = "On a phone, “Beside the welcome text” puts the picture above the text."
CHOICES = [("band", "Band across the page"), ("tall", "Large picture"), ("beside", "Beside the welcome text")]
# Re-pinned by Ruling 1726 (round 61): look2/, the edge last; by Ruling 3926 (round 84): look3/, the buttons last;
# by Ruling 4338 (round 88): look4/, the headings' style last.
DEFAULT_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"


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


# --- the field (Rulings 1401, 1421; plan task 1) ------------------------------------------------

def test_the_field_is_a_choice_of_three_that_starts_as_the_band():
    field = Appearance._meta.get_field("cover_style")
    assert field.get_internal_type() == "CharField" and field.max_length == 8
    assert field.default == "band" == Appearance.CoverStyle.BAND
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert [(value, str(label)) for value, label in Appearance.CoverStyle.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().cover_style == "band"


def test_the_field_follows_the_focus_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("cover_style") == names.index("cover_focus") + 1


def test_the_migration_adds_the_one_field():
    migration = importlib.import_module("theming.migrations.0023_cover_style").Migration
    assert migration.dependencies == [("theming", "0022_month_overview")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "cover_style")
    assert (operation.field.default, operation.field.max_length) == ("band", 8)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form: a select saved like the focus (Ruling 1421) ---------------------------------------

def test_the_form_declares_it_like_the_focus():
    field = AppearanceForm.declared_fields["cover_style"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False  # empty means unchanged
    assert list(field.choices) == list(Appearance.CoverStyle.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "cover_style" not in AppearanceForm.Meta.fields
    assert "cover_style" not in OPTIONAL_FIELDS
    assert AppearanceForm(instance=with_cover(cover_style="tall"))["cover_style"].initial == "tall"


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_the_editor_saves_the_style(admin_client, style):
    with_cover(cover_style="tall" if style != "tall" else "band")
    before = bytes(stored().cover_large)
    assert admin_client.post(CHANGE_URL, form_data(cover_style=style)).status_code == 302
    after = stored()
    assert (after.cover_style, bytes(after.cover_large)) == (style, before)


def test_a_post_without_the_style_keeps_the_stored_one(admin_client):
    with_cover(cover_style="beside", cover_focus="top")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    after = stored()
    assert (after.club_name, after.cover_style, after.cover_focus) == ("Renamed", "beside", "top")
    assert admin_client.post(CHANGE_URL, form_data(cover_style="")).status_code == 302
    assert stored().cover_style == "beside"


def test_an_upload_with_a_style_uses_it_and_one_without_keeps_it(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload(), cover_style="tall")).status_code == 302
    assert (stored().cover_style, bool(stored().cover_width)) == ("tall", True)
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload())).status_code == 302
    assert stored().cover_style == "tall"


def test_a_style_is_kept_without_a_cover_and_after_removing_it(admin_client):
    """Ruling 1422: editors choose it with no cover yet; a stored style does nothing then."""
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(cover_style="beside")).status_code == 302
    assert stored().cover_style == "beside" and current_theme().cover is None
    with_cover()
    assert admin_client.post(CHANGE_URL, form_data(remove_cover="on")).status_code == 302
    assert (stored().cover_width, stored().cover_style) == (0, "beside")


def test_an_unknown_style_is_refused_and_changes_nothing(admin_client):
    with_cover(cover_style="tall")
    response = admin_client.post(CHANGE_URL, form_data(cover_style="sideways", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. sideways is not one of the available choices." in response.content.decode()
    assert (stored().cover_style, stored().club_name) == ("tall", "")


def test_a_new_style_keeps_the_sample_flag_and_records_no_earlier_look(admin_client):
    """Ruling 1440a: the style is how any cover sits, not a choice about this picture."""
    with_cover(cover_is_sample=True)
    assert admin_client.post(CHANGE_URL, form_data(cover_style="tall")).status_code == 302
    assert (stored().cover_style, stored().cover_is_sample) == ("tall", True)
    assert not EarlierLook.objects.exists()  # not a change of look


# --- shown like the focus (Ruling 1422) ----------------------------------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


@pytest.mark.parametrize("cover", [False, True])
def test_the_editor_shows_it_right_after_the_focus(admin_client, cover):
    if cover:
        with_cover(cover_style="beside")
    else:
        set_appearance(cover_style="beside")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("cover_focus") + 1] == "cover_style"
    select = re.search(r'<select name="cover_style"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_cover_style"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("band", "", "Band across the page"), ("tall", "", "Large picture"),
                       ("beside", " selected", "Beside the welcome text")]
    assert re.search(r'<label[^>]*for="id_cover_style"[^>]*>How the picture sits:</label>', html)
    assert '<div class="help" id="id_cover_style_helptext">' in html
    assert "On a phone, “Beside the welcome text” puts the picture above the text." in html


def test_a_viewer_sees_no_style_field(client):
    with_cover(cover_style="tall")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="cover_style"' not in html and "field-cover_style" not in html and LABEL not in html


# --- not in the look (Rulings 1402, 1434) --------------------------------------------------------

def test_it_is_not_part_of_the_look():
    assert "cover_style" not in LOOK
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "cover_style" not in [field.name for field in model._meta.get_fields()]


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_the_look_code_is_the_same_for_every_style(admin_client, style):
    with_cover(cover_style=style)
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<input type="text" class="look-code" value="([^"]+)"', html).group(1) == DEFAULT_CODE


def test_a_pasted_code_leaves_the_style_alone(admin_client):
    with_cover(cover_style="beside")
    other = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=other)).status_code == 302
    assert (stored().layout, stored().cover_style) == ("cards", "beside")


def test_a_saved_style_neither_carries_nor_changes_it(admin_client):
    with_cover(cover_style="tall")
    data = form_data(save_style_as="Summer", layout="cards")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "cover_style")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-cover_style" not in html
    assert stored().cover_style == "tall"


def test_a_planned_look_leaves_it_as_saved():
    with_cover(cover_style="beside", welcome_text="Hello")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards" and theme.cover.style == "beside"


def test_a_preview_of_a_look_leaves_it_as_saved():
    with_cover(cover_style="tall")
    look = {name: getattr(stored(), name) for name in LOOK} | {"layout": "cards"}
    assert preview_theme(look).cover.style == "tall"


# --- the theme carries the effective style (Rulings 1423, 1430) ----------------------------------

def test_the_cover_carries_the_style_after_the_focus():
    names = list(Cover.__dataclass_fields__)
    assert names[names.index("focus") + 1] == "style"
    assert Cover.__dataclass_fields__["style"].default == "band"
    # The positional call of the editor's preview keeps working.
    assert Cover("a", "b", 640, 240, 640, 240, "center").style == "band"


def theme_with(**fields):
    appearance = Appearance(cover_width=1600, cover_height=600, cover_small_width=640, cover_small_height=240)
    for name, value in fields.items():
        setattr(appearance, name, value)
    return theme_from(appearance)


@pytest.mark.parametrize("fields, effective", [
    ({}, "band"),
    ({"cover_style": "band", "welcome_text": "Hello"}, "band"),
    ({"cover_style": "tall", "welcome_text": "Hello"}, "tall"),
    ({"cover_style": "tall"}, "tall"),  # the tall picture alone (Ruling 1430)
    ({"cover_style": "beside", "welcome_text": "Hello"}, "beside"),
    ({"cover_style": "beside", "logo_type": "image/png"}, "beside"),  # a logo with a cover is a card
    ({"cover_style": "beside"}, "band"),  # no card: nothing to sit beside
    ({"cover_style": "beside", "logo_alone": True}, "band"),
    ({"cover_style": "sideways", "welcome_text": "Hello"}, "band"),  # a row written outside the form
    ({"cover_style": "", "welcome_text": "Hello"}, "band"),
])
def test_the_effective_style(fields, effective):
    assert theme_with(**fields).cover.style == effective


def test_no_cover_no_style():
    assert theme_from(Appearance(cover_style="tall", welcome_text="Hello")).cover is None


def test_the_saved_style_reaches_the_families_theme():
    with_cover(cover_style="tall")
    assert current_theme().cover.style == "tall"
    set_appearance(cover_style="beside", logo=PNG, logo_type="image/png")
    assert current_theme().cover.style == "beside"


# --- the home page (Rulings 1403, 1406, 1426-1429, 1431, 1432, 1436; plan task 2) -----------------

from datetime import timedelta  # noqa: E402
from hashlib import sha256  # noqa: E402
from pathlib import Path  # noqa: E402
from unittest import mock  # noqa: E402

from django.template import engines  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups import views  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_card_style import before_round_91, rules  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COVER_CSS = ROOT / "signups/static/signups/cover.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
HOME = ROOT / "signups/templates/signups/home.html"
SHEET = f'<link rel="stylesheet" href="{static("signups/cover.css")}">'
# What beside's picture is drawn at (Rulings 1432, 1440f, 1443): below 48rem the card's width;
# from 48rem a 16:9 photo in the 4/3 box, so 4/3 of half the 34rem card, or of half the 64rem
# column with picture cards.
BESIDE_SIZES = {"list": "(min-width: 48rem) 22rem, min(100vw - 2rem, 34rem)",
                "cards": "(min-width: 48rem) min(66.7vw - 2rem, 42rem), min(100vw - 2rem, 34rem)"}
# The large picture, cropped by its height on a phone, is drawn wider than the screen (Ruling 1443).
TALL_SIZES = "max(100vw, min(107vw, 60.5rem), 25rem)"
# home.html's three lines as round 57 left them: the band's page is rendered from them too.
OLD_COVER = (
    '{% block cover %}{% if theme.cover %}<div class="cover"><img src="{{ theme.cover.small_url }}"'
    '{% if theme.cover.width > theme.cover.small_width %} srcset="{{ theme.cover.small_url }} '
    '{{ theme.cover.small_width }}w, {{ theme.cover.large_url }} {{ theme.cover.width }}w"{% endif %} '
    'sizes="100vw" width="{{ theme.cover.width }}" height="{{ theme.cover.height }}" alt="" '
    'fetchpriority="high" decoding="async" style="object-position: {{ theme.cover.position }}"></div>'
    '{% endif %}{% endblock %}\n'
)
OLD_SCRIPTS = (
    '{% block scripts %}{% if theme.layout == "cards" %}<link rel="stylesheet" href="{% static '
    "'signups/cards.css' %}\">{% endif %}{% if spotlight %}<link rel=\"stylesheet\" href=\"{% static "
    "'signups/spotlight.css' %}\">{% endif %}{% if overview %}<link rel=\"stylesheet\" href=\"{% static "
    "'signups/month.css' %}\">{% endif %}{% endblock %}\n"
)
OLD_WELCOME = """\
<section class="card welcome{% if theme.cover %} welcome-over-cover{% endif %}">
  {% if theme.logo_url %}<img src="{{ theme.logo_url }}" alt="">{% endif %}
  {% if theme.welcome_text %}<p>{{ theme.welcome_text|linebreaksbr }}</p>{% endif %}
</section>
"""
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
# Linked with any welcome text since Ruling 2915: the one difference from those pages.
WELCOME_SHEET = f'<link rel="stylesheet" href="{static("signups/welcome.css")}">'


def home(client, path="/"):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def line_of(source, start):
    begin = source.index(start)
    return source[begin:source.index("\n", begin) + 1]


def old_home_source():
    """Today's home.html with the cover block, the sheets and the welcome card of round 57."""
    source = HOME.read_text(encoding="utf-8")
    source = source.replace(line_of(source, "{% block cover %}"), OLD_COVER)
    source = source.replace(line_of(source, "{% block scripts %}"), OLD_SCRIPTS)
    begin = source.index('<section class="card welcome')
    end = source.index("</section>\n", begin) + len("</section>\n")
    return source[:begin] + OLD_WELCOME + source[end:]


def home_now_and_before(client, path="/"):
    before = {}
    real = views.render

    def spy(request, template_name, context=None, *args, **kwargs):
        before["html"] = engines["django"].from_string(old_home_source()).render(context, request)
        return real(request, template_name, context, *args, **kwargs)

    with mock.patch.object(views, "render", spy):
        now = home(client, path)
    return CSRF.sub("", now), CSRF.sub("", before["html"])


def head(html):
    return html[:html.index("</head>")]


def cover_div(html, classes):
    match = re.search(r'<div class="%s"><img [^>]*></div>' % re.escape(classes), html)
    return match.group(0) if match else None


def welcome(html):
    match = re.search(r'<section class="card welcome[^"]*">.*?</section>', html, re.S)
    return match.group(0) if match else None


def assert_one_picture(img, sizes):
    """Ruling 1406: the same picture element in every style, only its sizes differ."""
    assert re.search(r'src="/brand/cover/small\.jpg\?v=\d+"', img)
    assert re.search(r'srcset="/brand/cover/small\.jpg\?v=\d+ 640w, /brand/cover/large\.jpg\?v=\d+ 1600w"', img)
    for attribute in (f'sizes="{sizes}"', 'width="1600"', 'height="600"', 'alt=""', 'fetchpriority="high"',
                      'decoding="async"', 'style="object-position: center bottom"'):
        assert attribute in img, attribute


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("fields", [
    {}, {"cover_style": "band"}, {"cover_style": "band", "welcome_text": "Hello"},
    {"cover_style": "beside"},  # beside with no card is the band (Ruling 1430)
    {"cover_style": "band", "logo": PNG, "logo_type": "image/png", "welcome_text": "Hello"},
])
def test_the_band_page_is_byte_identical(client, layout, fields):
    """Rulings 1403, 1429: the band is today's page, by the default and when chosen."""
    with_cover(layout=layout, cover_focus="bottom", **fields)
    make_session(title="Soon")
    now, before = home_now_and_before(client)
    assert before_round_91(now).replace(WELCOME_SHEET, "") == before  # Ruling 4631
    assert '<div class="cover"><img ' in now and 'sizes="100vw"' in now
    assert "cover-tall" not in now and "cover-beside" not in now and "welcome-beside" not in now
    assert "cover.css" not in now


def test_without_a_cover_a_stored_style_does_nothing(client):
    """Ruling 1422: the page is today's, whatever style is stored."""
    for style in ("tall", "beside"):
        set_appearance(cover_style=style, welcome_text="Hello")
        now, before = home_now_and_before(client)
        assert now.replace(WELCOME_SHEET, "") == before
        assert 'class="cover' not in now and "cover.css" not in now
        assert '<section class="card welcome">' in now


def test_the_tall_picture_before_main_with_the_card_on_its_edge(client):
    with_cover(cover_style="tall", cover_focus="bottom", welcome_text="Hello")
    html = home(client)
    div = cover_div(html, "cover cover-tall")
    assert div and html.index("</header>") < html.index(div) < html.index("<main")
    assert_one_picture(div, TALL_SIZES)
    assert '<section class="card welcome welcome-over-cover">' in html
    assert html.count("<img ") == 1


def test_the_tall_picture_follows_the_notice(client):
    """Ruling 1436: header, notice, cover, main."""
    with_cover(cover_style="tall", notice_text="Summer break")
    html = home(client)
    assert html.index('class="notice-band"') < html.index('<div class="cover cover-tall">') < html.index("<main")


def test_the_tall_picture_alone_without_a_card(client):
    with_cover(cover_style="tall")
    html = home(client)
    assert cover_div(html, "cover cover-tall") and welcome(html) is None
    assert SHEET in head(html)


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("logo, text", [(False, True), (True, False), (True, True)])
def test_beside_puts_the_picture_in_the_welcome_card(client, logo, text, layout):
    fields = {"cover_style": "beside", "cover_focus": "bottom", "layout": layout}
    if logo:
        fields.update(logo=PNG, logo_type="image/png")
    if text:
        fields["welcome_text"] = "Hello <all>\nand welcome"
    with_cover(**fields)
    html = home(client)
    main = html[html.index("<main"):]
    assert 'class="cover' not in html[:html.index("<main")]  # no band before main (Ruling 1427)
    card = welcome(main)
    assert card.startswith('<section class="card welcome welcome-beside">')
    assert "welcome-over-cover" not in html
    div = cover_div(card, "cover cover-beside")
    assert div and card.endswith(div + "\n</section>")  # after the logo and the text
    assert_one_picture(div, BESIDE_SIZES[layout])
    assert ('<img src="/brand/logo?v=' in card) is logo
    assert ("<p>Hello &lt;all&gt;<br>and welcome</p>" in card) is text
    assert card.index("<p>" if text else "/brand/logo") < card.index(div)
    assert SHEET in head(html)


def test_the_sheet_is_linked_last_and_only_when_needed(client):
    """Ruling 1431: after cards.css, spotlight.css and month.css; motion.css is its own block."""
    with_cover(cover_style="tall", layout="cards", month_overview=True, motion="fade", welcome_text="Hi")
    make_session(title="Soon", spotlight=True)
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    html = head(home(client))
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', html)
    # welcome.css with any welcome text since Ruling 2915.
    # status.css (Ruling 3521), then lines.css (Ruling 3605) right after site.css on every themed
    # page (Ruling 3653a).
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "cover", "welcome", "motion"]
    assert html.count(SHEET) == 1
    set_appearance(cover_style="band")
    assert "cover.css" not in home(client)


def test_other_pages_never_show_the_styles(client):
    """Ruling 1411: only the home page has a cover."""
    with_cover(cover_style="tall", welcome_text="Hello")
    session = make_session()
    signup = make_signup(session)
    for path in (reverse("session_detail", args=[session.public_id]), "/privacy/",
                 reverse("manage", args=[signup.token])):
        html = home(client, path)
        assert "cover-tall" not in html and "cover.css" not in html, path
    set_appearance(cover_style="beside")
    html = home(client, reverse("session_detail", args=[session.public_id]))
    assert "cover-beside" not in html and "welcome-beside" not in html and "cover.css" not in html


# --- cover.css (Rulings 1407, 1408, 1426, 1427, 1431) -------------------------------------------

def cover_css():
    return COVER_CSS.read_text(encoding="utf-8")


def declared(context_test):
    found = {}
    for context, selector, declarations in rules(cover_css()):
        if context_test(context):
            found.setdefault(selector, []).extend(declarations)
    return found


def test_the_sheet_stays_within_its_cap():
    # Ruling 2073: 1,500 before the filled picture; 1,700 with a plain welcome's 16 / 9 (Ruling 3608);
    # 104 bytes more for a large picture never shorter than the band (Ruling 4861c).
    assert 0 < COVER_CSS.stat().st_size <= 1804


def test_every_rule_is_on_screen_only():
    """Ruling 1431: print keeps site.css's rules (the picture hidden, the card in the flow)."""
    found = rules(cover_css())
    assert found and all(context and context[0].startswith("@media screen") for context, _s, _d in found)
    css = re.sub(r"/\*.*?\*/", "", cover_css(), flags=re.S)
    assert "print" not in css and "!important" not in css


def test_the_large_picture():
    screen = declared(lambda context: context == ("@media screen",))
    # Ruling 4831 (round 93): at most half the screen's height, so a session shows below it (70 % before);
    # Ruling 4861c: but never less of the picture than the band shows, on a short screen (the band's
    # height, and the 3rem more that the card covers on the large picture).
    assert screen[".cover-tall"] == [("height", "clamp(14rem, 60vw, 34rem)"),
                                     ("max-height", "max(50vh, min(30vw, 20rem) + 3rem)"),
                                     ("max-height", "max(50svh, min(30vw, 20rem) + 3rem)")]
    assert screen[".cover-tall + main .welcome-over-cover"] == [("margin-top", "-5rem")]


def test_beside_stacks_below_48rem_and_sits_beside_from_it():
    screen = declared(lambda context: context == ("@media screen",))
    wide = declared(lambda context: context == ("@media screen and (min-width: 48rem)",))
    assert ("aspect-ratio", "16 / 9") in screen[".welcome-beside .cover"]
    assert ("order", "-1") in screen[".welcome-beside .cover"]
    assert ("display", "grid") in wide[".welcome-beside"]
    # Its own width, over cards.css's (Ruling 1431).
    assert ("max-width", "none") in wide[".welcome-beside"]
    # No row gaps: site.css's .welcome gap of 1rem would add three around the empty rows
    # (Ruling 1440g). The picture is its column wide and, since Ruling 2070 (amending 1442's
    # "never stretched"), as high as the card, but no lower than 4 / 3 of its own width and no
    # higher than 4 / 5: past that it keeps its height at the top, and a longer text runs on
    # below its level. Its width is (100cqi + 1.25rem) / 2 with the bleed, the card being the
    # container (Ruling 2073).
    assert ("gap", "0 1.25rem") in wide[".welcome-beside"]
    assert ("grid-template", "1fr auto auto 1fr / 1fr 1fr") in wide[".welcome-beside"]
    assert ("container-type", "inline-size") in wide[".welcome-beside"]
    cover = wide[".welcome-beside .cover"]
    assert ("place-self", "stretch") in cover and ("place-self", "start stretch") not in cover
    # An explicit stretch ignores a ratio, and the narrow rule's 16 / 9 would leak (Ruling 2073).
    assert ("aspect-ratio", "auto") in cover and ("aspect-ratio", "4 / 3") not in cover
    assert ("min-height", "calc((100cqi + 1.25rem) * .375)") in cover  # 4 / 3
    # Beside a plain welcome (its <p> right in the card) from 16 / 9 (Ruling 3608).
    assert wide[".welcome-beside > p ~ .cover"] == [("min-height", "calc((100cqi + 1.25rem) * .28)")]
    assert ("max-height", "calc((100cqi + 1.25rem) * .625)") in cover  # 4 / 5
    # The photo out of the flow, so a portrait photo's own height never drives the row.
    assert ("position", "relative") in cover
    assert wide[".welcome-beside .cover img"] == [("position", "absolute"), ("inset", "0")]
    assert "/* Filled to the card's height, from 4 / 3 to at most 4 / 5 (Ruling 2070 amends 1442). */" in cover_css()
    # The picture on the inline-end side: logical margins only, so a right-to-left page mirrors it.
    css = cover_css()
    assert not re.search(r"\b(?:left|right)\b", css)


def test_the_cover_classes_keep_the_dark_dimming_and_the_print_rule():
    """Ruling 1428: every wrapper has the class cover, so site.css's .cover rules reach it."""
    css = SITE_CSS.read_text(encoding="utf-8")
    assert ':root[data-mode="dark"] .cover img { filter: brightness(.85); }' in css
    assert ".cover { display: none; }" in css.split("@media print", 1)[1]
    source = HOME.read_text(encoding="utf-8")
    assert source.count('<div class="cover') == 2
    # Round 62 appends the tint's class inside both (re-pinned by Ruling 1812).
    assert '<div class="cover{% if' in source and '<div class="cover cover-beside{% if theme.cover.tint' in source


def test_site_css_is_unchanged():
    """Ruling 1407: site.css has no room; the new rules are in cover.css."""
    assert SITE_CSS.stat().st_size == 20190
    assert sha256(SITE_CSS.read_bytes()).hexdigest() == (
        "11c36723a4a09893b771d7966b5ca8e92143ddca29d98fb892905089ce077633")


# --- the editor's preview (Rulings 1409, 1424, 1425, 1433; plan task 3) ---------------------------

from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from theming.admin import BLANK, preview_appearance  # noqa: E402

SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"


def test_the_preview_follows_a_valid_parameter_and_keeps_the_saved_style_otherwise():
    assert preview_appearance({}).cover_style == "band"
    with_cover(cover_style="tall")
    assert preview_appearance({}).cover_style == "tall"  # the saved style
    for style in ("band", "tall", "beside"):
        assert preview_appearance({"cover_style": style}).cover_style == style
    for odd in ("", "sideways", "TALL", "band "):
        assert preview_appearance({"cover_style": odd}).cover_style == "tall", odd
    assert stored().cover_style == "tall"  # nothing saved


def preview(client, **params):
    from tests.test_point_at_the_preview import unmarked  # round 65's marks are tested there
    response = client.get(PREVIEW_URL, params, **EN)
    assert response.status_code == 200
    return unmarked(response.content.decode())


def test_the_home_preview_shows_the_chosen_style(admin_client):
    with_cover(welcome_text="Hello")
    assert cover_div(preview(admin_client), "cover") and "cover.css" not in preview(admin_client)
    html = preview(admin_client, cover_style="tall")
    assert cover_div(html, "cover cover-tall") and SHEET in head(html)
    html = preview(admin_client, cover_style="beside")
    assert '<section class="card welcome welcome-beside">' in html and SHEET in head(html)
    assert cover_div(welcome(html), "cover cover-beside")
    # With the welcome text emptied in the form, beside has no card: the band (Ruling 1430).
    html = preview(admin_client, cover_style="beside", welcome_text="")
    assert cover_div(html, "cover") and "welcome" not in html.split("<main", 1)[1].split("</main>")[0]


def test_a_new_file_shows_in_the_chosen_style(admin_client):
    """Ruling 1440e: the picture chosen but not saved sits as the form says, as the saved one would."""
    set_appearance(welcome_text="Hello")  # no saved cover: the first one
    div = cover_div(preview(admin_client, cover="new", cover_style="tall"), "cover cover-tall")
    assert div and f'src="{BLANK}"' in div
    html = preview(admin_client, cover="new", cover_style="beside")
    assert f'src="{BLANK}"' in cover_div(welcome(html), "cover cover-beside")
    assert cover_div(preview(admin_client, cover="new", cover_style="beside", welcome_text=""), "cover")
    assert cover_div(preview(admin_client, cover="new"), "cover")


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_the_previews_open_with_the_saved_style(admin_client, style):
    with_cover(cover_style=style)
    pages, email = preview_sources(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert all(query["cover_style"] == [style] for query in pages)
    assert "cover_style" not in email  # the email preview does not change (Ruling 1409)


def test_after_a_failed_save_the_previews_open_with_the_typed_style(admin_client):
    with_cover()
    response = admin_client.post(CHANGE_URL, form_data(cover_style="tall", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["cover_style"] == ["tall"] for query in pages)
    assert stored().cover_style == "band"


def test_the_script_sends_the_style_and_follows_it_at_once():
    """Ruling 1424: sent to the page previews, followed at once, guarded for a page without the
    field. Re-pinned by Ruling 1807: one list of the cover's fields, with its colours."""
    script = SCRIPT.read_text(encoding="utf-8")
    assert ('\n  const covers = ["cover_style", "cover_tint", "welcome_style", "session_tint"].map((name) => '
            "form.elements[name]).filter(Boolean); // not looks (Rulings 1402, 1802, 2702)\n") in script  # re-pinned by Rulings 2725, 4241
    pages_only = script[script.index('if (!frame.hasAttribute("data-fit-height")) {\n      params.set("page"'):]
    pages_only = pages_only[:pages_only.index("\n    }\n")]
    assert ('\n      params.set("cover_focus", focus.value);\n'
            '      for (const field of covers) {\n        params.set(field.name, field.value);\n      }\n') in pages_only
    assert '\n  for (const field of covers) {\n    field.addEventListener("change", reloadPreviews);\n  }\n' in script
    assert script.count('"cover_style"') == 1 and script.count("cover_style") == 1
    # The pinned lines stay as they were (tests/test_logo_alone.py).
    assert ("const { club_name: clubName, welcome_text: welcome, notice_text: notice, cover_focus: focus, "
            "remove_cover: remove, cover_upload: coverUpload, logo_alone: alone } = form.elements;") in script
    assert 'for (const field of [focus, remove, alone]) {\n    field?.addEventListener("change", reloadPreviews);' in script
    # The look's list is unchanged: styles, earlier looks and ready-made styles leave the style alone.
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in script


def test_the_script_stays_within_its_new_cap():
    assert len(SCRIPT.read_bytes()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 1425 and 1347 before)
