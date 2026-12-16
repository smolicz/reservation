"""Round 28: a font for headings (Rulings 311-322, §8)."""
import importlib

import pytest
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
        "heading_font": "same", "corners": "soft", "header": "light", "pattern": "none",
        "layout": "list", "dark_mode": "auto"}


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
    field = Appearance._meta.get_field("heading_font")
    assert (field.max_length, field.default) == (10, "same")
    assert Appearance.HeadingFont.values == ["same", *Appearance.Font.values] == ["same", *FONTS]
    assert [value for value, _label in field.choices] == ["same", *FONTS]
    with translation.override("en"):
        assert str(field.verbose_name) == "Font for headings"
        assert str(field.help_text) == HELP
        labels = [str(label) for label in Appearance.HeadingFont.labels]
        assert labels == ["Same as the text", *(str(label) for label in Appearance.Font.labels)]
        assert labels[1:] == ["Standard", "Rounded", "Classic", "Modern", "Easy to read"]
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
                    "header", "pattern", "layout", "dark_mode")
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


# --- the theme, the CSS and the files (Rulings 313-315, 317, §8.1-8.4, 8.6) -------------

import re  # noqa: E402
from pathlib import Path  # noqa: E402

from django.templatetags.static import static  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import make_session  # noqa: E402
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
    assert all(inline_css(html) == DEFAULT_CSS for html in member_pages(client))
    set_appearance(**SUNNY)
    assert all(inline_css(html) == SUNNY_LIGHT_ONLY for html in member_pages(client))
    assert "--heading-font" not in current_theme().css_for_mode("dark")


@pytest.mark.parametrize("font", FONTS)
def test_the_text_font_as_heading_font_changes_nothing(font):
    set_appearance(font=font, heading_font="same")
    before = current_theme()
    Appearance.objects.update(heading_font=font)  # the other spelling, written outside save()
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


@pytest.mark.parametrize("font", ["standard", "classic", "legible"])
def test_with_same_every_email_is_byte_for_byte_as_before(mail_settings, font):
    set_appearance(font=font, heading_font="same")
    signup = fixed_signup()
    found = {kind: hashlib.sha256(email_html(kind, signup).encode()).hexdigest()[:16] for kind in KINDS}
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
