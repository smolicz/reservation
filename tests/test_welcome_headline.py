"""Round 71: a welcome that speaks up (Rulings 2701-2712; the builder check, 2721-2733, binds;
2750a- in §6)."""
import importlib
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import translation

from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "Style of the welcome text"
HELP = ("With “First line as a headline”, the first line of the welcome text is shown large, in the font "
        "for headings; the lines after it follow in the usual size. A short first line works best.")
CHOICES = [("plain", "Plain text"), ("headline", "First line as a headline")]
STYLES = ("plain", "headline")


# --- the field (Rulings 2701, 2702, 2728, 2729; plan task 1) -------------------------------------

def test_the_field_is_a_choice_of_two_that_starts_plain():
    field = Appearance._meta.get_field("welcome_style")
    assert field.get_internal_type() == "CharField" and field.max_length == 8
    assert field.default == "plain" == Appearance.WelcomeStyle.PLAIN
    assert Appearance.WelcomeStyle.HEADLINE == "headline"
    assert Appearance.WelcomeStyle.values == list(STYLES)
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert [(value, str(label)) for value, label in Appearance.WelcomeStyle.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().welcome_style == "plain"


def test_the_field_follows_the_cover_tint_in_the_model():
    """Ruling 2750a: with the other choices of how the home page shows the club's content."""
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("welcome_style") == names.index("cover_tint") + 1


def test_the_migration_adds_the_one_field_after_round_67():
    migration = importlib.import_module("theming.migrations.0028_welcome_style").Migration
    assert migration.dependencies == [("theming", "0027_background_paper")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "welcome_style")
    assert (operation.field.default, operation.field.max_length) == ("plain", 8)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_it_is_not_part_of_the_look():
    """Rulings 2702, 2729: like how the cover sits and its colours, it depends on the text."""
    assert "welcome_style" not in LOOK and len(LOOK) == 16  # round 84 added the buttons, round 88 the headings
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "welcome_style" not in [field.name for field in model._meta.get_fields()]


def test_the_look_scripts_do_not_name_it():
    for name in ("look-mix.js", "look-code.js"):  # «Try a new look» and the look code
        script = (ROOT / "theming/static/theming" / name).read_text(encoding="utf-8")
        assert "welcome" not in script, name


# --- the theme and the split (Rulings 2703, 2723; plan task 2) -----------------------------------

from django.utils import timezone  # noqa: E402

from tests.test_appearance_admin import set_appearance  # noqa: E402
from theming.theme import Theme, current_theme, preview_theme, theme_from, welcome_style_of  # noqa: E402

LONG = "x" * 91  # one more than the 90 a headline keeps its large size for (Ruling 2705)


def words(text, style="headline"):
    return theme_from(Appearance(welcome_text=text, welcome_style=style)).welcome_words


@pytest.mark.parametrize("stored, effective", [
    ("plain", "plain"), ("headline", "headline"),
    ("", "plain"), ("HEADLINE", "plain"), (" headline", "plain"), ("big", "plain"),  # written outside the form
])
def test_the_style_the_page_shows(stored, effective):
    assert welcome_style_of(Appearance(welcome_style=stored)) == effective
    assert theme_from(Appearance(welcome_style=stored, welcome_text="Hello")).welcome_style == effective


def test_the_theme_carries_it_plain_by_default():
    assert Theme.__dataclass_fields__["welcome_style"].default == "plain"
    assert theme_from(Appearance()).welcome_style == "plain"
    assert current_theme().welcome_style == "plain"
    set_appearance(welcome_style="headline")
    assert current_theme().welcome_style == "headline"


@pytest.mark.parametrize("text, expected", [
    ("Willkommen!", ("Willkommen!", "", False)),  # no break: all first line
    ("Willkommen!\nWir basteln jeden Mittwoch.", ("Willkommen!", "Wir basteln jeden Mittwoch.", False)),
    ("Willkommen!\r\nWir basteln jeden Mittwoch.", ("Willkommen!", "Wir basteln jeden Mittwoch.", False)),
    ("Willkommen!\rWir basteln.", ("Willkommen!", "Wir basteln.", False)),  # an old Mac's line end
    # The rest keeps its own breaks, a blank line included; both parts are stripped.
    ("  Hallo  \n\nZeile eins\nZeile zwei\n\nZeile vier  \n", ("Hallo", "Zeile eins\nZeile zwei\n\nZeile vier", False)),
    ("Hallo\r\nZeile eins\r\nZeile zwei", ("Hallo", "Zeile eins\nZeile zwei", False)),
    ("Hallo\n   \n", ("Hallo", "", False)),  # a rest of blanks is none
    ("x" * 90 + "\nrest", ("x" * 90, "rest", False)),
    (LONG + "\nrest", (LONG, "rest", True)),
    (LONG, (LONG, "", True)),
    (" " + "x" * 90 + " \nrest", ("x" * 90, "rest", False)),  # counted once stripped
])
def test_the_split(text, expected):
    assert words(text) == expected


@pytest.mark.parametrize("text", ["\nHallo", "   \nHallo", "\r\nHallo\nmehr", "", "   "])
def test_no_first_line_no_headline(text):
    """Ruling 2703: a text that starts with a blank line shows plain (the form strips it, so only
    a row written elsewhere); no text, nothing."""
    assert words(text) is None


@pytest.mark.parametrize("text", ["Willkommen!", "Willkommen!\nmehr", LONG])
def test_plain_or_unknown_never_splits(text):
    assert words(text, "plain") is None
    assert words(text, "big") is None


def test_a_planned_look_and_a_previewed_look_keep_the_saved_style():
    """Ruling 2702: not a look, so neither a plan nor a look code's preview sets it aside."""
    set_appearance(welcome_style="headline", welcome_text="Hallo\nmehr")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards" and theme.welcome_words == ("Hallo", "mehr", False)
    look = {name: getattr(Appearance.load(), name) for name in LOOK} | {"layout": "list"}
    assert preview_theme(look).welcome_style == "headline"


# --- the home page (Rulings 2704-2707, 2721, 2722, 2730-2732; plan task 3) ----------------------

import re  # noqa: E402
from datetime import timedelta  # noqa: E402
from unittest import mock  # noqa: E402

from django.template import engines  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups import views  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import PNG  # noqa: E402
from tests.test_card_style import rules  # noqa: E402
from tests.test_cover_tint import with_cover  # noqa: E402

HOME = ROOT / "signups/templates/signups/home.html"
WELCOME_CSS = ROOT / "signups/static/signups/welcome.css"
SHEET = f'<link rel="stylesheet" href="{static("signups/welcome.css")}">'
# What this round adds to home.html (Rulings 2721, 2722): the sheet before the tint's, and the
# headline around the welcome's paragraph, which stays as it was. The sheet loads with any
# welcome text since Ruling 2915 (it lets the logo stand above the text on a phone).
LINK = "{% if theme.welcome_text %}<link rel=\"stylesheet\" href=\"{% static 'signups/welcome.css' %}\">{% endif %}"
OPEN = ('{% with words=theme.welcome_words %}{% if words %}<div class="welcome-words"><p class="welcome-lead'
        '{% if words.2 %} long{% endif %}">{{ words.0 }}</p>{% if words.1 %}<p>{{ words.1|linebreaksbr }}</p>'
        "{% endif %}</div>{% else %}")
CLOSE = "{% endif %}{% endwith %}"
PLAIN = "<p>{{ theme.welcome_text|linebreaksbr }}</p>"
OLD_LINE = "  {% if theme.welcome_text %}<p>{{ theme.welcome_text|linebreaksbr }}</p>{% endif %}{% if theme.cover"
TINT_LINK = ('{% if theme.cover and theme.cover.tint != "none" %}'
             "<link rel=\"stylesheet\" href=\"{% static 'signups/tint.css' %}\">{% endif %}")
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
SHORT = "Willkommen beim Familienverein!"
TEXT = SHORT + "\nWir basteln, singen und spielen.\nJeden Mittwoch im Gemeinschaftsraum."
REST = "<p>Wir basteln, singen und spielen.<br>Jeden Mittwoch im Gemeinschaftsraum.</p>"


def home(client, path="/"):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def head(html):
    return html[:html.index("</head>")]


def welcome(html):
    match = re.search(r'<section class="card welcome[^"]*"[^>]*>.*?</section>', html, re.S)
    return match.group(0) if match else None


def without_this_round():
    """Today's home.html less this round's additions."""
    return HOME.read_text(encoding="utf-8").replace(LINK, "").replace(OPEN, "").replace(PLAIN + CLOSE, PLAIN)


def home_now_and_before(client, path="/"):
    before = {}
    real = views.render

    def spy(request, template_name, context=None, *args, **kwargs):
        before["html"] = engines["django"].from_string(without_this_round()).render(context, request)
        return real(request, template_name, context, *args, **kwargs)

    with mock.patch.object(views, "render", spy):
        now = home(client, path)
    return CSRF.sub("", now), CSRF.sub("", before["html"])


def test_home_html_has_the_additions_once_each():
    source = HOME.read_text(encoding="utf-8")
    assert source.count(LINK) == 1 and source.count(OPEN) == 1 and source.count(PLAIN + CLOSE) == 1
    assert source.count("welcome.css") == 1 and source.count("welcome_words") == 1
    # The plain paragraph keeps its place on its one line, nothing around it moved (Ruling 2721).
    assert "  {% if theme.welcome_text %}" + OPEN + PLAIN + CLOSE + "{% endif %}{% if theme.cover" in source
    assert OLD_LINE in without_this_round()
    # Before the tint's sheet, which ends the scripts block, after cover.css (Ruling 2722); round
    # 87's sheet for the session pictures sits between the two (Ruling 4223).
    scripts = source[source.index("{% block scripts %}"):]
    scripts = scripts[:scripts.index("{% endblock %}")]
    pictures = "{% if theme.picture_filters %}<link rel=\"stylesheet\" href=\"{% static 'signups/pic-colours.css' %}\">{% endif %}"
    assert scripts.endswith(LINK + pictures + TINT_LINK)
    assert scripts.index("signups/cover.css") < scripts.index(LINK)


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("fields", [
    {}, {"welcome_text": TEXT}, {"welcome_text": SHORT, "logo": PNG, "logo_type": "image/png"},
    {"welcome_text": TEXT, "cover": "band"}, {"welcome_text": TEXT, "cover": "tall"},
    {"welcome_text": TEXT, "cover": "beside", "cover_tint": "duo"},
    {"cover": "beside", "logo": PNG, "logo_type": "image/png"},
    {"welcome_text": TEXT, "notice_text": "Sommerpause", "header": "colour", "edge": "wave"},
])
@pytest.mark.parametrize("style", ["plain", "big"])
def test_plain_the_page_is_byte_for_byte_as_before(client, layout, fields, style):
    """Rulings 2704, 2732: with «Plain text» (or a value this version does not know) every
    addition renders empty."""
    fields = dict(fields)
    cover = fields.pop("cover", None)
    if cover:
        with_cover(cover_style=cover, layout=layout, welcome_style=style, **fields)
    else:
        set_appearance(layout=layout, welcome_style=style, **fields)
    make_session(title="Soon")
    now, before = home_now_and_before(client)
    # The sheet with any welcome text (Ruling 2915); nothing else of this round.
    assert (SHEET in head(now)) is bool(fields.get("welcome_text"))
    assert now.replace(SHEET, "") == before
    assert "welcome-words" not in now and "welcome-lead" not in now and now.count("welcome.css") <= 1


@pytest.mark.parametrize("fields", [
    {}, {"logo": PNG, "logo_type": "image/png"}, {"cover": "band"}, {"cover": "beside", "logo": PNG,
                                                                     "logo_type": "image/png"},
    {"welcome_text": "\nHallo\nmehr"}, {"welcome_text": "  \r\nHallo"},  # no first line: plain (Ruling 2703)
])
def test_a_headline_without_a_first_line_is_as_before(client, fields):
    fields = dict(fields)
    cover = fields.pop("cover", None)
    if cover:
        with_cover(cover_style=cover, welcome_style="headline", **fields)
    else:
        set_appearance(welcome_style="headline", **fields)
    now, before = home_now_and_before(client)
    assert (SHEET in head(now)) is bool(fields.get("welcome_text"))  # Ruling 2915
    assert now.replace(SHEET, "") == before
    assert "welcome-words" not in now


@pytest.mark.parametrize("logo", [False, True])
@pytest.mark.parametrize("cover", [None, "band", "tall", "beside"])
def test_the_headline_in_every_cover_style_and_none(client, cover, logo):
    """Rulings 2704, 2706: the words sit where the paragraph sat; the logo keeps its place, the
    cover is as before."""
    fields = {"welcome_text": TEXT, "welcome_style": "headline"}
    if logo:
        fields.update(logo=PNG, logo_type="image/png")
    if cover:
        with_cover(cover_style=cover, **fields)
    else:
        set_appearance(**fields)
    html = home(client)
    card = welcome(html)
    words = f'<div class="welcome-words"><p class="welcome-lead">{SHORT}</p>{REST}</div>'
    assert html.count(words) == 1 and words in card
    assert "<br>" not in card.split('<p class="welcome-lead">')[1].split("</p>")[0]
    assert ('<img src="/brand/logo?v=' in card.split(words)[0]) is logo  # the logo first, as before
    if cover == "beside":
        assert card.index(words) < card.index('<div class="cover cover-beside')  # the picture after
    classes = {None: "card welcome", "band": "card welcome welcome-over-cover",
               "tall": "card welcome welcome-over-cover", "beside": "card welcome welcome-beside"}
    assert card.startswith(f'<section class="{classes[cover]}">')
    assert SHEET in head(html) and html.count("welcome.css") == 1
    # The rest of the page is the plain page's: the same once the words are a paragraph again.
    now, before = home_now_and_before(client)
    assert now.replace(SHEET, "").replace(words, f"<p>{SHORT}<br>{REST[3:-4]}</p>") == before


def test_a_welcome_of_one_line_has_no_second_paragraph(client):
    set_appearance(welcome_text=SHORT, welcome_style="headline")
    assert f'<div class="welcome-words"><p class="welcome-lead">{SHORT}</p></div>' in welcome(home(client))


@pytest.mark.parametrize("length, long", [(90, False), (91, True)])
def test_a_long_first_line_is_marked(client, length, long):
    lead = ("Wort " * 20)[:length - 1] + "."
    set_appearance(welcome_text=lead + "\nmehr", welcome_style="headline")
    card = welcome(home(client))
    assert f'<p class="welcome-lead{" long" if long else ""}">{lead}</p><p>mehr</p>' in card


def test_html_in_the_text_is_escaped_in_both_parts(client):
    set_appearance(welcome_text='<b>Hallo</b> & "ihr"\n<script>alert(1)</script>\n<i>x</i>', welcome_style="headline")
    card = welcome(home(client))
    assert ('<p class="welcome-lead">&lt;b&gt;Hallo&lt;/b&gt; &amp; &quot;ihr&quot;</p>'
            "<p>&lt;script&gt;alert(1)&lt;/script&gt;<br>&lt;i&gt;x&lt;/i&gt;</p>") in card
    assert "<script>alert" not in card and "<b>" not in card


def test_the_first_line_is_no_heading(client):
    """Ruling 2704: the page's outline stays «Upcoming sessions» first."""
    set_appearance(welcome_text=TEXT, welcome_style="headline")
    html = home(client)
    assert not re.search(r"<h[1-6]", welcome(html))
    main = html[html.index("<main"):]
    assert re.search(r"<h([1-6])[^>]*>([^<]*)<", main).groups() == ("1", "Upcoming sessions")


def test_the_sheet_comes_before_the_tint_and_after_cover_css(client):
    with_cover(cover_style="tall", cover_tint="duo", layout="cards", month_overview=True, motion="fade",
               welcome_text=TEXT, welcome_style="headline", header="colour", edge="curve")
    make_session(title="Soon", spotlight=True)
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', head(home(client)))
    # status.css (Ruling 3521), then lines.css (Ruling 3605) right after site.css on every themed
    # page (Ruling 3653a).
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "cover", "welcome", "tint", "edge",
                      "motion"]
    set_appearance(cover_tint="none", cover_style="band")
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', head(home(client)))
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "welcome", "edge", "motion"]


def test_other_pages_never_show_it(client):
    """Ruling 2710: only the home page."""
    with_cover(cover_style="beside", welcome_text=TEXT, welcome_style="headline")
    session = make_session()
    signup = make_signup(session)
    for path in (reverse("session_detail", args=[session.public_id]), "/privacy/", "/my/",
                 reverse("manage", args=[signup.token])):
        html = home(client, path)
        assert "welcome-lead" not in html and "welcome.css" not in html, path


def test_the_page_description_is_the_whole_text_as_before(client):
    """The link previews' description reads the welcome text as it always did (Ruling 2710)."""
    set_appearance(welcome_text=TEXT)
    plain = re.search(r'<meta name="description" content="([^"]*)"', home(client)).group(1)
    set_appearance(welcome_style="headline")
    assert re.search(r'<meta name="description" content="([^"]*)"', home(client)).group(1) == plain


# --- welcome.css (Rulings 2705, 2707, 2721, 2730, 2731) ------------------------------------------

def welcome_css():
    return WELCOME_CSS.read_text(encoding="utf-8")


def declared(*context):
    found = {}
    for where, selector, declarations in rules(welcome_css()):
        if where == context:
            found.setdefault(selector, []).extend(declarations)
    return found


def test_the_sheet_stays_within_its_cap():
    assert 0 < WELCOME_CSS.stat().st_size <= 900  # 800 until Ruling 2915
    css = re.sub(r"/\*.*?\*/", "", welcome_css(), flags=re.S)
    assert "!important" not in css and "z-index" not in css and "forced-colors" not in css
    assert "color" not in css.replace("font", "")  # the palette's text colour, as before (Ruling 2707)


def test_the_headline_rules():
    assert declared() == {
        # The text takes at least 15rem, so on a phone the logo stands above it (Ruling 2915).
        ".welcome": [("flex-wrap", "wrap")],
        ".welcome > p, .welcome-words": [("flex", "1 1 15rem"), ("min-width", "0")],
        ".welcome-lead": [
            ("font-family", "var(--heading-font, var(--font))"), ("font-weight", "700"),
            ("font-size", "clamp(1.4rem, 1rem + 1.8vw, 2rem)"), ("line-height", "1.2"),
            ("letter-spacing", "-.01em"), ("text-wrap", "balance")],  # long words: the body's (Ruling 2750e)
        ".welcome-lead.long": [("font-size", "clamp(1.15rem, 1rem + .6vw, 1.35rem)"), ("line-height", "1.3")],
        # (0,2,1): above site.css's .welcome p { margin: 0 } at (0,1,1) (Ruling 2721).
        ".welcome .welcome-lead + p": [("margin-top", ".5rem")],
    }


def test_beside_the_words_take_the_paragraphs_place_and_size_to_their_column():
    """Ruling 2721: cover.css's .welcome-beside > p does not match the div. Ruling 2750d: beside
    the picture the lead is sized by its column, half the card: about sixteen letters a line,
    never more than elsewhere; a browser without container units keeps the general size."""
    assert declared("@media screen and (min-width: 48rem)") == {
        ".welcome-beside > .welcome-words": [("grid-area", "3 / 1"), ("container-type", "inline-size")],
        ".welcome-beside .welcome-lead": [("font-size", "clamp(1.4rem, 10cqi, 2rem)")],  # Ruling 2761: two lines in each font
        # (0,2,0) after both: the long lead keeps its calmer size beside the picture too.
        ".welcome-beside .long": [("font-size", "clamp(1.15rem, 7.5cqi, 1.35rem)")],
    }
    cover = (ROOT / "signups/static/signups/cover.css").read_text(encoding="utf-8")
    assert ".welcome-beside > p { grid-area: 3 / 1; }" in cover
    assert "@media screen and (min-width: 48rem) {" in cover  # the grid's own condition


def test_long_words_break_as_in_the_body():
    """Ruling 2750e: the lead inherits the body's overflow-wrap and hyphens."""
    site = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    body = site[site.index("body {"):]
    assert "overflow-wrap: break-word; -webkit-hyphens: auto; hyphens: auto;" in body[:body.index("}")]
    assert "overflow-wrap" not in welcome_css() and "hyphens" not in welcome_css()


def test_on_paper_14_and_12_points():
    assert declared("@media print") == {".welcome-lead": [("font-size", "14pt")],
                                        ".welcome-lead.long": [("font-size", "12pt")]}


def lead_px(width, long=False):
    """The lead's size in px at a window ``width`` (16 px to the rem)."""
    low, mid, high = (1.15, 0.6, 1.35) if long else (1.4, 1.8, 2.0)
    return min(max(low * 16, 16 + mid * width / 100), high * 16)


@pytest.mark.parametrize("width", [320, 390, 768, 1024, 1280, 1920])
def test_the_lead_stays_below_the_h1(width):
    """Ruling 2731: site.css's h1 is clamp(1.6rem, 5vw, 2.1rem)."""
    h1 = min(max(1.6 * 16, 5 * width / 100), 2.1 * 16)
    assert lead_px(width) < h1 and lead_px(width, long=True) < lead_px(width)
    site = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    assert "h1 { font-size: clamp(1.6rem, 5vw, 2.1rem);" in site


# --- the editor (Rulings 2708, 2724, 2725, 2727; plan task 4) ------------------------------------

from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from django import forms  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, form_data, staff_client  # noqa: E402
from theming.admin import _CHOICES, preview_appearance  # noqa: E402
from theming.forms import OPTIONAL_FIELDS, AppearanceForm  # noqa: E402
from theming.look_code import look_code  # noqa: E402

PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
DEFAULT_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"  # look3/: Ruling 3926; look4/: Ruling 4338


def stored() -> Appearance:
    return Appearance.objects.get(pk=1)


def test_the_form_declares_it_like_the_covers_choices():
    """Ruling 2724: a select, and empty means unchanged, so a post without it keeps the style."""
    field = AppearanceForm.declared_fields["welcome_style"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False
    assert list(field.choices) == list(Appearance.WelcomeStyle.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "welcome_style" not in AppearanceForm.Meta.fields and "welcome_style" not in OPTIONAL_FIELDS
    assert AppearanceForm(instance=set_appearance(welcome_style="headline"))["welcome_style"].initial == "headline"


@pytest.mark.parametrize("style", STYLES)
def test_the_editor_saves_the_style(admin_client, style):
    set_appearance(welcome_style="headline" if style == "plain" else "plain", welcome_text=TEXT)
    assert admin_client.post(CHANGE_URL, form_data(welcome_text=TEXT, welcome_style=style)).status_code == 302
    assert stored().welcome_style == style


def test_a_post_without_the_style_keeps_the_stored_one(admin_client):
    set_appearance(welcome_style="headline")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    assert (stored().club_name, stored().welcome_style) == ("Renamed", "headline")
    assert admin_client.post(CHANGE_URL, form_data(welcome_style="")).status_code == 302
    assert stored().welcome_style == "headline"


def test_an_unknown_style_is_refused_and_changes_nothing(admin_client):
    set_appearance(welcome_style="headline")
    response = admin_client.post(CHANGE_URL, form_data(welcome_style="huge", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. huge is not one of the available choices." in response.content.decode()
    assert (stored().welcome_style, stored().club_name) == ("headline", "")


def test_a_new_style_records_no_earlier_look_and_no_look_carries_it(admin_client):
    """Ruling 2702: not a change of look; a style saved with it, a pasted code and the look code
    leave it alone."""
    set_appearance(welcome_text=TEXT)
    assert admin_client.post(CHANGE_URL, form_data(welcome_style="headline", welcome_text=TEXT)).status_code == 302
    assert not EarlierLook.objects.exists()
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    assert admin_client.post(CHANGE_URL, form_data(save_style_as="Sommer", welcome_text=TEXT)).status_code == 302
    assert not hasattr(SavedStyle.objects.get(), "welcome_style")
    other = "look2/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on/wave"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=other, welcome_text=TEXT)).status_code == 302
    assert (stored().layout, stored().welcome_style) == ("cards", "headline")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-welcome_style" not in html


# --- in «Your club», right after the welcome text (Ruling 2727) ----------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


def test_the_editor_shows_it_right_after_the_welcome_text(admin_client):
    set_appearance(welcome_style="headline")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("welcome_text") + 1] == "welcome_style"
    assert found[found.index("welcome_style") + 1] == "notice_text"  # the next section's first
    select = re.search(r'<select name="welcome_style"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_welcome_style"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("plain", "", "Plain text"), ("headline", " selected", "First line as a headline")]
    assert re.search(r'<label[^>]*for="id_welcome_style"[^>]*>Style of the welcome text:</label>', html)
    assert '<div class="help" id="id_welcome_style_helptext">' in html
    assert HELP.replace("“", "&ldquo;") in html or HELP in html


def test_a_viewer_sees_the_style_read_only(client):
    set_appearance(welcome_style="headline", welcome_text=TEXT)
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="welcome_style"' not in html
    row = html[html.index("field-welcome_style"):]
    row = row[:row.index('<div class="form-row')] if '<div class="form-row' in row else row
    assert "Style of the welcome text" in row and "First line as a headline" in row


# --- the editor's previews (Rulings 2708, 2725, 2726) --------------------------------------------

def test_the_preview_checks_it_against_the_two_values():
    assert _CHOICES["welcome_style"] == ["plain", "headline"]


def test_the_preview_follows_a_valid_parameter_and_keeps_the_saved_style_otherwise():
    assert preview_appearance({}).welcome_style == "plain"
    set_appearance(welcome_style="headline")
    assert preview_appearance({}).welcome_style == "headline"  # the saved style
    for style in STYLES:
        assert preview_appearance({"welcome_style": style}).welcome_style == style
    for odd in ("", "huge", "HEADLINE", "headline "):
        assert preview_appearance({"welcome_style": odd}).welcome_style == "headline", odd
    assert stored().welcome_style == "headline"  # nothing saved


def preview(client, url=PREVIEW_URL, **params):
    response = client.get(url, params, **EN)
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_the_home_preview_shows_the_chosen_style(admin_client, mode):
    set_appearance(welcome_text=TEXT)  # saved plain
    words = f'<div class="welcome-words"><p class="welcome-lead">{SHORT}</p>{REST}</div>'
    html = preview(admin_client, mode=mode)
    assert words not in html and SHEET in head(html)  # the sheet with any text (Ruling 2915)
    html = preview(admin_client, mode=mode, welcome_style="headline")
    assert words in welcome(html) and SHEET in head(html)
    assert 'data-pick="welcome" data-pick-label="Welcome text"' in welcome(html)  # round 65's mark stays
    # With the text as typed, before it is saved.
    html = preview(admin_client, mode=mode, welcome_style="headline", welcome_text="Hallo!\nmehr")
    assert '<p class="welcome-lead">Hallo!</p><p>mehr</p>' in html
    set_appearance(welcome_style="headline")
    assert words in preview(admin_client, mode=mode)  # the saved style without the parameter
    assert words in preview(admin_client, mode=mode, welcome_style="huge")  # a bad value: the saved one
    assert words not in preview(admin_client, mode=mode, welcome_style="plain")


@pytest.mark.parametrize("cover", ["band", "tall", "beside"])
def test_the_preview_shows_it_in_every_cover_style(admin_client, cover):
    with_cover(welcome_text=TEXT)
    html = preview(admin_client, cover_style=cover, welcome_style="headline")
    assert f'<p class="welcome-lead">{SHORT}</p>' in welcome(html) and SHEET in head(html)


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("style", STYLES)
def test_the_previews_open_with_the_saved_style(admin_client, style):
    set_appearance(welcome_style=style, welcome_text=TEXT)
    pages, email = preview_sources(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert all(query["welcome_style"] == [style] for query in pages)
    assert "welcome_style" not in email  # the email has no welcome text


def test_after_a_failed_save_the_previews_open_with_the_typed_style(admin_client):
    set_appearance(welcome_text=TEXT)
    response = admin_client.post(CHANGE_URL, form_data(welcome_style="headline", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["welcome_style"] == ["headline"] for query in pages)
    assert stored().welcome_style == "plain"


def test_the_phone_preview_link_shows_the_saved_style():
    """Ruling 2726: the link carries the look alone; preview_theme keeps the saved text and style."""
    set_appearance(welcome_style="headline", welcome_text=TEXT)
    look = {name: getattr(stored(), name) for name in LOOK}
    assert preview_theme(look).welcome_words == (SHORT, REST[3:-4].replace("<br>", "\n"), False)


# --- the editor's script (Ruling 2725) -----------------------------------------------------------

LIST = ('\n  const covers = ["cover_style", "cover_tint", "welcome_style", "session_tint"].map((name) => '
        "form.elements[name]).filter(Boolean); // not looks (Rulings 1402, 1802, 2702)\n")  # Ruling 4241


def test_the_script_sends_the_style_with_the_covers_choices():
    """One more name in the list of fields that are not looks: sent to the two page previews,
    which reload at once on a change; the email preview takes none of them."""
    script = SCRIPT.read_text(encoding="utf-8")
    assert LIST in script
    assert script.count("welcome_style") == 1
    pages_only = script[script.index('if (!frame.hasAttribute("data-fit-height")) {\n      params.set("page"'):]
    pages_only = pages_only[:pages_only.index("\n    }\n")]
    assert "      for (const field of covers) {\n        params.set(field.name, field.value);\n      }\n" in pages_only
    assert '\n  for (const field of covers) {\n    field.addEventListener("change", reloadPreviews);\n  }\n' in script
