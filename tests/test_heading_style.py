"""Round 88: headings with character (Rulings 4301-4310; the builder check, 4321-4352, binds;
the main session's 4360-4366; 4370a- in §4; the review's 4371a- and 4372a- in §5)."""
import importlib
import re
from datetime import timedelta
from io import StringIO
from pathlib import Path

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

ROOT = Path(__file__).resolve().parent.parent
LABEL = "Headings"
HELP = "How page titles and session names look on the families' pages."  # Ruling 4348: pinned, full stop included
CHOICES = [("standard", "Standard"), ("large", "Large"), ("capitals", "Capitals")]
STYLES = ("large", "capitals")
# The default look, sixteen values (Ruling 4338).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


# --- the field (Rulings 4301, 4336, 4339, 4340, 4348; plan task 1) -----------------------------

def test_the_field_is_a_choice_of_three_that_starts_standard():
    field = Appearance._meta.get_field("heading_style")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "standard" == Appearance.HeadingStyle.STANDARD
    assert Appearance.HeadingStyle.values == ["standard", "large", "capitals"]
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)


def test_the_words_have_the_rulings_msgids():
    """Ruling 4348: «Standard» is the existing msgid; «Large» and «Capitals» are new, each with a
    Translators comment; the label is round 86's «Headings»."""
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class HeadingStyle"):source.index("class Layout")]
    assert 'STANDARD = "standard", _("Standard")' in block
    assert 'LARGE = "large", _("Large")' in block
    assert 'CAPITALS = "capitals", _("Capitals")' in block
    assert "# Translators: a style for the headings: larger and heavier." in block
    assert "# Translators: a style for the headings: capital letters." in block
    assert 'f"' not in block and "f'" not in block  # gettext in an f-string is lost to makemessages
    field = source[source.index("    heading_style = models.CharField("):]
    field = field[:field.index("\n    )\n")]
    assert '_("Headings")' in field and f'_("{HELP}")' in field
    lines = field.split("\n")
    for msgid in ('_("Headings")', f'_("{HELP}")'):  # each with its own comment right above it
        at = next(number for number, line in enumerate(lines) if msgid in line)
        assert lines[at - 1].strip().startswith("# Translators:"), msgid


def test_the_field_follows_the_buttons_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("heading_style") == names.index("buttons") + 1


def test_the_heading_style_is_the_sixteenth_value_of_a_look():
    assert len(LOOK) == 16 and LOOK[-1] == "heading_style"
    assert LOOK[:15] == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                         "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode",
                         "edge", "buttons")


def test_the_stored_looks_keep_it_without_choices():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("heading_style")
        assert (field.max_length, field.choices, field.default) == (10, None, "standard"), model


def test_the_form_has_it_right_after_the_buttons():
    fields = AppearanceForm.Meta.fields
    assert fields.index("heading_style") == fields.index("buttons") + 1
    assert fields.index("month_overview") == fields.index("heading_style") + 1
    assert tuple(fields[:len(LOOK)]) == LOOK


def test_the_migration_adds_the_field_to_the_four_models():
    """Ruling 4340: the next free number after round 87's 0034_session_tint (Ruling 4364)."""
    migration = importlib.import_module("theming.migrations.0035_heading_style").Migration
    assert migration.dependencies == [("theming", "0034_session_tint")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AddField", "appearance", "heading_style"), ("AddField", "earlierlook", "heading_style"),
        ("AddField", "plannedlook", "heading_style"), ("AddField", "savedstyle", "heading_style")]
    appearance = operations[0].field
    assert (appearance.default, appearance.max_length) == ("standard", 10)
    assert (appearance.verbose_name, appearance.help_text) == (LABEL, HELP)
    assert appearance.choices == CHOICES
    for operation in operations[1:]:
        assert (operation.field.default, operation.field.max_length, operation.field.choices) == (
            "standard", 10, None)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_read_as_standard():
    """Ruling 4339: the appearance, the earlier looks, the saved styles and the plans saved before
    this round have standard headings."""
    old = migrate([("theming", "0034_session_tint")])
    try:
        today = timezone.localdate()
        old.get_model("theming", "Appearance").objects.create(pk=1, header="colour", buttons="bold")
        old.get_model("theming", "EarlierLook").objects.create(buttons="bold", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Winter", name_key="winter")
        old.get_model("theming", "PlannedLook").objects.create(name="Winter", starts_on=today, ends_on=today)
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    assert Appearance.objects.get().heading_style == "standard"
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert list(model.objects.values_list("heading_style", flat=True)) == ["standard"], model


@pytest.mark.django_db
def test_the_select_follows_the_font_for_headings_in_letters(admin_client):
    """Ruling 4342: font, heading font, headings, text size; the label and the help in the editor."""
    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    assert sections["Letters"] == ["font", "heading_font", "heading_font_upload", "heading_style", "text_size"]  # Ruling 5028
    html = response.content.decode()
    select = re.search(r'<select name="heading_style"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == CHOICES
    assert '<label class="required" for="id_heading_style">Headings:</label>' in html
    assert HELP in html


@pytest.mark.django_db
def test_the_saved_style_and_earlier_look_buttons_carry_it(admin_client):
    """Ruling 4342: data-heading_style after data-buttons on a saved style's and an earlier look's
    button; the ready-made ones carry none, so pressing one leaves the headings alone (4341)."""
    set_appearance(**{**DEFAULT, "accent": "#a23b72", "header": "colour", "font": "modern"})
    SavedStyle.objects.create(name="Laut", **{**DEFAULT, "heading_style": "capitals"})
    EarlierLook.objects.create(**{**DEFAULT, "heading_style": "large"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    start = html.index('id="appearance-presets"')
    section = html[start:html.index("</section>", start)]
    ready = section[:section.index('id="appearance-styles-heading"')]
    own = section[section.index('id="appearance-styles-heading"'):section.index('id="appearance-earlier-heading"')]
    earlier = section[section.index('id="appearance-earlier-heading"'):]
    assert ready.count('class="appearance-preset"') == 9 and "data-heading_style" not in ready
    assert 'data-buttons="filled" data-heading_style="capitals">' in own
    assert 'data-buttons="filled" data-heading_style="large">' in earlier


# --- the stored looks keep it (Ruling 4339) ------------------------------------------------------

@pytest.mark.django_db
def test_the_editor_saves_the_style_and_a_saved_style_keeps_it(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(heading_style="capitals", save_style_as="Loud"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().heading_style == "capitals"
    assert SavedStyle.objects.get().heading_style == "capitals"
    # The replaced look, with its standard headings, is an earlier look.
    assert list(EarlierLook.objects.values_list("heading_style", flat=True)) == ["standard"]


@pytest.mark.django_db
def test_the_editor_refuses_an_unknown_style(admin_client):
    set_appearance(heading_style="large")
    response = admin_client.post(CHANGE_URL, form_data(heading_style="shouting"), **EN)
    assert response.status_code == 200
    assert "heading_style" in response.context["adminform"].form.errors
    assert Appearance.objects.get().heading_style == "large"


@pytest.mark.django_db
def test_a_plan_copies_the_styles_headings():
    style = SavedStyle.objects.create(name="Loud", **{**DEFAULT, "heading_style": "capitals"})
    today = timezone.localdate()
    plan = make_plan(style, today, today + timedelta(days=2))
    assert PlannedLook.objects.get(pk=plan.pk).heading_style == "capitals"


@pytest.mark.django_db
def test_a_plan_wears_its_headings():
    from theming.theme import current_theme

    set_appearance(heading_style="large")
    style = SavedStyle.objects.create(name="Loud", **{**DEFAULT, "heading_style": "capitals"})
    today = timezone.localdate()
    make_plan(style, today, today + timedelta(days=2))
    assert current_theme().heading_style == "capitals"


@pytest.mark.django_db
def test_an_earlier_look_keeps_the_headings():
    record_earlier_look({**DEFAULT, "heading_style": "large"}, {**DEFAULT, "heading_style": "capitals"},
                        timezone.now())
    assert list(EarlierLook.objects.values_list("heading_style", flat=True)) == ["large"]


@pytest.mark.django_db
def test_an_unknown_stored_style_loads():
    """No choices on a stored look: a value a later version no longer offers still loads."""
    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "heading_style": "shouting"})
    assert SavedStyle.objects.get(pk=style.pk).heading_style == "shouting"


# --- the look code, version 4 (Ruling 4338; plan task 1) ----------------------------------------

from theming.look_code import CHOICES as CHOICES_OF_THE_CODE  # noqa: E402
from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, round 61's, round 84's and this round's.
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
LOOK3 = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
LOOK4 = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"
LOUD = {**DEFAULT, "heading_style": "capitals", "buttons": "bold"}
LOUD_CODE = ("look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/bold/"
             "capitals")


def test_codes_are_written_as_look4_with_the_headings_last():
    assert look_code(DEFAULT) == LOOK4
    assert look_code(LOUD) == LOUD_CODE
    for style in ("standard", *STYLES):
        assert look_code({**DEFAULT, "heading_style": style}).endswith(f"/straight/filled/{style}")


def test_an_unknown_style_has_no_code():
    assert look_code({**DEFAULT, "heading_style": "shouting"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, LOUD, {**DEFAULT, "heading_style": "large"},
                                  {**DEFAULT, "font": "classic", "heading_font": "rounded",
                                   "heading_style": "capitals"}])
def test_look4_round_trips(look):
    assert read_look_code(look_code(look)) == look


@pytest.mark.parametrize("old", [LOOK3, LOOK2, LOOK1])
def test_an_older_code_is_read_with_standard_headings(old):
    assert read_look_code(old) == DEFAULT
    assert read_look_code(f"«{old.upper()}».") == DEFAULT
    assert list(read_look_code(old)) == list(LOOK)
    assert look_code(read_look_code(old)) == LOOK4  # written again as look4


def test_a_look3_codes_buttons_stay_its_own():
    bold = LOOK3.replace("/filled", "/bold")
    assert read_look_code(bold) == {**DEFAULT, "buttons": "bold"}


@pytest.mark.parametrize("text", [
    LOOK3 + "/standard",  # look3 with sixteen
    LOOK3.rsplit("/", 1)[0],  # look3 with fourteen
    LOOK4.rsplit("/", 1)[0],  # look4 with fifteen
    LOOK4 + "/large",  # look4 with seventeen
    LOOK4.replace("look4/", "look5/"),  # a later version's
    LOOK3.replace("look3/", "look5/"),
    LOOK4.replace("/filled/standard", "/filled/shouting"),
    LOOK4.replace("/filled/standard", "/filled/"),
    LOOK4.replace("/filled/standard", "/filled/larger"),  # the text size's word
    LOOK4.replace("look4/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


def test_the_count_message_names_all_four_versions():
    with pytest.raises(ValueError, match="sixteen values, or fewer after look1/, look2/ and look3/"):
        read_look_code(LOOK4 + "/large")


@pytest.mark.django_db
def test_a_preview_link_made_before_still_opens_standard(client):
    """Ruling 4338: its signed code is look3/ (or look2/, look1/)."""
    from theming.look_preview import COOKIE, make_token, read_token

    set_appearance(heading_style="capitals")
    for code in (LOOK3, LOOK2, LOOK1):
        token = make_token(code)[0]
        assert read_token(token).look == DEFAULT
        client.cookies[COOKIE] = token
        html = client.get("/", **EN).content.decode()
        assert "look-preview-band" in html and "data-headings" not in html


SCRIPT = ROOT / "theming/static/theming/look-code.js"


def test_the_script_writes_and_reads_look4():
    """look-code.js as look_code.py (Ruling 4338), within its cap of 3900, which stays."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert '"look4/" + names' in text and '"look3/"' not in text
    assert "/^look([1234])$/" in text
    assert 'if (v < 4) parts.push("standard");' in text
    assert SCRIPT.stat().st_size <= 3900


from tests.test_look_code import needs_node  # noqa: E402


@needs_node
def test_the_script_reads_every_version_as_the_server_does():
    import json
    import subprocess

    names = list(LOOK)
    codes = [LOOK1, LOOK2, LOOK3, LOOK4, LOUD_CODE, LOOK4.replace("look4/", "look5/"), LOOK3 + "/standard"]
    has = {name: list(choices) for name, choices in CHOICES_OF_THE_CODE.items()}
    program = (
        f"const {{ make, parse }} = require({json.dumps(str(SCRIPT))});"
        f"const names = {json.dumps(names)}, has = {json.dumps(has)};"
        "const ok = (n, v) => has[n].includes(v);"
        f"const codes = {json.dumps(codes)};"
        "const read = codes.map((c) => parse(names, c, ok));"
        f"const look = {json.dumps(LOUD)};"
        "process.stdout.write(JSON.stringify({read, made: make(names, (n) => look[n])}));"
    )
    out = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout)
    assert found["read"][:4] == [DEFAULT] * 4
    assert found["read"][4] == LOUD
    assert found["read"][5:] == [None, None]
    assert found["made"] == LOUD_CODE


# --- the theme (Ruling 4337; plan task 2) -------------------------------------------------------

from theming.theme import LARGER_ROWS, LARGER_TEXT, Theme, theme_from  # noqa: E402


def test_the_theme_is_standard_by_default():
    assert Theme.heading_style == "standard"
    assert theme_from(Appearance()).heading_style == "standard"


@pytest.mark.parametrize("style", ["standard", *STYLES])
def test_the_theme_wears_the_stored_style_whatever_else_is_chosen(style):
    for look in ({}, {"font": "classic", "heading_font": "rounded"}, {"text_size": "larger", "dark_mode": "on"},
                 {"header": "colour", "buttons": "bold", "card_style": "bold"}):
        assert theme_from(Appearance(**look, heading_style=style)).heading_style == style


@pytest.mark.parametrize("style", ["shouting", "", "LARGE", "large ", None])
def test_an_unknown_value_is_standard(style):
    assert theme_from(Appearance(heading_style=style)).heading_style == "standard"


@pytest.mark.parametrize("style", STYLES)
def test_the_themes_css_is_the_same_for_every_style(style):
    """Ruling 4337: no CSS in Theme.css, page_css or css_for_mode; headings.css draws it. But with
    Larger text, where the text's CSS goes, the rows' step-down (Rulings 4373a, 4373b)."""
    for look in ({}, {"accent": "#a23b72", "background": "paper", "text_size": "larger"},
                 {"accent": "#f5c400", "header": "colour", "dark_mode": "on", "font": "rounded"},
                 {"text_size": "larger", "dark_mode": "on"}):
        plain, styled = theme_from(Appearance(**look)), theme_from(Appearance(**look, heading_style=style))
        larger = look.get("text_size") == "larger"
        assert (plain.css, plain.page_css) == (without_the_steps(styled.css, style, larger),
                                               without_the_steps(styled.page_css, style, larger))
        for mode in ("light", "dark"):
            for options in ({}, {"text": True}, {"only": True, "text": True}):
                found = styled.css_for_mode(mode, **options)
                assert plain.css_for_mode(mode, **options) == without_the_steps(
                    found, style, larger and options.get("text", False))
                assert "text-transform" not in found


def without_the_steps(css, style, steps):
    """``css`` without the rows' step-down for Larger text, which it has once if ``steps``."""
    assert css.count(LARGER_ROWS[style]) == (1 if steps else 0), style
    return css.replace(LARGER_TEXT + LARGER_ROWS[style], LARGER_TEXT)


def test_with_larger_text_the_theme_steps_the_rows_down():
    """Rulings 4373a, 4373b: headings.css cannot tell Larger text apart, so the theme's CSS steps
    the rows' titles down below 22.5rem, on screen, right after the text size: Large to 1.125rem,
    Capitals to .875rem at .025em, as measured on round 91's compact rows. ":root" outweighs
    headings.css's own rules, which come later in the page. Standard headings and the usual text
    size add nothing."""
    assert LARGER_ROWS == {
        "large": "@media screen and (max-width:22.49rem){:root[data-headings=large] .session-text strong"
                 "{font-size:1.125rem}}",
        "capitals": "@media screen and (max-width:22.49rem){:root[data-headings=capitals] .session-text strong"
                    "{font-size:.875rem;letter-spacing:.025em}}",
    }
    for style in STYLES:
        theme = theme_from(Appearance(heading_style=style, text_size="larger"))
        assert theme.css.count(LARGER_TEXT + LARGER_ROWS[style]) == 1
        assert "data-headings" not in theme_from(Appearance(heading_style=style)).css
    assert "data-headings" not in theme_from(Appearance(text_size="larger")).css


# --- the page: the attribute and the sheet (Rulings 4327, 4350, 4351; plan task 2) --------------

from django.conf import settings as django_settings  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.test import override_settings  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import PREVIEW_URL  # noqa: E402
from tests.test_card_style import rules  # noqa: E402
from theming.theme import current_theme  # noqa: E402

BASE_HTML = ROOT / "signups/templates/signups/base.html"
HEADINGS_CSS = ROOT / "signups/static/signups/headings.css"
SHEET = f'<link rel="stylesheet" href="{static("signups/headings.css")}">'
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
# base.html's two lines as round 84 left them (Ruling 4350): the standard pages are rendered
# from them too.
OLD_HTML = (
    '<html lang="{{ LANGUAGE_CODE }}"{% if preview_mode %} data-mode="{{ preview_mode }}"{% elif theme.mode != "auto" %}'
    ' data-mode="{{ theme.mode }}"{% endif %}{% if theme.motion != "none" %} data-motion="{{ theme.motion }}"{% endif %}'
    '{% if theme.buttons and theme.buttons != "filled" %} data-buttons="{{ theme.buttons }}"{% endif %}>\n'
)
OLD_HEAD = (
    '  {% block scripts %}{% endblock %}{% if theme.edge and theme.edge != "straight" %}'
    "<link rel=\"stylesheet\" href=\"{% static 'signups/edge.css' %}\">{% endif %}"
    '{% if theme.buttons and theme.buttons != "filled" %}'
    "<link rel=\"stylesheet\" href=\"{% static 'signups/buttons.css' %}\">{% endif %}{% block motion %}{% endblock %}\n"
)
ATTRIBUTE = ('{% if theme.heading_style and theme.heading_style != "standard" %}'
             ' data-headings="{{ theme.heading_style }}"{% endif %}')
LINK = ('{% if theme.heading_style and theme.heading_style != "standard" %}'
        "<link rel=\"stylesheet\" href=\"{% static 'signups/headings.css' %}\">{% endif %}")
STANDARD_LOOKS = [
    {"heading_style": "standard"},
    {"heading_style": "standard", "font": "classic", "heading_font": "rounded", "buttons": "bold", "motion": "rise",
     "text_size": "larger", "header": "colour", "edge": "wave"},
    {"heading_style": "shouting", "background": "paper", "dark_mode": "on"},  # a value this version does not know
]


def line_of(source, start):
    begin = source.index(start)
    begin = source.rindex("\n", 0, begin) + 1
    return source[begin:source.index("\n", begin) + 1]


def old_base():
    """Templates whose signups/base.html is today's with the two lines of round 84."""
    source = BASE_HTML.read_text(encoding="utf-8")
    source = source.replace(line_of(source, "<html lang="), OLD_HTML)
    source = source.replace(line_of(source, "{% block scripts %}"), OLD_HEAD)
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


def html_tag(html):
    return re.search(r"<html [^>]*>", html).group(0)


def test_the_old_lines_are_still_round_84s_but_for_this_round():
    """The two lines the byte-for-byte test swaps back are today's but for the attribute after
    data-buttons and the link after buttons.css (Ruling 4327)."""
    source = BASE_HTML.read_text(encoding="utf-8")
    assert line_of(source, "<html lang=") == OLD_HTML.replace(">\n", ATTRIBUTE + ">\n")
    assert line_of(source, "{% block scripts %}") == OLD_HEAD.replace("{% block motion %}", LINK + "{% block motion %}")


@pytest.mark.django_db
@pytest.mark.parametrize("look", STANDARD_LOOKS)
def test_standard_leaves_every_page_byte_for_byte(admin_client, look):
    """Rulings 4327, 4350: no attribute, no link: the families' pages, a 404, the editor's
    previews and the ended preview's page, as round 84's base.html renders them."""
    from theming.look_preview import make_token

    set_appearance(notice_text="Sommerpause", welcome_text="Willkommen", welcome_style="headline", **look)
    session = make_session(title="Kinderflohmarkt", spotlight=True)
    signup = make_signup(session)
    ended = reverse("look_preview", args=[make_token(LOOK4, timezone.now() - timedelta(days=3))[0]])
    urls = {"/": 200, reverse("session_detail", args=[session.public_id]): 200, "/privacy/": 200, "/my/": 200,
            reverse("manage", args=[signup.token]): 200, "/nowhere/": 404, ended: 410}
    previews = [{"page": "home", "mode": "light", **look}, {"page": "session", "mode": "dark", **look}]

    def render():
        pages = [get(admin_client, url, status) for url, status in urls.items()]
        return pages + [get(admin_client, PREVIEW_URL, **params) for params in previews]

    now = render()
    with old_base():
        before = render()
    assert now == before
    for html in now:
        assert "data-headings" not in html and "headings.css" not in html


@pytest.mark.django_db
@pytest.mark.parametrize("style", STYLES)
def test_a_style_adds_the_attribute_and_the_sheet(client, style):
    """Ruling 4327: after data-buttons; on home, session, privacy, my sign-ups and the 404."""
    set_appearance(heading_style=style, motion="fade", buttons="tinted")
    session = make_session()
    for url in ("/", reverse("session_detail", args=[session.public_id]), "/privacy/", "/my/"):
        html = get(client, url)
        assert html_tag(html) == f'<html lang="en" data-motion="fade" data-buttons="tinted" data-headings="{style}">'
        assert html.count(SHEET) == 1 and SHEET in head(html)
    html = get(client, "/nowhere/", 404)
    assert SHEET in head(html) and f'data-headings="{style}"' in html_tag(html)


@pytest.mark.django_db
def test_the_attribute_alone_with_filled_buttons(client):
    set_appearance(heading_style="capitals")
    assert html_tag(get(client, "/")) == '<html lang="en" data-headings="capitals">'


@pytest.mark.django_db
def test_the_sheet_comes_after_the_buttons_and_before_the_motion(client):
    """Ruling 4327: after every sheet of the page's own block, the edge's and the buttons', before
    motion.css; tint.css stays the last of the page's own block (Ruling 1804)."""
    set_appearance(layout="cards", month_overview=True, motion="fade", welcome_text="Hi",
                   header="colour", edge="wave", buttons="bold", card_style="bold", heading_style="large")
    make_session(title="Soon", spotlight=True)
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/([\w-]+)\.css">', head(get(client, "/")))
    assert sheets[-4:] == ["edge", "buttons", "headings", "motion"]
    assert sheets[0] == "site" and sheets.count("headings") == 1


@pytest.mark.django_db
def test_a_previewed_look_on_a_phone_wears_its_style(client):
    from theming.look_preview import COOKIE, make_token

    set_appearance()
    client.cookies[COOKIE] = make_token(LOOK4.replace("/filled/standard", "/filled/capitals"))[0]
    html = get(client, "/")
    assert "look-preview-band" in html and ' data-headings="capitals">' in html_tag(html) and SHEET in head(html)


@pytest.mark.django_db
def test_the_500_page_the_poster_and_the_programme_stay_standard(admin_client):
    """Ruling 4325: the 500 page links only site.css; the printable pages are built without it."""
    page = (ROOT / "signups/templates/500.html").read_text(encoding="utf-8")
    assert "headings.css" not in page and "data-headings" not in page
    set_appearance(heading_style="standard")
    session = make_session(title="Kinderflohmarkt")
    urls = (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/")
    standard = [get(admin_client, url) for url in urls]
    for style in STYLES:
        # Not saved through the model: the same updated_at, so the same versions in the pages.
        Appearance.objects.filter(pk=1).update(heading_style=style)
        cache.clear()
        assert [get(admin_client, url) for url in urls] == standard, style
    assert all("headings.css" not in html and "data-headings" not in html for html in standard)


@pytest.mark.django_db
def test_the_organisers_pages_do_not_follow(admin_client):
    """Ruling 4325: the organisers' area has its own headings."""
    set_appearance(heading_style="capitals")
    for url in ("/admin/", "/admin/signups/session/", CHANGE_URL):
        html = get(admin_client, url)
        assert "headings.css" not in html and "data-headings" not in html


@pytest.mark.django_db
def test_emails_the_manifest_and_the_pictures_ignore_the_style(client, settings):
    """Ruling 4325: the same bytes with and without."""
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

    set_appearance(heading_style="standard")
    standard = made()
    for style in STYLES:
        # Not saved through the model: the same updated_at, so the same versions in the icons' URLs.
        Appearance.objects.filter(pk=1).update(heading_style=style)
        cache.clear()
        assert current_theme().heading_style == style
        assert made() == standard, style


# --- headings.css (Rulings 4327-4333; plan task 2) ----------------------------------------------

def sheet():
    return HEADINGS_CSS.read_text(encoding="utf-8")


# Below 20.5rem the rows' titles in Capitals set a little tighter (Rulings 4371a, 4373b).
NARROW = ("@media screen", "@media (max-width:20.49rem)")


def declared(selector, at=("@media screen",)):
    found = [dict(declarations) for context, chosen, declarations in rules(sheet())
             if chosen == selector and context == at]
    assert len(found) == 1, (selector, found)
    return found[0]


LARGE = 'html[data-headings=large]'
CAPITALS = 'html[data-headings=capitals]'


def test_the_sheet_stays_within_its_cap_of_1500_bytes():
    """Ruling 4327's 1,300 bytes, raised to 1,500 for the rows' step-down by Ruling 4371a."""
    assert 0 < HEADINGS_CSS.stat().st_size <= 1500


def test_every_rule_is_on_screen_and_names_a_style():
    """Ruling 4326: print as today; forced colours, dark mode and reduced motion change nothing."""
    found = rules(sheet())
    assert len(found) == 12
    for context, selector, declarations in found:
        assert context in (("@media screen",), NARROW), selector
        assert selector.startswith((LARGE + " ", CAPITALS + " ")), selector
        assert {name for name, _value in declarations} <= {
            "font-size", "font-weight", "letter-spacing", "line-height", "text-transform"}, selector
    css = re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)
    assert "!important" not in css and "font-family" not in css and "print" not in css
    assert "color" not in css and "hyphens" not in css and "forced-colors" not in css


def test_none_of_the_excluded_headings():
    """Rulings 4322, 4323: not the «Other dates» label, the month grid, the date tile or h3."""
    css = re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)
    assert css.count(".dates-label") == css.count(":not(.dates-label)") == 3
    for selector in (".month", ".date-tile", "h3", ".wd", "caption", ".site-footer"):
        assert selector not in css, selector
    # The club's name only in capitals (Ruling 4322).
    assert ".brand" not in css.split(CAPITALS)[0]


def test_large():
    """Ruling 4328, as measured by the builder check."""
    assert declared(f"{LARGE} h1") == {"font-size": "clamp(1.75rem,8vw,2.8rem)", "font-weight": "800",
                                       "letter-spacing": "-.02em", "line-height": "1.1"}
    assert declared(f"{LARGE} h2:not(.dates-label)") == {"font-size": "1.5rem", "font-weight": "800",
                                                          "line-height": "1.15"}
    assert declared(f"{LARGE} :is(.session-text strong,.title)") == {"font-size": "1.25rem", "font-weight": "800"}
    assert declared(f"{LARGE} .spotlight-title") == {"font-size": "clamp(1.5rem,6.5vw,1.75rem)", "font-weight": "800"}
    # The welcome headline keeps its size (Ruling 4324).
    assert declared(f"{LARGE} .welcome-lead") == {"font-weight": "800", "letter-spacing": "-.02em"}


def test_capitals():
    """Rulings 4328, 4331: from text-transform, tracked; the long first line stays as typed."""
    # :where(), so each rule after it sets its own tracking (Ruling 4370c).
    assert declared(f"{CAPITALS} :where(h1,h2:not(.dates-label),.brand span,.session-text strong,.title,"
                    ".spotlight-title,.welcome-lead:not(.long))") == {
        "font-weight": "800", "letter-spacing": ".04em", "text-transform": "uppercase"}
    assert declared(f"{CAPITALS} h1") == {"font-size": "clamp(1.25rem,5vw,1.75rem)"}
    assert declared(f"{CAPITALS} h2:not(.dates-label)") == {"font-size": "1.0625rem", "letter-spacing": ".06em"}
    assert declared(f"{CAPITALS} :is(.session-text strong,.title)") == {"font-size": "1rem", "letter-spacing": ".03em"}
    assert declared(f"{CAPITALS} .spotlight-title") == {"font-size": "clamp(1.125rem,4.5vw,1.5rem)",
                                                        "letter-spacing": ".03em"}
    assert declared(f"{CAPITALS} .brand span") == {"font-size": "1rem", "letter-spacing": ".06em"}


def test_on_the_narrowest_phones_only_capitals_rows_set_tighter():
    """Ruling 4373b, measured on round 91's compact rows at the usual text size: Large's 1.25rem
    keeps the three words of 4371a whole from a true 320 px up, so its step-down is gone;
    Capitals' 1rem at .03em breaks Literata's «Weihnachtsmarkt» with bold cards at 320 px, so
    below 20.5rem the titles of the rows and of «More sessions» (and of the picture cards, Ruling
    4372c), not the confirmation's, keep 1rem at .025em. Last in the sheet, so with the same
    weight as the rule it follows it wins. Larger text steps down in the theme's CSS (4373a)."""
    narrow = [(selector, dict(declarations)) for context, selector, declarations in rules(sheet())
              if context == NARROW]
    assert narrow == [(f"{CAPITALS} .session-text strong", {"letter-spacing": ".025em"})]
    assert [context for context, _selector, _declarations in rules(sheet())][-1] == NARROW


def test_weights_never_above_800():
    """Ruling 4330: Atkinson Hyperlegible Next's files end at 800."""
    weights = re.findall(r"font-weight:(\d+)", sheet())
    assert weights and set(weights) == {"800"}


def test_sizes_only_in_rem_and_vw():
    """Ruling 4334: rem scales with «Larger text»; no px."""
    sizes = re.findall(r"font-size:([^;}]+)", sheet())
    assert sizes and all("px" not in size for size in sizes)
    assert all(re.fullmatch(r"[\d.]+rem|clamp\([\d.]+rem,[\d.]+vw,[\d.]+rem\)", size) for size in sizes), sizes



# --- in Chromium (Rulings 4304, 4329-4335, 4351; plan task 3) -----------------------------------

from tests.test_home_screen import logo_bytes  # noqa: E402
from tests.test_organisers_pages_tidy import in_chromium, needs_chromium, site  # noqa: E402

FONTS = ("rounded", "classic", "modern", "legible")  # the four font files: Nunito, Literata, Figtree, Atkinson
# A 100-character club name (the form keeps that many, Ruling 4329) and a 200-character title.
CLUB = "Familien- und Freizeitverein Sonnenberg-Hinterwald und Umgebung, Abteilung Kinder, Jugend und Eltern"
TITLE_200 = ("Generalversammlung des Familienvereins mit Rückblick auf das Vereinsjahr, Wahlen des Vorstands, "
             "Nachmittagsbetreuung für alle Kinder im Saal und anschliessendem Apéro im Familienzentrum Sonnenberg-Ost")
WELCOME = "Willkommen beim Familienverein\nWir treffen uns jede Woche zum Spielen und Basteln."
LONG_WELCOME = ("Willkommen beim Familien- und Freizeitverein Sonnenberg, wo sich Gross und Klein jede Woche zum "
                "Spielen treffen\nDie Anlässe stehen unten.")
# What a page shows of its headings: each one's computed size, weight, tracking, case and line
# boxes, its text as shown and as typed; an h3 put in for the error summary's and the notice's;
# how far the page scrolls sideways.
MEASURE = r"""async () => {
  await document.fonts.ready;
  const h3 = document.createElement("h3");
  h3.textContent = "Bitte prüfen";
  document.querySelector("main").append(h3);
  const lines = (el) => {
    const range = document.createRange();
    range.selectNodeContents(el);
    return new Set([...range.getClientRects()].filter((r) => r.width > 0).map((r) => Math.round(r.top))).size;
  };
  const facts = (el) => {
    const s = getComputedStyle(el);
    return { size: parseFloat(s.fontSize), weight: s.fontWeight, spacing: s.letterSpacing,
             transform: s.textTransform, height: s.lineHeight, family: s.fontFamily,
             shown: el.innerText.trim(), typed: el.textContent.trim(), lines: lines(el) };
  };
  const all = (selector) => [...document.querySelectorAll(selector)].map(facts);
  const out = {
    attr: document.documentElement.getAttribute("data-headings"),
    root: parseFloat(getComputedStyle(document.documentElement).fontSize),
    client: document.documentElement.clientWidth,
    sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    h1: all("main h1"), h2: all("main h2:not(.dates-label, .vh, .month)"), month: all("h2.month"),
    dates: all("h2.dates-label"),
    h3: all("main h3"), row: all(".session-text strong"), title: all("p.title"), spot: all(".spotlight-title"),
    brand: all(".brand span"), lead: all(".welcome-lead"), wd: all(".date-tile .wd"),
    caption: all(".month-grid caption"),
  };
  h3.remove();
  return out;
}"""
# A phone has no classic scrollbar, so up to this width the page is measured with the
# scrollbars hidden: 320 means a layout 320 px wide, not VISIT's desktop 305 (Ruling 4371a).
PHONES = 430
HIDE_THE_SCROLLBARS = (
    'const bar = document.createElement("style"); bar.textContent = "::-webkit-scrollbar{display:none}";'
    " document.head.append(bar);")
# Ruling 4328 at 1280 px and at 320 px, in px at the usual root: (h1, card h2, confirmation
# title, spotlight title, club name, the home list's month heading). The month heading is
# quieter than an h2 in Standard (site.css's .month) and an h2 in the others (4370d). The rows'
# titles are row_title's.
SIZES = {
    ("standard", 1280): (33.6, 20, 18, 24, 18, 16.8), ("standard", 320): (25.6, 20, 18, 24, 18, 16.8),
    ("large", 1280): (44.8, 24, 20, 28, 18, 24), ("large", 320): (28, 24, 20, 24, 18, 24),
    ("capitals", 1280): (28, 17, 16, 24, 16, 17), ("capitals", 320): (20, 17, 16, 18, 16, 17),
}
# The rows' titles (and «More sessions»'), as measured on round 91's compact rows (Ruling 4373b):
# the full size and letter-spacing in rem and em, and where a step-down is left, below which
# width in px and to what. Large at the usual text size keeps 1.25rem at every width from a true
# 320 px; Capitals at the usual size keeps 1rem at .025em below 328 px (headings.css); with
# Larger text both step down below 360 px (the theme's CSS, Ruling 4373a).
FULL_ROW = {"standard": (1.125, 0), "large": (1.25, 0), "capitals": (1, .03)}
ROW_STEPS = {  # (style, text size): (below this width, font size, letter-spacing)
    ("capitals", "standard"): (328, 1, .025),
    ("large", "larger"): (360, 1.125, 0),
    ("capitals", "larger"): (360, .875, .025),
}


def row_title(style, size, width):
    """The rows' titles' font size and letter-spacing in px at ``width`` (Ruling 4373b)."""
    root = 18 if size == "larger" else 16
    below, rem, em = ROW_STEPS.get((style, size), (0, None, None))
    if width >= below:
        rem, em = FULL_ROW[style]
    return rem * root, em * rem * root


# The rows' words of 14 and 15 letters (Ruling 4371a), and those that break even at the
# step-down's floor (Ruling 4373b): with Larger text at a true 320 px, in Literata and the system
# font (as this machine has it: Inter). Standard's are round 91's own, as its headings draw them.
ROW_WORDS = ("Waldnachmittag", "Kinderflohmarkt", "Weihnachtsmarkt")
BREAKS = {  # (style, font, cards, text size): the words that may break there
    ("standard", "classic", "soft", "larger"): {"Weihnachtsmarkt"},
    ("standard", "classic", "bold", "larger"): {"Weihnachtsmarkt", "Kinderflohmarkt"},
    ("large", "classic", "soft", "larger"): {"Weihnachtsmarkt", "Kinderflohmarkt"},
    ("large", "classic", "bold", "larger"): {"Weihnachtsmarkt", "Kinderflohmarkt", "Waldnachmittag"},
    ("large", "standard", "soft", "larger"): {"Weihnachtsmarkt"},
    ("large", "standard", "bold", "larger"): {"Weihnachtsmarkt"},
    ("capitals", "classic", "soft", "larger"): {"Weihnachtsmarkt", "Kinderflohmarkt"},
    ("capitals", "classic", "bold", "larger"): {"Weihnachtsmarkt", "Kinderflohmarkt"},
}


def heading_pages():
    """The home page (a welcome headline, the spotlight, the month overview, two months, rows),
    a session page with its «Other dates» and «More sessions», and the confirmation page of a
    title with «ß». Rows titled «Kinderflohmarkt», «Waldnachmittag» and «Weihnachtsmarkt» show on
    the home page and in the session page's «More sessions»: the second Kinderflohmarkt is at
    another place, so a kind of its own (Ruling 4371a)."""
    start = (timezone.now() + timedelta(days=3)).replace(hour=14, minute=0, second=0, microsecond=0)
    first = make_session(title="Kinderflohmarkt", place="Schulhof", starts_at=start, spotlight=True)
    for week in (1, 2):
        make_session(title="Kinderflohmarkt", place="Schulhof", starts_at=start + timedelta(weeks=week))
    for hours, title, place in ((20, "Kinderflohmarkt", "Turnhalle"), (21, "Waldnachmittag", "Waldrand"),
                                (22, "Weihnachtsmarkt", "Dorfplatz")):
        make_session(title=title, place=place, starts_at=start + timedelta(hours=hours))
    make_session(title="Waldnachmittag mit Feuerstelle", starts_at=start + timedelta(days=1))
    make_session(title=TITLE_200, starts_at=start + timedelta(days=2))
    street = make_session(title="Fest in der Schulstraße", starts_at=start + timedelta(days=40))
    signup = make_signup(street)
    return ["/", reverse("session_detail", args=[first.public_id]), reverse("confirm", args=[signup.token])]


def measure_the_headings(client, looks, widths=(320, 1280), pages=("home", "session", "confirm")) -> dict:
    """``looks``: name -> appearance values; the ``pages`` of heading_pages at every width, a
    phone's without scrollbars."""
    urls = heading_pages()
    on_a_phone = f"async () => {{ {HIDE_THE_SCROLLBARS} return ({MEASURE})(); }}"
    sites, visits, keys = {}, [], []
    for name, look in looks.items():
        set_appearance(**{"club_name": CLUB, "welcome_text": WELCOME, "welcome_style": "headline",
                          "month_overview": True, "logo": logo_bytes((400, 200)), "logo_type": "image/png",
                          "logo_height": 200, **look})
        cache.clear()
        sites[name] = site(client, urls)
        for url, page in zip(urls, ("home", "session", "confirm"), strict=True):
            if page not in pages:
                continue
            for width in widths:
                measure = on_a_phone if width <= PHONES else MEASURE
                visits.append({"site": name, "url": url, "width": width, "measure": measure})
                keys.append((name, page, width))
    return dict(zip(keys, in_chromium(sites, visits), strict=True))


def close(a, b):
    return abs(a - b) < .06


def px(spacing):
    """A computed letter-spacing in px."""
    return 0 if spacing == "normal" else float(spacing.removesuffix("px"))


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_the_styles_with_the_four_fonts(client):
    """Rulings 4304, 4328-4334: at 320 and 1280 px, in the four fonts, with the usual and the larger
    text: no sideways scroll; the sizes of 4328, an eighth larger with «Larger text», the rows'
    as measured on round 91's compact rows (Ruling 4373b); capitals only where 4322-4323 say,
    the text as typed; a 15-letter word in one line, the rows' at a true 320 px (Ruling 4371a)."""
    looks = {(style, font, size): {"heading_style": style, "font": font, "heading_font": "same", "text_size": size}
             for style in ("standard", *STYLES) for font in FONTS for size in ("standard", "larger")}
    found = measure_the_headings(client, {"-".join(key): look for key, look in looks.items()})
    for (style, font, size) in looks:
        larger = 1.125 if size == "larger" else 1
        for width in (320, 1280):
            home, session, confirm = (found[("-".join((style, font, size)), page, width)]
                                      for page in ("home", "session", "confirm"))
            where = (style, font, size, width)
            for page in (home, session, confirm):
                assert page["attr"] == (None if style == "standard" else style), where
                assert page["root"] == 16 * larger, where
                if width <= PHONES:
                    assert page["client"] == width, where  # a phone's layout, no scrollbar (Ruling 4371a)
                # No sideways scroll: a 100-character name, a 200-character title (Ruling 4304).
                assert page["sideways"] <= 0, where
                # Never the «Other dates» label, an h3, the month's caption or the date tile (4322).
                for item in page["dates"] + page["h3"] + page["caption"]:
                    assert item["transform"] == "none", (where, item)
                for item in page["wd"]:
                    assert item["transform"] == "uppercase", where  # its own rule, as before
            h1, h2, title, spot, brand, month = SIZES[(style, width)]
            row, spacing = row_title(style, size, width)
            assert close(home["h1"][0]["size"], h1 * larger) and close(session["h1"][0]["size"], h1 * larger), where
            assert close(confirm["h1"][0]["size"], h1 * larger), where
            assert all(close(item["size"], h2 * larger) for item in home["h2"] + session["h2"]), (
                where, [(item["typed"], item["size"]) for item in home["h2"] + session["h2"]])
            assert len(home["month"]) == 2 and all(close(item["size"], month * larger) for item in home["month"])
            assert all(close(item["size"], row) for item in home["row"] + session["row"]), where
            assert all(close(px(item["spacing"]), spacing) for item in home["row"] + session["row"]), where
            assert len(confirm["title"]) == 1 and close(confirm["title"][0]["size"], title * larger), where
            assert close(home["spot"][0]["size"], spot * larger), where
            assert all(close(item["size"], brand * larger) for item in home["brand"]), where
            capitals = style == "capitals"
            headings = (home["h1"] + home["h2"] + home["month"] + home["row"] + home["spot"] + home["brand"]
                        + home["lead"] + session["h1"] + session["h2"] + session["row"] + confirm["h1"]
                        + confirm["title"])
            for item in headings:
                assert item["transform"] == ("uppercase" if capitals else "none"), (where, item)
                typed, shown = " ".join(item["typed"].split()), " ".join(item["shown"].split())
                assert shown == (typed.upper() if capitals else typed), (where, item)
                # Large leaves the club's name alone (Ruling 4322); the welcome line is checked below.
                alone = home["lead"] + (home["brand"] if style == "large" else [])
                if style != "standard" and item not in alone:
                    assert item["weight"] == "800", (where, item)
            # The text as typed; capitals from the style (Rulings 4305, 4333), «ß» shown as «SS».
            assert home["spot"][0]["typed"] == "Kinderflohmarkt"
            assert confirm["title"][0]["typed"] == "Fest in der Schulstraße"
            street = "FEST IN DER SCHULSTRASSE" if capitals else "Fest in der Schulstraße"
            assert confirm["title"][0]["shown"] == street, where
            # The welcome headline keeps its size; Large and Capitals make it heavier (Ruling 4324).
            assert home["lead"][0]["weight"] == ("800" if style != "standard" else "700"), where
            # A word of fifteen letters stays whole at the usual text size (Ruling 4329). Since round
            # 91 a list row at 320 px is compact, its title beside the tile, 194 px wide at a true
            # 320 px (scrollbars hidden, Ruling 4371a); tests/test_a_list_that_is_a_list.py checks
            # those titles too (Ruling 4660b).
            if size == "standard":
                words = [item for item in session["h1"] + home["spot"] if item["typed"] == "Kinderflohmarkt"]
                assert len(words) == 2 and all(item["lines"] == 1 for item in words), (where, words)
            # So do the rows' words, on the home page and in «More sessions», at both text
            # sizes, but for those that break even at the floor (Rulings 4371a, 4373b).
            rows = [item for item in home["row"] + session["row"] if item["typed"] in ROW_WORDS]
            assert sorted(item["typed"] for item in session["row"] if item["typed"] in ROW_WORDS) == sorted(ROW_WORDS)
            broken = {item["typed"] for item in rows if item["lines"] > 1}
            assert broken <= BREAKS.get((style, font, "soft", size), set()), (where, broken)


# The widths a phone has, as Ruling 4373b measures them, and 20.5rem, where Capitals' step-down
# at the usual text size ends.
PHONE_WIDTHS = (320, 328, 360, 375, 390, 414, 430)


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_the_rows_keep_their_words_on_a_phone(client):
    """Ruling 4373b, on round 91's compact rows: at a true 320, 360, 375, 390, 414 and 430 px (and
    328), the rows' titles beside the date tile on the home page and in «More sessions» are
    row_title's size and letter-spacing, and «Waldnachmittag», «Kinderflohmarkt» and
    «Weihnachtsmarkt» stay whole in the four fonts and the system font (as this machine has it),
    with soft and bold cards, at both text sizes; but for those that break even at the
    step-down's floor (BREAKS)."""
    looks = {(style, font, cards, size): {"heading_style": style, "font": font, "heading_font": "same",
                                          "card_style": cards, "text_size": size}
             for style in STYLES for font in (*FONTS, "standard") for cards in ("soft", "bold")
             for size in ("standard", "larger")}
    found = measure_the_headings(client, {"-".join(key): look for key, look in looks.items()},
                                 widths=PHONE_WIDTHS, pages=("home", "session"))
    for key in looks:
        style, _font, _cards, size = key
        for width in PHONE_WIDTHS:
            where = (key, width)
            home, session = (found[("-".join(key), page, width)] for page in ("home", "session"))
            assert home["client"] == session["client"] == width, where
            assert home["sideways"] <= 0 and session["sideways"] <= 0, where
            rows = [item for item in home["row"] + session["row"] if item["typed"] in ROW_WORDS]
            for page in (home, session):
                assert {item["typed"] for item in page["row"]} >= set(ROW_WORDS), where
            broken = {item["typed"] for item in rows if item["lines"] > 1}
            assert broken <= BREAKS.get(key, set()), (where, broken)
            size_px, spacing = row_title(style, size, width)
            for item in rows:
                assert close(item["size"], size_px), (where, item)
                assert abs(px(item["spacing"]) - spacing) < .001, (where, item)


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_the_tracking_and_the_long_welcome_line(client):
    """Rulings 4323, 4328, 4331: the letter-spacing in px at 1280; a first line of more than 90
    characters stays as typed in capitals, a short one does not."""
    found = measure_the_headings(client, {
        "large": {"heading_style": "large", "font": "rounded"},
        "capitals": {"heading_style": "capitals", "font": "rounded"},
        "long": {"heading_style": "capitals", "font": "rounded", "welcome_text": LONG_WELCOME},
    }, widths=(1280,))
    large, capitals, long = (found[(name, "home", 1280)] for name in ("large", "capitals", "long"))
    assert large["h1"][0]["spacing"] == "-0.896px" and large["h1"][0]["height"] == "49.28px"
    assert large["lead"][0]["size"] == 32 and large["lead"][0]["spacing"] == "-0.64px"  # its own 2rem
    assert capitals["h1"][0]["spacing"] == "1.12px"
    assert all(item["spacing"] == "1.02px" for item in capitals["h2"] + capitals["month"])
    assert all(item["spacing"] == "0.48px" for item in capitals["row"])
    assert capitals["spot"][0]["spacing"] == "0.72px" and capitals["brand"][0]["spacing"] == "0.96px"
    assert capitals["lead"][0]["transform"] == "uppercase" and capitals["lead"][0]["weight"] == "800"
    assert capitals["lead"][0]["spacing"] == "1.28px"  # .04em of its own 2rem
    assert long["lead"][0]["transform"] == "none" and long["lead"][0]["weight"] == "700"
    assert long["lead"][0]["shown"] == long["lead"][0]["typed"]
    assert long["h1"][0]["transform"] == "uppercase"


# --- the editor (Rulings 4341-4344; plan task 4) --------------------------------------------------

from tests.test_earlier_looks import MODERN, labels, row_buttons  # noqa: E402
from tests.test_earlier_looks import page as editor_page  # noqa: E402
from tests.test_two_colour_styles import ALPINE  # noqa: E402
from theming.admin import _CHOICES, _DIFFERENCES, _NOT_IN_A_STYLE  # noqa: E402

EARLIER_LABELS = {"standard": "Standard headings", "large": "Large headings", "capitals": "Headings in capitals"}


def test_the_previews_know_the_three_styles():
    assert _CHOICES["heading_style"] == ["standard", "large", "capitals"]


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["home", "session"])
def test_the_editors_previews_show_the_style(admin_client, page):
    """Ruling 4342: the previews read it through _CHOICES; an unknown value keeps the saved one."""
    set_appearance(heading_style="large")
    for params, style in (({"heading_style": "capitals"}, "capitals"), ({"heading_style": "huge"}, "large"),
                          ({}, "large"), ({"heading_style": "standard"}, None)):
        html = get(admin_client, PREVIEW_URL, page=page, mode="dark", **params)
        if style:
            assert f' data-headings="{style}">' in html_tag(html) and SHEET in head(html), params
        else:
            assert "data-headings" not in html and "headings.css" not in html, params


@pytest.mark.django_db
def test_the_editor_opens_its_previews_with_the_style(admin_client):
    set_appearance(heading_style="capitals")
    frames = re.findall(r'<iframe[^>]*src="([^"]+)"', get(admin_client, CHANGE_URL))
    assert len(frames) == 3 and all("heading_style=capitals" in src for src in frames)


def test_the_earlier_look_labels_come_after_the_background():
    """Ruling 4342: Letters come before Shapes in the form, so the headings before the corners;
    «Headings: …» is the heading font's, so these say it the other way round."""
    assert list(_DIFFERENCES) == ["background", "heading_style", "corners", "card_style", "buttons", "motion",
                                  "pattern", "edge", "layout", "text_size", "dark_mode"]
    with translation.override("en"):
        assert {value: str(label) for value, label in _DIFFERENCES["heading_style"].items()} == EARLIER_LABELS
    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    for label in EARLIER_LABELS.values():
        line = f'pgettext_lazy("earlier look", "{label}")'
        assert line in source
        before = source[:source.index(line)].rsplit("\n", 2)[-2]
        assert before.strip().startswith("# Translators:"), label


def test_a_ready_made_style_leaves_the_headings_alone():
    """Ruling 4341: no ready-made style sets them, so they may follow a style's name."""
    assert _NOT_IN_A_STYLE == ("heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout",
                               "text_size", "dark_mode")


@pytest.mark.django_db
def test_a_row_that_differs_in_the_headings_says_so(admin_client):
    set_appearance(**{**MODERN, "heading_style": "large"})
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "heading_style": "capitals"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Modern · Club-colour header · Headings in capitals · Soft corners",
                                    "Modern · Club-colour header · Standard headings · Round corners"]
    first, second = row_buttons(editor_page(admin_client))
    assert 'data-heading_style="capitals"' in first and 'data-heading_style="standard"' in second
    # Where no row differs in them, nothing is said.
    EarlierLook.objects.filter(heading_style="capitals").delete()
    set_appearance(**{**MODERN, "heading_style": "standard"})
    assert labels(admin_client) == ["Modern · Club-colour header · Round corners"]


@pytest.mark.django_db
def test_after_a_styles_name_the_headings_follow(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**ALPINE, "heading_style": "large"}, used_until=now)
    EarlierLook.objects.create(**ALPINE, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Alpine · Large headings", "Alpine · Standard headings"]


@pytest.mark.django_db
def test_an_unknown_heading_style_in_history_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "heading_style": "huge"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · huge"]


# The editor's script (Rulings 4343, 4362): the one array the preview's address, the change
# listeners and the saved-style and earlier-look buttons loop over.
EDITOR_JS = ROOT / "theming/static/theming/appearance-admin.js"
LOOKS_LINE = ('const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", '
              '"pattern", "edge", "layout", "text_size", "dark_mode"];')


def test_the_editor_script_sends_the_headings_with_the_look():
    """17560 + 17 - 1 = 17576 of 17600: the name fits without the fallback of Ruling 4362 (4370a)."""
    data = EDITOR_JS.read_bytes()
    text = data.decode()
    assert LOOKS_LINE in text and text.count('"heading_style"') == 1
    assert "// Ready-made styles set the heading font too and carry none of the other nine." in text
    assert len(data) == 17576 <= 17600


from tests.test_look_mix import CURRENT as MIX_CURRENT  # noqa: E402
from tests.test_look_mix import GROUPS as MIX_GROUPS  # noqa: E402
from tests.test_look_mix import OPTIONS as MIX_OPTIONS  # noqa: E402
from tests.test_look_mix import needs_node as mix_needs_node  # noqa: E402
from tests.test_look_mix import on_the_page  # noqa: E402

MIX_JS = ROOT / "theming/static/theming/look-mix.js"


def test_try_a_new_look_does_not_draw_the_headings():
    """Ruling 4344: in no group, so look-mix.js never names it."""
    assert "heading_style" not in MIX_JS.read_text(encoding="utf-8")
    assert all("heading_style" not in names for names in MIX_GROUPS.values())


@mix_needs_node
@pytest.mark.parametrize("style", STYLES)
def test_a_shuffle_of_the_letters_keeps_the_headings(style):
    """Ruling 4344: five presses with the letters free and Back: the fonts change, the headings
    never do, and no change event is sent for them."""
    values = {**MIX_CURRENT, "heading_style": style}
    options = {**MIX_OPTIONS, "heading_style": Appearance.HeadingStyle.values}
    begin, *presses, back = on_the_page([["tick", "colours", True], ["tick", "shapes", True], *[["mix"]] * 5,
                                         ["back"]], values=values, options=options)[2:]
    fonts = {(pressed["values"]["font"], pressed["values"]["heading_font"]) for pressed in presses}
    assert len(fonts) > 1
    for snap in (begin, *presses, back):
        assert snap["values"]["heading_style"] == style
        assert not any(event[0] == "heading_style" for event in snap["events"])


# --- the look on one sheet (Ruling 4347; plan task 5) -----------------------------------------------

from tests.test_look_on_one_sheet import URL as SHEET_URL  # noqa: E402
from tests.test_look_on_one_sheet import sheet as sheet_page  # noqa: E402
from tests.test_look_on_one_sheet import words  # noqa: E402
from theming.look_sheet import HEADING_STYLE_REM, font_sizes  # noqa: E402

SHEET_TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/sheet.html"


def test_the_sheets_sizes_are_headings_css():
    """As round 86 reads site.css: the page title's clamp and the subheading of each style."""
    css = HEADINGS_CSS.read_text(encoding="utf-8")
    assert "html[data-headings=large] h1{font-size:clamp(1.75rem,8vw,2.8rem);font-weight:800;" in css
    assert "html[data-headings=large] h2:not(.dates-label){font-size:1.5rem;font-weight:800;" in css
    assert "html[data-headings=capitals] h1{font-size:clamp(1.25rem,5vw,1.75rem)}" in css
    assert "html[data-headings=capitals] h2:not(.dates-label){font-size:1.0625rem;" in css
    assert HEADING_STYLE_REM == {"large": (2.8, 1.75, 1.5), "capitals": (1.75, 1.25, 1.0625)}


@pytest.mark.parametrize(("style", "usual", "larger"), [
    ("standard", {"heading": 34, "phone": 26, "subheading": 20, "text": 17},
     {"heading": 38, "phone": 29, "subheading": 23, "text": 19}),
    ("large", {"heading": 45, "phone": 28, "subheading": 24, "text": 17},
     {"heading": 50, "phone": 32, "subheading": 27, "text": 19}),
    ("capitals", {"heading": 28, "phone": 20, "subheading": 17, "text": 17},
     {"heading": 32, "phone": 23, "subheading": 19, "text": 19}),
])
def test_the_size_steps_follow_the_style(style, usual, larger):
    """The body's text is 17 px, and with Larger the larger sizes lead, the standard ones in the
    note (round 86's review, Ruling 4151a)."""
    assert font_sizes(theme_from(Appearance(heading_style=style))) == usual
    assert font_sizes(theme_from(Appearance(heading_style=style, text_size="larger"))) == {
        **larger, "standard": {key: usual[key] for key in ("heading", "subheading", "text")}}


@pytest.mark.django_db
@pytest.mark.parametrize(("style", "said"), [
    ("standard", "Headings: Standard · Heading: 34 px, bold (26 px on phones) · Subheading: 20 px, bold · "
                 "Text: 17 px"),
    ("large", "Headings: Large · Heading: 45 px, extra bold (28 px on phones) · Subheading: 24 px, extra bold · "
              "Text: 17 px"),
    ("capitals", "Headings: Capitals · Heading: 28 px, extra bold, in capitals (20 px on phones) · "
                 "Subheading: 17 px, extra bold, in capitals · Text: 17 px"),
])
def test_the_sheet_names_the_style_and_its_sizes(admin_client, style, said):
    set_appearance(heading_style=style)
    html = sheet_page(admin_client)
    sizes = re.search(r'<dl class="sizes">(.*?)</dl>', html, re.S).group(1)
    found = " · ".join(f"{words(term)} {words(desc)}" for term, desc in
                       re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", sizes, re.S))
    assert found == said
    assert "With the text size" not in words(html)


@pytest.mark.django_db
def test_the_larger_note_follows_the_style(admin_client):
    set_appearance(heading_style="large", text_size="larger")
    assert ("With the text size “Standard”: heading 45 px, subheading 24 px, text 17 px."
            in words(sheet_page(admin_client)))


@pytest.mark.django_db
def test_the_sheet_wears_no_style_of_its_own(admin_client):
    """The sheet is an organisers' page (Ruling 4325): it names the style, it does not wear it."""
    set_appearance(heading_style="capitals")
    html = sheet_page(admin_client)
    assert "data-headings" not in html and "headings.css" not in html


def test_the_sheets_new_words_have_translators_comments():
    source = SHEET_TEMPLATE.read_text(encoding="utf-8")
    for msgid in ("{{ size }} px, extra bold ({{ phone }} px on phones)", "{{ size }} px, extra bold",
                  "{{ size }} px, extra bold, in capitals ({{ phone }} px on phones)",
                  "{{ size }} px, extra bold, in capitals"):
        block = "%}" + msgid + "{% endblocktranslate %}"
        assert block in source, msgid
        before = source[:source.index(block)]
        assert before.rindex("{# Translators:") > before.rindex("</dd>"), msgid
