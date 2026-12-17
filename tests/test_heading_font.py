"""Round 28: a font for headings (Rulings 311-322, §8)."""
import importlib

import pytest
from django.core.cache import cache
from django.utils import timezone, translation

from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook, normalise_heading

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = ("For the club name, page titles and session names. A clear contrast works best, "
        "for example Classic headings with Modern text.")
FONTS = ["standard", "rounded", "classic", "modern", "legible"]
# The look as test_earlier_looks keeps it, with the heading font.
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


# --- the field (Ruling 311) ---------------------------------------------------

def test_the_field_offers_same_then_the_five_fonts():
    """And, since round 95, the club's own file last (Ruling 5022)."""
    field = Appearance._meta.get_field("heading_font")
    assert (field.max_length, field.default) == (10, "same")
    assert Appearance.HeadingFont.values == ["same", *Appearance.Font.values, "own"] == ["same", *FONTS, "own"]
    assert [value for value, _label in field.choices] == ["same", *FONTS, "own"]
    with translation.override("en"):
        assert str(field.verbose_name) == "Font for headings"
        assert str(field.help_text) == HELP
        labels = [str(label) for label in Appearance.HeadingFont.labels]
        assert labels == ["Same as the text", *(str(label) for label in Appearance.Font.labels), "Your own font"]
        assert labels[1:-1] == ["Standard", "Rounded", "Classic", "Modern", "Easy to read"]
    assert Appearance.load().heading_font == "same"


def test_an_earlier_look_has_the_field_without_choices():
    field = EarlierLook._meta.get_field("heading_font")
    assert (field.max_length, field.default) == (10, "same") and not field.choices
    assert EarlierLook.objects.create(used_until=timezone.now()).heading_font == "same"


def test_the_migration_follows_the_second_colour():
    migration = importlib.import_module("theming.migrations.0011_heading_font").Migration
    assert migration.dependencies == [("theming", "0010_second_colour")]
    added = {(op.model_name, op.name) for op in migration.operations}
    assert added == {("appearance", "heading_font"), ("earlierlook", "heading_font")}
    assert all(op.field.default == "same" for op in migration.operations)


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_same():
    """The real migration, backwards and forwards: older rows get "same"."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0010_second_colour")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, font="classic")
        old.get_model("theming", "EarlierLook").objects.create(font="modern", used_until=timezone.now())
        migrate([("theming", "0011_heading_font")])
        assert list(Appearance.objects.values_list("font", "heading_font")) == [("classic", "same")]
        assert list(EarlierLook.objects.values_list("font", "heading_font")) == [("modern", "same")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- one spelling (Ruling 312, §8.8) ----------------------------------------------

@pytest.mark.parametrize("font", FONTS)
def test_the_helper_says_same_for_the_text_font(font):
    assert normalise_heading(font, font) == "same"
    assert normalise_heading(font, "same") == "same"
    other = "classic" if font != "classic" else "modern"
    assert normalise_heading(font, other) == other


def test_saving_the_text_font_as_heading_font_stores_same():
    set_appearance(font="classic", heading_font="classic")
    assert Appearance.objects.get().heading_font == "same"
    set_appearance(font="modern", heading_font="classic")
    assert Appearance.objects.get().heading_font == "classic"


def test_same_follows_the_text_font_and_the_lossy_case():
    """Classic text with Classic headings, then Modern text: Modern headings (§8.8)."""
    set_appearance(font="classic", heading_font="classic")
    set_appearance(font="modern")
    row = Appearance.objects.get()
    assert (row.font, row.heading_font) == ("modern", "same")


def test_an_earlier_look_stores_same_for_the_text_font():
    entry = EarlierLook.objects.create(font="rounded", heading_font="rounded", used_until=timezone.now())
    assert entry.heading_font == "same"
    entry = EarlierLook.objects.create(font="rounded", heading_font="classic", used_until=timezone.now())
    assert entry.heading_font == "classic"


def test_recording_compares_one_spelling():
    now = timezone.now()
    record_earlier_look({**BASE, "font": "classic", "heading_font": "classic"}, BASE, now)
    assert list(EarlierLook.objects.values_list("font", "heading_font")) == [("classic", "same")]
    # The same look in the other spelling replaces the entry instead of adding one.
    record_earlier_look({**BASE, "font": "classic"}, {**BASE, "font": "modern"}, now)
    assert EarlierLook.objects.count() == 1
    # A new look equal to an entry in the other spelling drops the entry.
    record_earlier_look(BASE, {**BASE, "font": "classic", "heading_font": "classic"}, now)
    assert list(EarlierLook.objects.values_list("font", "heading_font")) == [("standard", "same")]


def test_the_form_cleans_to_one_spelling():
    data = {**BASE, "font": "classic", "heading_font": "classic", "club_name": "", "welcome_text": ""}
    form = AppearanceForm(data, instance=Appearance.load())
    assert form.is_valid(), form.errors
    assert form.cleaned_data["heading_font"] == "same"
    form = AppearanceForm({**data, "heading_font": "modern"}, instance=Appearance.load())
    assert form.is_valid() and form.cleaned_data["heading_font"] == "modern"


def test_the_look_compares_one_spelling():
    from theming.admin import _look_changed

    stored = {**BASE, "font": "classic"}
    assert not _look_changed(stored, {**BASE, "font": "classic", "heading_font": "classic"})
    assert _look_changed(stored, {**BASE, "font": "classic", "heading_font": "modern"})
    assert _look_changed(stored, {**BASE, "font": "modern", "heading_font": "classic"})


def test_the_theme_resolves_one_spelling_for_unsaved_looks():
    from theming.theme import theme_from

    theme = theme_from(Appearance(font="classic", heading_font="classic"))
    assert theme.heading_font == "classic"  # resolved: never "same"
    assert theme_from(Appearance(font="modern", heading_font="same")).heading_font == "modern"
    assert theme_from(Appearance(font="modern", heading_font="classic")).heading_font == "classic"


def test_the_heading_font_is_part_of_the_look_right_after_the_font():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 30 added the text size, round 61 the edge, round 84 the buttons, round 88 the headings' style
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


# --- the theme, the CSS and the files (Rulings 313-315, 317, §8.1-8.4, 8.6) -------------

import re  # noqa: E402
from pathlib import Path  # noqa: E402

from django.templatetags.static import static  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import make_session  # noqa: E402
from tests.test_dark_mode_choice import with_print  # noqa: E402
from tests.test_second_colour import DEFAULT_CSS, SUNNY, SUNNY_LIGHT_ONLY  # noqa: E402
from theming.theme import FONT_FACES, FONT_STACKS, current_theme, font_faces_css  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
CARDS_CSS = ROOT / "signups/static/signups/cards.css"
PRELOAD = '<link rel="preload" href="{}" as="font" type="font/woff2" crossorigin>'
USE = "font-family: var(--heading-font, var(--font));"


def latin(font):
    return static(f"theming/fonts/{FONT_FACES[font][1]}-latin-wght-normal.woff2")


def inline_css(html):
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1)


def faces(css):
    return re.findall(r'@font-face\{font-family:"([^"]+)"', css)


def member_pages(client):
    session = make_session()
    return [client.get(path, **EN).content.decode()
            for path in ("/", reverse("session_detail", args=[session.public_id]))]


def test_with_same_the_css_is_byte_for_byte_as_before(client):
    set_appearance(heading_font="same")
    theme = current_theme()
    assert (theme.heading_stack, theme.heading_font_preload) == (theme.font_stack, None)
    assert str(theme.css) == DEFAULT_CSS
    # Round 40 adds only the light colours for paper (Ruling 540).
    assert all(inline_css(html) == with_print(DEFAULT_CSS) for html in member_pages(client))
    set_appearance(**SUNNY)
    assert all(inline_css(html) == with_print(SUNNY_LIGHT_ONLY) for html in member_pages(client))
    assert "--heading-font" not in current_theme().css_for_mode("dark")


@pytest.mark.parametrize("font", FONTS)
def test_the_text_font_as_heading_font_changes_nothing(font):
    set_appearance(font=font, heading_font="same")
    before = current_theme()
    Appearance.objects.update(heading_font=font)  # the other spelling, written outside save()
    cache.clear()  # update() skips save(), which would clear the cached appearance
    after = current_theme()
    assert after.heading_font == font
    assert (str(after.css), str(after.css_for_mode("dark")), after.font_faces, after.heading_font_preload) == (
        str(before.css), str(before.css_for_mode("dark")), before.font_faces, None)


def test_classic_over_modern_declares_the_stack_once_in_the_base_block(client):
    set_appearance(font="modern", heading_font="classic")
    theme = current_theme()
    assert (theme.heading_font, theme.heading_stack) == ("classic", FONT_STACKS["classic"])
    declared = f"--font:{FONT_STACKS['modern']};--heading-font:{FONT_STACKS['classic']};--radius:"
    light, dark = str(theme.css).split("@media", 1)
    assert declared in light and "--heading-font" not in dark and "--font" not in dark
    assert str(theme.css).count("--heading-font") == 1
    for css in (theme.css_for_mode("light"), theme.css_for_mode("dark"),
                theme.css_for_mode("light", only=True)):
        assert declared in css and css.count("--heading-font") == 1
    # Everything else is as with Modern alone.
    set_appearance(font="modern", heading_font="same")
    alone = current_theme()
    extra = font_faces_css(*FONT_FACES["classic"])
    assert str(theme.css) == str(alone.css).replace(
        f"--font:{FONT_STACKS['modern']};", f"--font:{FONT_STACKS['modern']};--heading-font:{FONT_STACKS['classic']};"
    ) + extra


def test_the_heading_family_adds_its_two_faces_after_the_text_font():
    set_appearance(font="modern", heading_font="classic")
    theme = current_theme()
    assert faces(theme.font_faces) == ["Figtree", "Figtree", "Literata", "Literata"]
    assert theme.font_faces == font_faces_css(*FONT_FACES["modern"]) + font_faces_css(*FONT_FACES["classic"])
    for css in (theme.css, theme.css_for_mode("dark"), theme.css_for_mode("light", only=True)):
        assert faces(css) == ["Figtree", "Figtree", "Literata", "Literata"]
    assert (theme.font_preload, theme.heading_font_preload) == (latin("modern"), latin("classic"))


def test_carried_headings_over_standard_text_load_only_the_heading_files():
    set_appearance(font="standard", heading_font="rounded")
    theme = current_theme()
    assert faces(theme.font_faces) == ["Nunito", "Nunito"]
    assert (theme.font_preload, theme.heading_font_preload) == (None, latin("rounded"))
    assert f"--heading-font:{FONT_STACKS['rounded']};" in theme.css


def test_standard_headings_over_modern_text_load_nothing_new(client):
    set_appearance(font="modern", heading_font="standard")
    theme = current_theme()
    assert theme.heading_stack == FONT_STACKS["standard"]
    assert f"--heading-font:{FONT_STACKS['standard']};" in theme.css
    assert faces(theme.font_faces) == ["Figtree", "Figtree"] and theme.heading_font_preload is None
    html = client.get("/").content.decode()
    assert html.count('rel="preload"') == 1 and PRELOAD.format(latin("modern")) in html


@pytest.mark.parametrize("stored", ["comic", "", "</style>"])
def test_a_heading_font_this_version_does_not_know_counts_as_same(stored):
    set_appearance(font="classic")
    Appearance.objects.update(heading_font=stored)  # written outside save()
    theme = current_theme()
    assert (theme.heading_font, theme.heading_stack, theme.heading_font_preload) == (
        "classic", FONT_STACKS["classic"], None)
    assert "--heading-font" not in theme.css
    assert theme.font_faces == font_faces_css(*FONT_FACES["classic"])


def preloads(html):
    return re.findall(r'<link rel="preload" href="([^"]+)" as="font" type="font/woff2" crossorigin>', html)


def test_the_member_pages_preload_the_text_file_then_the_heading_file(client):
    set_appearance(font="modern", heading_font="classic")
    for html in member_pages(client):
        assert preloads(html) == [latin("modern"), latin("classic")]
        assert html.index(PRELOAD.format(latin("classic"))) < html.index("<style>")
        assert latin("classic") in inline_css(html)  # the same URL byte for byte
    set_appearance(font="standard", heading_font="legible")
    assert preloads(client.get("/").content.decode()) == [latin("legible")]


def test_the_head_is_as_before_without_a_heading_file(client):
    set_appearance(font="modern")
    html = client.get("/").content.decode()
    assert PRELOAD.format(latin("modern")) + "\n  <style>" in html


def test_site_css_gives_the_headings_the_heading_font():
    css = SITE_CSS.read_text(encoding="utf-8")
    rule = "h1, h2, .brand span, .session-text strong, .title { " + USE + " }"
    assert rule in css
    # Right after the h1 and h2 rules, and nowhere else.
    assert css.index("h2 { font-size: 1.25rem;") < css.index(rule) < css.index("p { margin: 0 0 1rem;")
    assert css.count("--heading-font") == 1
    assert "--heading-font" not in CARDS_CSS.read_text(encoding="utf-8")


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_home_page_and_the_session_page_carry_the_property(client, layout):
    set_appearance(font="modern", heading_font="classic", layout=layout)
    for html in member_pages(client):
        assert f"--heading-font:{FONT_STACKS['classic']};" in inline_css(html)
        assert '<a class="brand" href="/"><span>' in html
    html = client.get("/", **EN).content.decode()
    assert '<span class="session-text">\n        <strong>' in html


def style_blocks(html):
    return re.findall(r"<style>(.*?)</style>", html, re.S)


def css_rule(css, selector):
    match = re.search(r"(?:^|\n)" + re.escape(selector) + r" \{([^{}]*)\}", css)
    assert match, selector
    return match.group(1)


def test_the_programme_uses_the_heading_font_for_its_headings(admin_client):
    set_appearance(font="modern", heading_font="classic")
    make_session()
    html = admin_client.get(reverse("admin:signups_session_programme"), **EN).content.decode()
    theme_css, own = style_blocks(html)[:2]
    assert f"--heading-font:{FONT_STACKS['classic']};" in theme_css
    assert preloads(html) == [latin("modern"), latin("classic")]
    assert html.index(PRELOAD.format(latin("classic"))) < html.index("<style>")
    for selector in (".bar", "h1", "h2", "h3"):
        assert USE in css_rule(own, selector), selector
    assert own.count("--heading-font") == 4
    # The "Example" badge sits inside the h3 but stays in the text font, like every badge.
    assert "font-family: var(--font);" in css_rule(own, ".ex")


def test_the_poster_uses_the_heading_font_for_its_headings(admin_client):
    set_appearance(font="modern", heading_font="classic")
    html = admin_client.get(reverse("admin:signups_session_poster", args=[make_session().pk]), **EN).content.decode()
    theme_css, own = style_blocks(html)[:2]
    assert f"--heading-font:{FONT_STACKS['classic']};" in theme_css
    assert preloads(html) == [latin("modern"), latin("classic")]
    for selector in (".bar", "h1", ".signup h2"):
        assert USE in css_rule(own, selector), selector
    assert own.count("--heading-font") == 3


def test_the_organiser_area_keeps_its_own_look(admin_client):
    set_appearance(font="modern", heading_font="classic")
    for url in ("/admin/", reverse("admin:signups_session_changelist")):
        html = admin_client.get(url, **EN).content.decode()
        assert "--heading-font" not in html and "literata" not in html


# --- emails (Ruling 318, §8.7) ---------------------------------------------------------

import hashlib  # noqa: E402
from html import unescape  # noqa: E402

from signups import messages  # noqa: E402
from signups.messages import EMAIL_FONTS  # noqa: E402
from tests.test_email_html import DEFAULT_NOTE, KINDS, fixed_signup  # noqa: E402

# Each email's HTML before round 28 (sha256, the first 16 digits), taken before the change:
# with "same" every email stays byte for byte as it was.
EMAIL_SNAPSHOTS = {
    "standard": {"confirm": "e468234e1ff19249", "manage_link": "3e4aa1a7a1e89603",
                 "session_changed": "b4be827253e830e5", "session_cancelled": "ce6053687f8675f1",
                 "moved_up": "329a15fd7728e6df", "reminder": "491d4e75056e2c50", "note": "afc7b12f500a36be"},
    "classic": {"confirm": "8fd0a294a35f4482", "manage_link": "982bd0863858662d",
                "session_changed": "8bf0c2bf858a7353", "session_cancelled": "dcff9fd99df27a01",
                "moved_up": "3bdcd03d89860a2a", "reminder": "953a1b78375270b2", "note": "1bfc72f48cb6568d"},
    "legible": {"confirm": "2b434ee4e983199a", "manage_link": "b2375910d4ff3a87",
                "session_changed": "d5b30b96eadbe15a", "session_cancelled": "cb9697d65f69553b",
                "moved_up": "16e38f95c14e275a", "reminder": "138c82616749b13c", "note": "22a261d836e8b835"},
}


@pytest.fixture
def mail_settings(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


def email_html(kind, signup=None):
    return messages.build_message(kind, signup or fixed_signup(), note=DEFAULT_NOTE).html


# Round 81 stacks each fact, a label row above its value row, and counts the people as the site
# does (Ruling 3603): put back as the two cells of one row and fixed_signup()'s «Adults: 1 ·
# Children: 2», so the snapshots still say that nothing else changed. That is the line as it was
# before round 74 too: round 74's no-break space after its dot (Ruling 2952f) went with the line,
# so no step of round 74's is left to undo here (Ruling 3653b).
STACKED_FACT = re.compile(
    r'<tr><td style="padding:6px 0 0;(font-family:.*?;)font-size:14px;line-height:1\.5;color:([^;"]*);">'
    r'(.*?)</td></tr>\n    <tr><td style="padding:0 0 6px;(font-family:.*?;)font-size:16px;line-height:1\.5;'
    r'color:([^;"]*);text-wrap:pretty;">')
SIDE_BY_SIDE = (
    r'<tr><td style="padding:4px 16px 4px 0;\1font-size:14px;line-height:1.5;color:\2;vertical-align:baseline;'
    r'white-space:nowrap;">\3</td>\n      <td style="padding:4px 0;\4font-size:16px;line-height:1.5;color:\5;'
    r'vertical-align:baseline;text-wrap:pretty;">')


def before_round_81(html):
    html, found = STACKED_FACT.subn(SIDE_BY_SIDE, html)
    assert found == html.count("Where</td>") * 2 + html.count("Admission fee</td>") + html.count(
        "Your sign-up</td>"), found
    if "Your sign-up</td>" in html:
        assert html.count("1 adult ·\u00a02 children") == 1
        html = html.replace("1 adult ·\u00a02 children", "Adults: 1 · Children: 2")
    return html


@pytest.mark.parametrize("font", ["standard", "classic", "legible"])
def test_with_same_every_email_is_byte_for_byte_as_before(mail_settings, font):
    set_appearance(font=font, heading_font="same")
    signup = fixed_signup()
    found = {kind: hashlib.sha256(before_round_81(email_html(kind, signup)).encode()).hexdigest()[:16]
             for kind in KINDS}
    assert found == EMAIL_SNAPSHOTS[font]


def test_with_same_the_logo_is_as_before(mail_settings):
    set_appearance(font="classic", heading_font="same", logo=b"\x89PNG\r\n\x1a\n" + b"0" * 10,
                   logo_type="image/png")
    img = re.search(r"<img [^>]*>", email_html(messages.CONFIRM)).group(0)
    assert img.endswith(' alt="Family Club" height="48" style="height:48px;width:auto;max-width:100%;'
                        'border:0;display:block;font-size:18px;font-weight:700;color:#1b2327;">')


def club_and_title(html):
    """The club name's and the session name's inline styles."""
    club = re.search(r'<p style="([^"]*)">Family Club</p>', html).group(1)
    title = re.search(r'<p style="([^"]*)">Play afternoon</p>', html).group(1)
    return unescape(club), unescape(title)


@pytest.mark.parametrize("kind", KINDS)
def test_classic_headings_name_their_mail_stack_on_the_club_and_the_title(mail_settings, kind):
    set_appearance(font="modern", heading_font="classic")
    html = email_html(kind)
    club, title = club_and_title(html)
    heading = EMAIL_FONTS[FONT_STACKS["classic"]]
    assert heading.startswith("Georgia,")
    assert club == f"margin:0;font-family:{heading};font-size:18px;font-weight:700;color:#1b2327;"
    assert title.startswith(f"margin:0 0 8px;font-family:{heading};")
    # The rest stays in the text font's mail stack.
    text = EMAIL_FONTS[FONT_STACKS["modern"]]
    assert unescape(html).count(f"font-family:{heading};") == 2
    assert f"font-family:{text};" in unescape(html)


def test_the_logo_names_the_heading_stack_for_its_alt_text(mail_settings):
    set_appearance(font="modern", heading_font="classic", logo=b"\x89PNG\r\n\x1a\n" + b"0" * 10,
                   logo_type="image/png")
    img = unescape(re.search(r"<img [^>]*>", email_html(messages.CONFIRM)).group(0))
    assert f"display:block;font-family:{EMAIL_FONTS[FONT_STACKS['classic']]};font-size:18px;" in img


def test_a_heading_font_with_the_same_mail_stack_adds_nothing(mail_settings):
    """Modern and Standard share a mail stack: Modern headings over Standard text change no email."""
    set_appearance(font="standard", heading_font="same")
    signup = fixed_signup()
    before = email_html(messages.CONFIRM, signup)
    set_appearance(font="standard", heading_font="modern")
    assert email_html(messages.CONFIRM, signup) == before


def test_the_email_preview_follows_the_heading_font(admin_client):
    set_appearance(font="modern", heading_font="classic", club_name="Family Club")
    html = admin_client.get(reverse("admin:theming_appearance_email_preview")).content.decode()
    assert f"font-family:{EMAIL_FONTS[FONT_STACKS['classic']]};" in unescape(html)


# --- the pictures the server draws (Ruling 316 as §8.5 replaces it) ------------------

from django.core.cache import cache  # noqa: E402

from signups import link_card, share_picture  # noqa: E402
from signups.pictures import process  # noqa: E402
from signups.share_picture import share_picture_png  # noqa: E402
from tests.factories import jpeg_bytes  # noqa: E402
from tests.test_cover import with_cover  # noqa: E402
from theming import icons  # noqa: E402
from theming.icons import render_icon  # noqa: E402

# Letters Literata has and Figtree lacks: drawn only in the heading font.
LITERATA_ONLY = "Ŧəĸ Ŋə"


def save_look(**fields):
    set_appearance(**fields)
    cache.clear()
    return current_theme()


@pytest.fixture
def drawn(monkeypatch):
    """(text, stem) of every line drawn, by the share picture's and the link card's helper."""
    lines = []
    real = share_picture._draw_line

    def spy(draw, x, baseline, text, stem, *args, **kwargs):
        lines.append((text, stem))
        return real(draw, x, baseline, text, stem, *args, **kwargs)

    monkeypatch.setattr(share_picture, "_draw_line", spy)
    monkeypatch.setattr(link_card, "_draw_line", spy)
    return lines


def stems_of(lines):
    """{text: stem}; each text is drawn in one font."""
    stems = {}
    for text, stem in lines:
        stems.setdefault(text, set()).add(stem)
    assert all(len(found) == 1 for found in stems.values()), stems
    return {text: found.pop() for text, found in stems.items()}


@pytest.mark.parametrize("cover", [False, True])
def test_the_share_picture_draws_the_club_and_the_title_in_the_heading_font(settings, drawn, cover):
    settings.LANGUAGE_CODE = "en"
    look = dict(font="modern", heading_font="classic", club_name="Sonnenberg")
    if cover:
        with_cover(process(jpeg_bytes((1600, 600))), **look)
    else:
        save_look(**look)
    share_picture_png(make_session(title="Play afternoon", place="Community hall", is_example=True))
    stems = stems_of(drawn)
    assert stems.pop("Sonnenberg") == "literata"  # the plate or the club block
    assert stems.pop("Play afternoon") == "literata"
    # The tile, when, place, example badge, sign-up and link stay in the text font.
    assert "Community hall" in stems and "Sign up now" in stems and len(stems) >= 7
    assert set(stems.values()) == {"figtree"}


def test_the_share_picture_takes_both_fonts_from_the_files(monkeypatch):
    save_look(font="modern", heading_font="classic")
    calls = []
    real = share_picture._font
    monkeypatch.setattr(share_picture, "_font", lambda *args: calls.append(args) or real(*args))
    share_picture_png(make_session(title="Play afternoon"))
    assert {call[0] for call in calls} == {"figtree", "literata"}


def test_the_share_picture_changes_with_the_heading_font_alone():
    session = make_session(title="Play afternoon")
    save_look(font="modern")
    same = share_picture_png(session)
    save_look(font="modern", heading_font="classic")
    classic = share_picture_png(session)
    assert classic != same
    # Standard headings draw with Figtree, as Standard does: as Modern alone.
    save_look(font="modern", heading_font="standard")
    assert share_picture_png(session) == same


def test_the_share_picture_cleans_the_title_and_club_for_the_heading_font(settings, drawn):
    settings.LANGUAGE_CODE = "en"
    save_look(font="modern", heading_font="classic", club_name="Ŧəĸ Club")
    share_picture_png(make_session(title=LITERATA_ONLY, place="Hall Ŧ"))
    stems = stems_of(drawn)
    assert stems["Ŧəĸ Club"] == "literata" and stems[LITERATA_ONLY] == "literata"
    assert stems["Hall"] == "figtree"  # the place is cleaned for the text font


def test_the_share_picture_helpers_default_the_heading_font_to_the_text_font():
    texts = share_picture.texts_for(make_session(title=LITERATA_ONLY), "figtree")
    assert texts.title == "Ŋ"
    texts = share_picture.texts_for(make_session(title=LITERATA_ONLY), "figtree", heading_stem="literata")
    assert texts.title == LITERATA_ONLY
    assert share_picture.layout(texts, "figtree") == share_picture.layout(texts, "figtree", "figtree")


def test_the_link_card_draws_the_club_and_the_title_in_the_heading_font(settings, drawn):
    settings.LANGUAGE_CODE = "en"
    theme = save_look(font="modern", heading_font="classic", club_name="Sonnenberg Families")
    link_card.picture(make_session(title="Play afternoon", place="Community hall", is_example=True), theme, None)
    stems = stems_of(drawn)
    assert stems.pop("Sonnenberg Families") == "literata"
    assert stems.pop("Play afternoon") == "literata"
    assert "Example" in stems and len(stems) >= 5  # the tile, the time line and the badge
    assert set(stems.values()) == {"figtree"}


def test_the_link_card_changes_with_the_heading_font_alone():
    session = make_session(title="Play afternoon")
    same = link_card.draw(session, save_look(font="modern"), None)
    assert link_card.draw(session, save_look(font="modern", heading_font="classic"), None) != same
    assert link_card.draw(session, save_look(font="modern", heading_font="standard"), None) == same


def test_the_link_card_judges_the_title_with_the_heading_font():
    session = make_session(title=LITERATA_ONLY)
    assert not link_card.card_can_show(session, save_look(font="modern"))
    assert link_card.card_can_show(session, save_look(font="modern", heading_font="classic"))
    assert not link_card.card_can_show(session, save_look(font="classic", heading_font="modern"))


def test_the_icon_letter_is_drawn_in_the_heading_font(monkeypatch):
    stems = []
    real = icons.letter_tile
    monkeypatch.setattr(icons, "letter_tile", lambda letter, stem, *rest: stems.append(stem) or real(letter, stem, *rest))
    render_icon(save_look(font="modern", heading_font="classic"), None, "apple")
    render_icon(save_look(font="classic", heading_font="same"), None, "apple")
    assert stems == ["literata", "literata"]


def test_the_icons_change_with_the_heading_font_alone_but_not_with_a_logo():
    same = render_icon(save_look(font="modern", club_name="Sonnenberg"), None, "icon-512")
    assert render_icon(save_look(font="modern", heading_font="classic"), None, "icon-512") != same
    assert render_icon(save_look(font="modern", heading_font="standard"), None, "icon-512") == same
    from tests.test_home_screen import logo_bytes

    logo = logo_bytes()
    assert render_icon(save_look(font="modern"), logo, "icon-512") == render_icon(
        save_look(font="modern", heading_font="classic"), logo, "icon-512")


def test_a_saved_heading_font_gives_new_icon_and_card_addresses():
    """No new cache key is needed: the addresses carry the saved look's version (§8.5)."""
    from signups.pictures import card_version
    from theming.icons import icons_version

    session = make_session()
    before = save_look(font="modern")
    after = save_look(font="modern", heading_font="classic")
    assert icons_version(after) != icons_version(before)
    assert card_version(session, after) != card_version(session, before)


# --- the editor (Rulings 319-321, §8.9-8.11) ---------------------------------------------

from datetime import timedelta  # noqa: E402
from html import unescape as html_unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, PREVIEW_URL, form_data  # noqa: E402
from tests.test_earlier_looks import MODERN, entries, labels, row_buttons  # noqa: E402
from tests.test_earlier_looks import BASE as LOOK_BASE  # noqa: E402
from tests.test_earlier_looks import page as editor_page  # noqa: E402
from tests.test_first_steps import card, progress, save_appearance  # noqa: E402
from theming.presets import PRESETS  # noqa: E402

SCRIPT = (ROOT / "theming/static/theming/appearance-admin.js").read_text(encoding="utf-8")
# Round 95's «own» is always there; without a file it is hidden and says so (Rulings 5029, 5061b).
OPTIONS = [("same", "Same as the text"), ("standard", "Standard"), ("rounded", "Rounded"),
           ("classic", "Classic"), ("modern", "Modern"), ("legible", "Easy to read"),
           ("own", "Your own font (none uploaded)")]


def editor(client):
    return client.get(CHANGE_URL, **EN).content.decode()


def test_the_editor_shows_the_field_right_after_the_font(admin_client):
    """Cards since round 94 (Rulings 4932, 4943): the label names the group, which the help
    describes; «Your own font» a hidden card without a file."""
    from tests.test_choice_cards import cards_of, field_names, group_of

    html = editor(admin_client)
    names = field_names(html)
    start = names.index("font")
    # Round 36: "Letters"; round 88's headings' style right after the font for them (Ruling 4342), round
    # 95's upload between them (Ruling 5028).
    assert names[start:start + 5] == ["font", "heading_font", "heading_font_upload", "heading_style", "text_size"]
    assert re.search(r'<label[^>]*id="id_heading_font_label"[^>]*>Font for headings:</label>', html)
    head, cards = group_of(html, "heading_font")
    assert cards_of(html, "heading_font") == (
        [*OPTIONS[:-1], ("own", "Your own font (none uploaded)")], "same")  # no file
    assert '<label class="look-choice" hidden><input type="radio" name="heading_font" value="own"' in cards
    assert 'aria-describedby="id_heading_font_helptext"' in head
    assert HELP in html


def test_the_font_select_offers_the_same_names_in_the_same_order(admin_client):
    from tests.test_choice_cards import cards_of  # cards since round 94 (Ruling 4932)

    assert cards_of(editor(admin_client), "font")[0] == OPTIONS[1:-1]


def test_save_reload_and_one_spelling(admin_client):
    assert admin_client.post(CHANGE_URL, form_data(font="modern", heading_font="classic")).status_code == 302
    assert Appearance.objects.values_list("font", "heading_font").get() == ("modern", "classic")
    from tests.test_choice_cards import cards_of  # cards since round 94 (Ruling 4932)

    assert cards_of(editor(admin_client), "heading_font")[1] == "classic"
    assert admin_client.post(CHANGE_URL, form_data(font="classic", heading_font="classic")).status_code == 302
    assert Appearance.objects.values_list("font", "heading_font").get() == ("classic", "same")


def test_an_unknown_heading_font_is_refused(admin_client):
    set_appearance(heading_font="classic", font="modern")
    response = admin_client.post(CHANGE_URL, form_data(font="modern", heading_font="comic"), **EN)
    assert response.status_code == 200 and "Select a valid choice." in response.content.decode()
    assert Appearance.objects.get().heading_font == "classic"


def preview(client, **params):
    return client.get(PREVIEW_URL, params).content.decode()


def test_the_preview_follows_the_unsaved_heading_font(admin_client):
    from theming.admin import _CHOICES

    assert _CHOICES["heading_font"] == ["same", *Appearance.Font.values, "own"]  # "own" last (Ruling 5030)
    set_appearance(font="modern", heading_font="same")
    html = preview(admin_client, font="modern", heading_font="classic")
    assert f"--heading-font:{FONT_STACKS['classic']};" in inline_css(html)
    assert preloads(html) == [latin("modern"), latin("classic")]
    # The text font as heading font, "same", an unknown value or none: no heading font of its own.
    for params in ({"heading_font": "modern"}, {"heading_font": "same"}, {"heading_font": "</style>"}, {}):
        html = preview(admin_client, font="modern", **params)
        assert "--heading-font" not in inline_css(html) and preloads(html) == [latin("modern")]
    # Classic text with Classic headings in the form is "same": a later font follows it.
    html = preview(admin_client, font="rounded", heading_font="rounded", mode="dark")
    assert "--heading-font" not in inline_css(html)
    assert Appearance.objects.get().heading_font == "same"  # nothing saved


def test_an_unknown_value_keeps_the_saved_heading_font_in_the_preview(admin_client):
    set_appearance(font="modern", heading_font="classic")
    assert f"--heading-font:{FONT_STACKS['classic']};" in inline_css(preview(admin_client, heading_font="x"))


def test_the_previews_open_with_the_saved_heading_font(admin_client):
    set_appearance(font="modern", heading_font="classic")
    sources = [html_unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', editor(admin_client))]
    assert len(sources) == 3
    assert all(parse_qs(urlsplit(src).query)["heading_font"] == ["classic"] for src in sources)


def test_the_script_sends_it_and_styles_set_it():
    assert 'const names = ["accent", "background", "font", "corners", "header"];' in SCRIPT
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in SCRIPT
    # The looks drive the preview's parameters, the listeners and the buttons' loop.
    assert "new URLSearchParams(looks.map((name) => [name, fields[name].value]))" in SCRIPT
    assert "form.addEventListener(type, (e) => looks.includes(e.target.name) && reloadSoon());" in SCRIPT  # Ruling 4922: on the form, as a radio group has no listeners
    assert "for (const name of looks) {\n          const value = button.dataset[name];" in SCRIPT


def test_ready_made_styles_set_their_own_font_for_headings(admin_client):
    # Round 29 (Ruling 329): the old six set "same", the three two-font styles their own.
    assert [preset["heading_font"] == "same" for preset in PRESETS] == [True] * 6 + [False] * 3
    set_appearance(font="modern", heading_font="classic")
    html = editor(admin_client)
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    buttons = re.findall(r'<button type="button" class="appearance-preset"[^>]*>', ready_made)
    assert len(buttons) == len(PRESETS)
    assert all('data-font="' in button for button in buttons)
    assert [re.search(r'data-heading_font="([^"]*)"', button).group(1) for button in buttons] == [
        preset["heading_font"] for preset in PRESETS]
    # Right after the font, as in the form.
    assert all(button.index("data-font=") < button.index("data-heading_font=") < button.index("data-corners=")
               for button in buttons)


# earlier looks (Ruling 320, §8.10)

def test_a_heading_font_change_alone_records_the_old_look(admin_client):
    admin_client.post(CHANGE_URL, form_data(heading_font="classic"))
    assert entries() == [LOOK_BASE]
    admin_client.post(CHANGE_URL, form_data())  # back to "same": the Classic headings are kept
    assert entries() == [{**LOOK_BASE, "heading_font": "classic"}]


def test_the_other_spelling_records_nothing(admin_client):
    set_appearance(font="classic")
    admin_client.post(CHANGE_URL, form_data(font="classic", heading_font="classic"))
    admin_client.post(CHANGE_URL, form_data(font="classic", heading_font="same"))
    assert EarlierLook.objects.count() == 0


def test_an_earlier_look_button_carries_and_names_its_heading_font(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "heading_font": "classic"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=1))
    first, second = row_buttons(editor_page(admin_client))
    assert 'data-heading_font="classic"' in first and 'data-heading_font="same"' in second
    assert first.index("data-font=") < first.index("data-heading_font=") < first.index("data-corners=")
    # Named where it differs from the saved look, after the header and the font (Ruling 4810, round 93).
    assert labels(admin_client) == ["Headings: Classic", "Round corners"]


def test_the_heading_font_is_named_only_where_it_differs(admin_client):
    set_appearance(**{**MODERN, "heading_font": "classic"})
    EarlierLook.objects.create(**{**MODERN, "heading_font": "classic", "corners": "round"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Round corners"]  # Ruling 4810


def test_it_comes_before_the_second_colour(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "heading_font": "rounded", "second_colour": "#e07a2e"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Headings: Rounded · Second colour #E07A2E"]  # Ruling 4810


@pytest.mark.parametrize("heading,label", [
    ("standard", "Headings: Standard"), ("rounded", "Headings: Rounded"), ("classic", "Headings: Classic"),
    ("legible", "Headings: Easy to read"), ("own", "Headings: Your own font"),  # Ruling 5033
    ("comic", "comic"),  # a value from a newer version, as stored
])
def test_each_heading_font_has_its_label(admin_client, heading, label):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "heading_font": heading}, used_until=timezone.now())
    assert labels(admin_client) == [label]  # only what differs from the saved look (Ruling 4810)


def test_seven_labels_in_the_context_of_earlier_looks():
    from theming.admin import _HEADING_FONT_LABELS

    with translation.override("en"):
        assert {key: str(label) for key, label in _HEADING_FONT_LABELS.items()} == {
            "same": "Same font for headings", "standard": "Headings: Standard",
            "rounded": "Headings: Rounded", "classic": "Headings: Classic",
            "modern": "Headings: Modern", "legible": "Headings: Easy to read",
            "own": "Headings: Your own font",  # round 95 (Ruling 5033)
        }


def test_an_entry_in_the_other_spelling_reads_as_same(admin_client):
    set_appearance(**MODERN)
    entry = EarlierLook.objects.create(**{**MODERN, "font": "classic", "corners": "round"},
                                       used_until=timezone.now())
    EarlierLook.objects.filter(pk=entry.pk).update(heading_font="classic")  # written outside save()
    assert labels(admin_client) == ["Font: Classic · Round corners"]  # no heading named: Ruling 4810
    (button,) = row_buttons(editor_page(admin_client))
    assert 'data-heading_font="same"' in button


def test_a_ready_made_look_with_a_heading_font_is_not_the_style(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**LOOK_BASE, used_until=now)  # Forest exactly
    EarlierLook.objects.create(**{**LOOK_BASE, "heading_font": "classic"}, used_until=now - timedelta(hours=1))
    # Ruling 350: a style's name includes its heading font, so no heading part follows it.
    assert labels(admin_client) == [
        "Forest",
        # What differs from the saved look (Ruling 4810), two settings and the rest (Ruling 4863).
        "Light header · Font: Standard · and 1 more setting",
    ]


# first steps (§8.11)

def test_the_first_steps_look_step_does_not_count_it(admin_client):
    save_appearance(heading_font="classic")
    assert progress(card(admin_client)) == ("0", "3")
    save_appearance(heading_font="classic", corners="round")
    assert progress(card(admin_client)) == ("1", "3")
