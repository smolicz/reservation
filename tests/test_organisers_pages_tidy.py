"""Round 76, the organiser's pages, tidy (Rulings 3101-3110, builder check 3121-3131).

docs/superpowers/specs/2026-12-17-the-organisers-pages-tidy-design.md
"""
import re

import pytest
from django.urls import reverse

from tests.factories import make_session
from tests.test_plain_words import HELP_RULE, TOOLS_RULE, site_style

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def page(client, url, headers=EN):
    response = client.get(url, **headers)
    assert response.status_code == 200, url
    return response.content.decode()


# ---- task 1: the tools row, sentence case, the header logo (Rulings 3121, 3130, 3131) ----

# Ruling 3121: from 768 px, where Django floats the tools up over the subtitle, they get a
# row of their own under the title and subtitle, right-aligned and wrapping.
TOOLS_ROW_RULE = (
    "@media (min-width:768px){"
    "#content-main>.object-tools{float:none;position:static;display:flex;flex-wrap:wrap;"
    "justify-content:flex-end;gap:6px;margin:0 0 1rem;padding:0}"
    "#content-main>.object-tools li{float:none;height:auto;margin:0}}"
)
# Ruling 3131 (and 3150a: the save button's selector outweighs forms.css, which comes later).
SENTENCE_CASE_RULE = (
    "form .submit-row input.default,.object-tools a:link,.object-tools a:visited"
    "{text-transform:none;letter-spacing:0}"
    ".object-tools a:link,.object-tools a:visited{font-size:.8125rem}"
)
# Ruling 3130: the logo 40 px high on a white plate, as the families' coloured header has it.
LOGO_RULE = (
    "#site-name img{block-size:40px;inline-size:auto;max-inline-size:100%;"
    "background:#fff;padding:4px;border-radius:8px}"
)


def admin_pages():
    session = make_session(title="Wintertreff im Wald mit Punsch, Geschichten am Feuer und Laternenspaziergang")
    return [
        reverse("admin:index"),
        reverse("admin:signups_session_changelist"),
        reverse("admin:signups_session_change", args=[session.pk]),
        reverse("admin:signups_session_attendance", args=[session.pk]),
        reverse("admin:signups_signup_changelist"),
        reverse("admin:signups_category_changelist"),
        "/admin/theming/appearance/1/change/",
    ]


@pytest.mark.parametrize("rule", [TOOLS_ROW_RULE, SENTENCE_CASE_RULE, LOGO_RULE])
def test_the_new_shared_rules_stand_before_the_help_rule_on_every_admin_page(admin_client, rule):
    for url in admin_pages():
        style = site_style(page(admin_client, url))
        assert rule in style, url
        assert style.index(rule) < style.index(HELP_RULE), url
        assert style.endswith(HELP_RULE + TOOLS_RULE), url  # the pinned tail (Rulings 821, 822)


def test_the_tools_row_comes_after_the_title_and_the_subtitle(admin_client):
    """In the page's order the title and the session's title come first, then the tools, so
    the row in normal flow sits under them (Ruling 3101)."""
    s = make_session(title="Wintertreff im Wald mit Punsch, Geschichten am Feuer und Laternenspaziergang")
    html = page(admin_client, reverse("admin:signups_session_change", args=[s.pk]))
    h2 = html.index("<h2>Wintertreff im Wald mit Punsch, Geschichten am Feuer und Laternenspaziergang (")
    assert html.index("<h1>") < h2 < html.index('<ul class="object-tools">')


def test_the_header_logo_is_40px_high(admin_client):
    from theming.models import Appearance
    from theming.theme import current_theme

    appearance = Appearance.load()
    appearance.logo = b"\x89PNG\r\n\x1a\n" + b"0" * 10
    appearance.logo_type = "image/png"
    appearance.save()
    html = page(admin_client, reverse("admin:index"))
    assert f'<img src="{current_theme().logo_url}" alt="" height="40">' in html
    assert 'height="32"' not in html
    # The name stays beside the logo, in the same link.
    assert re.search(r'<div id="site-name"><a href="/admin/"><img [^>]+>[^<]+</a></div>', html)


# ---- task 2: one way to the attendance list (Rulings 3102, 3122) ----

def object_tools(html) -> str:
    tools = html[html.index('<ul class="object-tools">'):]
    return tools[: tools.index("</ul>")]


def test_the_attendance_list_is_offered_once_in_the_card(admin_client):
    s = make_session(title="Forest afternoon")
    attendance = reverse("admin:signups_session_attendance", args=[s.pk])
    html = page(admin_client, reverse("admin:signups_session_change", args=[s.pk]))
    assert "Print attendance list" not in html
    assert attendance not in object_tools(html)
    assert html.count(f'href="{attendance}"') == 1
    card = html[html.index('<div class="gl-jobs">'):]
    assert f'<a href="{attendance}">Attendance list</a>' in card[: card.index("</div>")]


# ---- task 3: the sign-ups of a session fit the page (Rulings 3103, 3123) ----

# Ruling 3123 as built (3150e, 3150f): measured in Chromium, it fits at 1280 px with the menu
# open in English and in German, the answer column included.
SIGNUPS_FIT_RULE = (
    "@media (min-width:768px){"
    "#signups-group td input:not([type=checkbox]),#signups-group td select,#signups-group td textarea"
    "{box-sizing:border-box}"
    "#signups-group thead th:not(.original){padding:5px 4px;white-space:normal}"
    "#signups-group .form-row td:not(.original){padding-inline:4px}"
    "#signups-group .field-name input{width:9rem}"
    "#signups-group .field-email input{width:9.5rem}"
    "#signups-group .field-adults input,#signups-group .field-children input{width:3.25rem}"
    "#signups-group .field-status select{width:7rem}"
    "#signups-group .field-answer textarea{width:100%;min-width:5rem}}"
)


def session_styles(html) -> str:
    return "".join(re.findall(r"<style>(.*?)</style>", html, re.S))


@pytest.mark.parametrize("question", ["", "What do you bring?"])
def test_the_signup_table_is_sized_to_fit_from_768px(admin_client, question):
    """CSS only: the widgets' markup is as it was (Ruling 3123). Below 768 px nothing changes."""
    from tests.factories import make_signup

    s = make_session(question=question)
    make_signup(s, answer="Cake" if question else "")
    html = page(admin_client, reverse("admin:signups_session_change", args=[s.pk]))
    css = session_styles(html)
    assert css.count(SIGNUPS_FIT_RULE) == 1
    # Django's own rules for the hidden first column and a saved row's 2em top are not
    # overridden: only the other cells' sides are set (Ruling 3150e).
    assert "#signups-group td{" not in css and "#signups-group thead th{" not in css
    assert "padding-top" not in SIGNUPS_FIT_RULE and "padding:8px" not in SIGNUPS_FIT_RULE
    assert '<input type="number" name="signups-0-adults" value="1" class="vIntegerField"' in html
    assert ('<input type="text" name="signups-0-name" value="' in html
            and 'class="vTextField" maxlength="200"' in html)
    # The add page's table, empty until «Add another sign-up», too (Ruling 3150d).
    assert SIGNUPS_FIT_RULE in session_styles(page(admin_client, reverse("admin:signups_session_add")))
