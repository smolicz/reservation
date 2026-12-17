"""Round 96, loose ends («Lose Enden»): Rulings 5101-5108; the builder check's 5121-5137 bind
over them, the main session's 5140-5142 over both; what the build decided is 5160a-; the review's
rulings are 5161a-5161e, and what the fix decided is 5162a-.

docs/superpowers/specs/2026-12-17-loose-ends-design.md

The harness (5106) has its own file, tests/test_true_width.py.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_organisers_pages_tidy import needs_chromium, site

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


# --- task 2: the capacity bar in forced colours (Rulings 5101, 5127) -----------------------------

from tests.test_button_style import FORCED_VISIT  # noqa: E402

# Every capacity bar on the page as Chromium draws it, and what Highlight and CanvasText are in
# the system's colours: a probe that keeps its own (Ruling 5127).
BARS_FORCED = r"""() => {
  const probe = document.createElement("span");
  probe.style.cssText = "color: CanvasText; background: Highlight; forced-color-adjust: none";
  document.body.append(probe);
  const system = getComputedStyle(probe);
  const out = {
    forced: matchMedia("(forced-colors: active)").matches,
    highlight: system.backgroundColor, canvasText: system.color,
    families: [...document.querySelectorAll(".bar")].map((bar) => {
      const s = getComputedStyle(bar);
      return { kind: bar.className, fill: getComputedStyle(bar, "::before").backgroundColor,
               outline: [s.outlineStyle, s.outlineWidth, s.outlineColor], height: bar.getBoundingClientRect().height };
    }),
    admin: [...document.querySelectorAll(".cu-bar > span, .fs-bar > span")].map((fill) => {
      const s = getComputedStyle(fill.parentElement);
      return { kind: fill.parentElement.className, fill: getComputedStyle(fill).backgroundColor,
               border: [s.borderTopStyle, s.borderTopWidth, s.borderTopColor] };
    }),
  };
  probe.remove();
  return out;
}"""


def in_forced_colours(sites, visits) -> list:
    """What each visit found, each page in forced colours in the scheme the visit names."""
    out = subprocess.run(["node", "-e", FORCED_VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def the_three_states():
    """A session with room (3 of 15), one with few places left (4 of 7) and a full one (7 of 7)."""
    room = make_session(title="Basteln", max_people=15)
    make_signup(room, adults=2, children=1)
    few = make_session(title="Waldtag", max_people=7)
    make_signup(few, adults=2, children=2)
    full = make_session(title="Kinderflohmarkt", max_people=7)
    make_signup(full, adults=3, children=4)
    return {"room": room, "few": few, "full": full}


@needs_chromium
def test_in_forced_colours_the_families_bar_keeps_its_edge_and_a_highlight_fill(client):
    """Ruling 5101: in the system's light and dark colours, the bar on the session page with room,
    with few places left and full is outlined 1 px in CanvasText and filled in Highlight; before,
    it had no edge and its fill was Canvas, so it disappeared."""
    sessions = the_three_states()
    sites, visits = {}, []
    for state, session in sessions.items():
        url = reverse("session_detail", args=[session.public_id])
        sites[state] = site(client, [url])
        visits += [{"site": state, "url": url, "width": 390, "scheme": scheme, "measure": BARS_FORCED}
                   for scheme in ("light", "dark")]
    for visit, seen in zip(visits, in_forced_colours(sites, visits), strict=True):
        where = (visit["site"], visit["scheme"])
        assert seen["forced"] and len(seen["families"]) == 1, where
        (bar,) = seen["families"]
        assert bar["kind"] == {"room": "bar", "few": "bar is-few", "full": "bar is-full"}[visit["site"]], where
        assert bar["fill"] == seen["highlight"], (where, bar, seen["highlight"])
        assert bar["outline"] == ["solid", "1px", seen["canvasText"]], (where, bar)
        assert bar["height"] > 0, where


@needs_chromium
def test_in_forced_colours_the_admin_bars_fill_in_highlight(admin_client):
    """Ruling 5101: «Coming up» (room, few, full and an empty one), «First steps» and the sessions
    list: every bar keeps its 1 px CanvasText border and fills in Highlight, not Canvas."""
    the_three_states()
    make_session(title="Leer", max_people=10)
    cache.clear()
    urls = ["/admin/", reverse("admin:signups_session_changelist")]
    sites = {"admin": site(admin_client, urls)}
    visits = [{"site": "admin", "url": url, "width": 390, "scheme": scheme, "measure": BARS_FORCED}
              for url in urls for scheme in ("light", "dark")]
    for visit, seen in zip(visits, in_forced_colours(sites, visits), strict=True):
        where = (visit["url"], visit["scheme"])
        kinds = sorted(bar["kind"] for bar in seen["admin"])
        if visit["url"] == "/admin/":
            assert kinds == ["cu-bar", "cu-bar", "cu-bar gl-few", "cu-bar gl-full", "fs-bar"], (where, kinds)
        else:
            assert kinds == ["cu-bar", "cu-bar", "cu-bar gl-few", "cu-bar gl-full"], (where, kinds)
        for bar in seen["admin"]:
            assert bar["fill"] == seen["highlight"], (where, bar, seen["highlight"])
            assert bar["border"] == ["solid", "1px", seen["canvasText"]], (where, bar)


FORCED_BLOCK = """/* Forced colours (Ruling 5101): the bar keeps an edge and its fill in the system's own colours. */
@media (forced-colors: active) {
  .bar { outline: 1px solid CanvasText; }
  .bar[class]::before { background: Highlight; }
}
"""


def test_the_forced_rules_come_last_and_hold_only_the_edge_and_the_fill():
    """The forced block comes last in status.css and holds only the edge and the fill; the
    admin's rule sits in admin-glance's own forced block (Ruling 5101)."""
    from tests.test_card_style import rules

    css = (ROOT / "signups/static/signups/status.css").read_text(encoding="utf-8")
    forced = [(head, body) for where, head, body in rules(css) if where == ("@media (forced-colors: active)",)]
    assert forced == [(".bar", [("outline", "1px solid CanvasText")]),
                      (".bar[class]::before", [("background", "Highlight")])]
    # Last in the sheet, so its fill wins over .bar.is-few::before and .bar.is-full::before.
    assert css[css.index("/* Forced colours"):] == FORCED_BLOCK
    glance = (ROOT / "signups/static/signups/admin-glance.css").read_text(encoding="utf-8")
    assert glance.count("@media (forced-colors:active)") == 1
    assert re.search(r"@media \(forced-colors:active\)\{[^@]*\.cu-bar\[class\] span,\.first-steps \.fs-bar\[class\] span"
                     r"\{background:Highlight\}", glance)


# --- task 3: a party bigger than the whole session (Rulings 5103, 5128-5131) ---------------------

from django.core import mail  # noqa: E402

from signups import services  # noqa: E402

FORM = {"name": "Anna", "email": "anna@example.ch", "website": ""}
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
SEVEN = "This session has 7 places in all. Please enter at most 7 people."
ONE = "This session has 1 place in all. Please enter at most 1 person."
NOT_YET = "Not confirmed yet. Please open the confirmation link in the email we sent you."
NUMBER_ONE = "You are number 1 on the waiting list."
CALENDAR = "Add to calendar"
CONFIRM_BUTTON = re.compile(r'<form class="way-on" method="post" action="(/m/[^"]+/)"><input type="hidden" '
                            r'name="csrfmiddlewaretoken" value="[^"]*"><button type="submit" name="action" '
                            r'value="confirm">([^<]+)</button></form>')


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


def three_left():
    """A session of seven with four places taken: three are left."""
    session = make_session(title="Waldtag", max_people=7)
    make_signup(session, adults=2, children=2)
    return session


def sign_up(client, session, **numbers):
    return client.post(reverse("session_detail", args=[session.public_id]), {**FORM, **numbers}, **EN)


def manage_url(signup):
    return reverse("manage", args=[signup.token])


def manage_page(client, signup) -> str:
    response = client.get(manage_url(signup), **EN)
    assert response.status_code == 200
    return response.content.decode()


def stored(signup) -> dict:
    """Every field of the sign-up as the database holds it."""
    return {field.name: getattr(Signup.objects.get(pk=signup.pk), field.attname) for field in Signup._meta.concrete_fields}


@pytest.mark.parametrize("max_people, adults, children, sentence", [(7, 5, 3, SEVEN), (1, 1, 1, ONE)])
def test_the_form_refuses_a_party_bigger_than_the_whole_session(client, max_people, adults, children, sentence):
    """Ruling 5103: under the numbers, in #people-error, and in the summary, linked to the adults;
    nothing is stored and no email is sent (Ruling 5129)."""
    session = make_session(max_people=max_people)
    response = sign_up(client, session, adults=adults, children=children)
    assert response.status_code == 200
    html = response.content.decode()
    assert f'<div id="people-error"><ul class="errorlist nonfield"><li>{sentence}</li></ul></div>' in html
    assert f'<li><a href="#id_adults">{sentence}</a></li>' in html
    adults_field = re.search(r'<input type="number" name="adults"[^>]*>', html).group(0)
    assert 'aria-describedby="people-error"' in adults_field
    assert not Signup.objects.exists() and not mail.outbox


def test_the_form_gives_the_same_answer_to_a_known_address_and_the_honeypot(client):
    """The refusal rests on the public maximum alone (Ruling 5129)."""
    session = three_left()
    make_signup(session, email="anna@example.ch", status=Signup.Status.PENDING, adults=1, children=0)
    pages = []
    for changes in ({}, {"email": "new@example.ch"}, {"website": "https://spam.example"}):
        response = sign_up(client, session, adults=5, children=3, **changes)
        assert response.status_code == 200
        pages.append(response.content.decode().count(SEVEN))
    assert pages == [2, 2, 2] and not mail.outbox


def test_only_a_party_bigger_than_the_whole_session_is_refused(client):
    """Ruling 5129: the sum of two valid numbers against a set maximum; the whole session still
    signs up (and waits, as before), a number out of range gets its own error only, a session
    without a maximum and the editor's preview (no session) count nothing."""
    from signups.forms import SignupForm

    session = three_left()
    assert sign_up(client, session, adults=4, children=4).status_code == 200
    sent = reverse("signup_sent", args=[session.public_id])
    assert sign_up(client, session, adults=4, children=3, email="b@example.ch").url == sent + "?wait=7"
    assert sign_up(client, session, adults=2, children=1, email="c@example.ch").url == sent
    html = sign_up(client, session, adults=99, children=3).content.decode()
    assert "Please enter a number from 0 to" in html and "in all" not in html
    assert sign_up(client, make_session(max_people=None), adults=9, children=9).status_code == 302
    assert SignupForm({**FORM, "adults": 9, "children": 9}).is_valid()


def test_a_pending_party_cannot_grow_past_the_whole_session(client):
    """Ruling 5103: as a waiting party (4461g); shrinking is always allowed (Ruling 5131). Its page
    names the maximum, as the sign-up form does (Ruling 5161d)."""
    session = three_left()
    party = make_signup(session, status=Signup.Status.PENDING, adults=2, children=1)
    with pytest.raises(services.NotEnoughPlaces):
        services.change_numbers(party, 5, 3)
    response = client.post(manage_url(party), {"action": "update", "adults": 5, "children": 3}, **EN)
    assert f"<span>{SEVEN}</span>" in response.content.decode()
    assert (Signup.objects.get(pk=party.pk).adults, Signup.objects.get(pk=party.pk).children) == (2, 1)
    services.change_numbers(party, 4, 3)  # the whole session: allowed, it may wait
    assert Signup.objects.get(pk=party.pk).party_size == 7


@pytest.mark.parametrize("status", [Signup.Status.PENDING, Signup.Status.WAITING])
def test_the_confirmation_link_of_a_party_too_big_opens_its_page_and_changes_nothing(client, status):
    """Ruling 5103: a pending 4+4 and a waiting 5+3 (the maximum lowered since) on a session of
    seven: the link answers 302 to the sign-up's page, for GET and HEAD alike."""
    session = three_left()
    adults, children = (4, 4) if status == Signup.Status.PENDING else (5, 3)
    party = make_signup(session, status=status, adults=adults, children=children)
    before = stored(party)
    for method in (client.get, client.head):
        response = method(reverse("confirm", args=[party.token]), **EN)
        assert response.status_code == 302 and response.url == manage_url(party)
    assert stored(party) == before


def test_the_confirmation_page_lost_its_full_branches():
    """Ruling 5130: with the waiting list, «full» means a party too big and nothing else, and that
    now goes to its page."""
    template = (ROOT / "signups/templates/signups/confirm_result.html").read_text(encoding="utf-8")
    assert 'outcome == "full"' not in template
    assert "This session is full" not in template and "Unfortunately there are not enough places" not in template


def test_the_page_of_a_pending_party_too_big_says_how_many_places_there_are(client):
    """Ruling 5103: the sentence in place of «Not confirmed yet…», no «Add to calendar», no button.
    Only a pending or waiting party, only while the page can be changed."""
    from datetime import timedelta

    from django.utils import timezone

    session = three_left()
    party = make_signup(session, status=Signup.Status.PENDING, adults=4, children=4)
    html = manage_page(client, party)
    status = html[html.index('<div class="status">'):html.index("</div>", html.index('<div class="status">'))]
    assert 'class="chip status-pending"' in status and f"<p>{SEVEN}</p>" in status
    assert NOT_YET not in html and CALENDAR not in html and 'value="confirm"' not in html
    assert "Waiting list ·" not in html
    for status in (Signup.Status.CONFIRMED, Signup.Status.CANCELLED):
        assert SEVEN not in manage_page(client, make_signup(session, status=status, adults=4, children=4)), status
    started = make_session(max_people=7, starts_at=timezone.now() - timedelta(minutes=5))
    assert SEVEN not in manage_page(client, make_signup(started, status=Signup.Status.PENDING, adults=4, children=4))


def test_the_page_of_a_waiting_party_too_big_promises_no_place(client):
    """Ruling 5128: the sentence replaces «You are number 1…»: move_up skips this party for good.
    The chip, the name and the numbers stay."""
    session = three_left()
    party = make_signup(session, status=Signup.Status.WAITING, name="Lea", adults=5, children=3)
    html = manage_page(client, party)
    status = html[html.index('<div class="status">'):html.index("</div>", html.index('<div class="status">'))]
    assert 'class="chip status-waiting"' in status and "<p>Lea</p>" in status and "5 adults" in status
    assert f"<p>{SEVEN}</p>" in status and NUMBER_ONE not in html and CALENDAR not in html


def test_fewer_people_bring_the_button_back(client):
    """Ruling 5103: the numbers form is the way on; once the party fits, round 89's button is back."""
    session = three_left()
    party = make_signup(session, status=Signup.Status.PENDING, adults=4, children=4)
    html = manage_page(client, party)
    assert CONFIRM_BUTTON.findall(html) == [] and SEVEN in html
    response = client.post(manage_url(party), {"action": "update", "adults": 2, "children": 1}, **EN)
    assert response.status_code == 302
    html = manage_page(client, party)
    assert CONFIRM_BUTTON.findall(html) == [(manage_url(party), "Confirm sign-up")]
    assert SEVEN not in html and CALENDAR in html


def test_the_readme_and_the_modules_guide_say_it():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert ("A party larger than the whole session cannot sign up: the form says how many places the session "
            "has. If the maximum is lowered below a party that has signed up, its confirmation link opens its "
            "page, which says the same and lets it change the numbers.") in " ".join(readme.split())
    assert "the full and closed pages stay quiet" not in " ".join(readme.split())
    modules = (ROOT / "docs/modules.md").read_text(encoding="utf-8")
    assert ("A party bigger than the whole session still gets `FULL`, and the page then opens the sign-up's own "
            "page.") in " ".join(modules.split())


# --- task 4: the sheet's Copy under its code (Rulings 5104, 5133, 5161e) -------------------------

from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_look_on_one_sheet import WORST, on_sheet  # noqa: E402

# Each small swatch's Copy, its code and its line; every Copy shown, its edges, its word's and its
# swatch's right edge (Ruling 5161e); and whether the page scrolls sideways.
SUB_COPIES = r"""() => {
  const box = (el) => el.getBoundingClientRect();
  const word = (el) => { const range = document.createRange(); range.selectNodeContents(el); return range.getBoundingClientRect(); };
  return {
    width: innerWidth,
    subs: [...document.querySelectorAll(".sub")].map((dd) => {
      const copy = dd.querySelector(".copy"), code = dd.querySelector("code");
      return { shown: !copy.hidden && box(copy).width > 0, copyTop: box(copy).top, copyLeft: box(copy).left,
               copyHeight: box(copy).height, codeBottom: box(code).bottom, codeHeight: box(code).height,
               ddLeft: box(dd).left };
    }),
    copies: [...document.querySelectorAll(".copy")].filter((copy) => !copy.hidden).map((copy) => ({
      copy: copy.dataset.copy, left: box(copy).left, right: box(copy).right, wordLeft: word(copy).left,
      wordRight: word(copy).right, swatchRight: box(copy.closest(".swatch")).right })),
    scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth,
  };
}"""
# Only the glow has small swatches (Ruling 5133); with the second header, outlined buttons and
# always dark too, the sheet is at its fullest; round 86's worst case adds other fonts.
SUB_LOOKS = {
    "glow": {"background": "glow"},
    "glow and more": {"background": "glow", "header": "second", "second_colour": "#1d3557", "buttons": "outlined",
                      "dark_mode": "on"},
    "worst": WORST,
}
EVERY_8_PX = list(range(320, 1281, 8))


@needs_chromium
@pytest.mark.parametrize("language", ["en", "de"])
@pytest.mark.parametrize("look", SUB_LOOKS)
def test_on_the_sheet_a_small_swatchs_copy_sits_under_its_code(admin_client, look, language):
    """Ruling 5104: from 320 to 1280 px, every 8 px, the glow's Copy stands at the left of its line,
    under its code, 44 px high; the code keeps to one line and nothing scrolls sideways. Copy
    buttons show only where there is a clipboard (Ruling 5133). Every Copy, «Kopieren» too, ends
    inside its swatch with its word clear of its line, and the sheet still prints on one A4 page
    (Ruling 5161e)."""
    set_appearance(**SUB_LOOKS[look])
    url = "/admin/theming/appearance/sheet/"
    screen, paper = on_sheet(admin_client, [
        {"width": 320, "url": url, "clipboard": True, "measure": SUB_COPIES, "widths": EVERY_8_PX},
        {"width": 1280, "url": url, "print": True}], {"HTTP_ACCEPT_LANGUAGE": language})
    assert [seen["width"] for seen in screen["across"]] == EVERY_8_PX
    for seen in screen["across"]:
        where = (look, language, seen["width"])
        shown = [sub for sub in seen["subs"] if sub["shown"]]
        assert len(shown) >= 2, (where, seen)
        for sub in shown:
            assert sub["copyTop"] >= sub["codeBottom"], (where, sub)
            assert abs(sub["copyLeft"] - sub["ddLeft"]) <= 1, (where, sub)
            assert sub["copyHeight"] >= 44 and sub["codeHeight"] < 24, (where, sub)
        assert len(seen["copies"]) > len(shown), where
        for copy in seen["copies"]:
            assert copy["right"] <= copy["swatchRight"] + .5, (where, copy)
            assert copy["wordLeft"] >= copy["left"] + 4 and copy["wordRight"] <= copy["right"] - 4, (where, copy)
        assert seen["scrollWidth"] <= seen["clientWidth"], where
    assert paper["pages"] == 1 and paper["copy"] == "none", (look, language)


# --- task 5: the bar's comment says «fixed» (Rulings 5105, 5134) ---------------------------------

SESSION_DETAIL = ROOT / "signups/templates/signups/session_detail.html"
BAR_COMMENT = ("{# The sign-up bar: open or full, never in the preview (Rulings 627, 722); on narrow screens it is "
               "fixed at the screen's foot while the form is still below (Rulings 4606, 4661b). Its dot keeps with "
               "what follows (Rulings 2930, 2952f). #}")


def test_the_bars_comment_says_it_is_fixed():
    """Since round 91 the bar is position: fixed, not sticky (Ruling 5105); the template keeps its
    lines and the comment renders nothing."""
    source = SESSION_DETAIL.read_text(encoding="utf-8")
    assert "sticks" not in source
    (line,) = [line for line in source.splitlines() if "The sign-up bar:" in line]
    assert line.startswith(BAR_COMMENT + "{% if show_signup_bar %}")
    assert source.count("\n") == 89


# --- task 6: Django's lists, 24 px filter links and an underlined total (Rulings 5107, 5135) -----

from django.templatetags.static import static  # noqa: E402

from tests.test_organisers_pages_tidy import in_chromium  # noqa: E402

LISTS_CSS = ROOT / "theming/static/theming/admin-lists.css"
LISTS_LINK = f'<link rel="stylesheet" href="{static("theming/admin-lists.css")}">'
GLANCE_LINK = f'<link rel="stylesheet" href="{static("signups/admin-glance.css")}">'


def head(admin_client, url) -> str:
    response = admin_client.get(url, **EN)
    assert response.status_code == 200, url
    html = response.content.decode()
    return html[:html.index("</head>")]


def a_session_with_signups():
    session = make_session(title="Basteln", max_people=7)
    make_signup(session, name="Anna")
    make_signup(session, status=Signup.Status.PENDING, name="Ben")
    return session


def test_every_list_links_the_sheet_after_djangos_own(admin_client):
    """Ruling 5107: theming's change_list.html extends Django's, so every list has it: users, groups,
    categories, sign-ups and sessions, and their popups."""
    a_session_with_signups()
    lists = ["/admin/auth/user/", "/admin/auth/group/", reverse("admin:signups_category_changelist"),
             reverse("admin:signups_signup_changelist"), reverse("admin:signups_session_changelist")]
    for url in lists + [lists[0] + "?_popup=1&_to_field=id", lists[-1] + "?_popup=1&_to_field=id"]:
        top = head(admin_client, url)
        assert top.count(LISTS_LINK) == 1, url
        assert top.index(static("admin/css/changelists.css")) < top.index(LISTS_LINK), url
        assert top.index(LISTS_LINK) < top.index(static("admin/css/responsive.css")), url
    # Pages that are not lists do not: the start page, a change and an add page, the attendance
    # list and the appearance (Ruling 5135).
    session = make_session()
    for url in ("/admin/", reverse("admin:signups_session_change", args=[session.pk]),
                reverse("admin:signups_session_add"), reverse("admin:signups_session_attendance", args=[session.pk]),
                "/admin/theming/appearance/1/change/"):
        assert "admin-lists.css" not in head(admin_client, url), url


def test_the_glance_sheet_comes_after_it_and_before_djangos_responsive_one(admin_client):
    """Ruling 5135: changelists.css, admin-lists.css, admin-glance.css, responsive.css."""
    a_session_with_signups()
    for url in (reverse("admin:signups_session_changelist"), reverse("admin:signups_signup_changelist")):
        top = head(admin_client, url)
        assert top.index(LISTS_LINK) < top.index(GLANCE_LINK) < top.index(static("admin/css/responsive.css")), url


def test_the_sheet_holds_the_two_rules_within_its_cap():
    css = LISTS_CSS.read_text(encoding="utf-8")
    assert 0 < LISTS_CSS.stat().st_size <= 300  # Ruling 5107
    rules = re.sub(r"/\*.*?\*/", "", css, flags=re.S).split()
    assert rules == ["#changelist-filter", "a{display:flex;align-items:center;min-height:24px;background-position-y:center}",
                     "#changelist-search", ".quiet", "a{text-decoration:underline}"]


# Every filter link drawn, its text and height; the eye of «Show counts» or «Hide counts»; the
# «N total» link's line.
LIST_TARGETS = r"""() => {
  const filter = [...document.querySelectorAll("#changelist-filter a")].filter((a) => a.getBoundingClientRect().width > 0);
  const total = document.querySelector("#changelist-search .quiet a");
  return {
    links: filter.map((a) => [a.textContent.trim(), a.getBoundingClientRect().height]),
    eyes: [...document.querySelectorAll("#changelist-filter :is(.viewlink, .hidelink)")].map((a) => getComputedStyle(a).backgroundPositionY),
    total: total && getComputedStyle(total).textDecorationLine,
    sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""


@needs_chromium
def test_in_chromium_every_filter_link_is_24_px_high_and_the_total_is_underlined(admin_client):
    """Ruling 5107 (WCAG 2.5.8 and 1.4.1): at 390 and 1280 px, on the sessions, sign-ups and users
    lists, searched, every filter link is at least 24 px high, the eye beside «Show counts» sits
    in the middle of its line (Ruling 5135) and the «N total» link is underlined: Django shows it
    when the search leaves out some rows."""
    from django.contrib.auth.models import User

    a_session_with_signups()
    make_session(title="Waldtag")
    User.objects.create_user("helper", "helper@example.ch", "x", is_staff=True)
    urls = [reverse("admin:signups_session_changelist") + "?q=Basteln",
            reverse("admin:signups_signup_changelist") + "?q=Anna", "/admin/auth/user/?q=admin"]
    sites = {"admin": site(admin_client, urls)}
    visits = [{"site": "admin", "url": url, "width": width, "measure": LIST_TARGETS} for url in urls for width in (390, 1280)]
    for visit, seen in zip(visits, in_chromium(sites, visits), strict=True):
        where = (visit["url"], visit["width"])
        assert len(seen["links"]) >= 4 and all(height >= 24 for _text, height in seen["links"]), (where, seen["links"])
        assert seen["eyes"] == ["50%"], (where, seen["eyes"])
        assert seen["total"] == "underline", where


# --- the review (Rulings 5161a, 5161d, 5161e) ----------------------------------------------------

from signups import messages  # noqa: E402
from tests.test_email_html import Tags  # noqa: E402

# The words of «My sign-ups» in each language: the sentence, the button of a party too big, and a
# party that fits, its state and its button; the waiting list's number and button. The German is
# the catalogue's (Ruling 5132; «Change the numbers» is the page's heading).
MY_SIGNUPS_WORDS = {
    "en": {"sentence": SEVEN, "change": "Change the numbers", "not_yet": "Not confirmed yet",
           "confirm": "Confirm sign-up", "number": "On the waiting list:", "leave": "Change or leave the waiting list"},
    "de": {"sentence": "Dieser Anlass hat insgesamt 7 Plätze. Bitte geben Sie höchstens 7 Personen an.",
           "change": "Personenzahl ändern", "not_yet": "Noch nicht bestätigt", "confirm": "Anmeldung bestätigen",
           "number": "Auf der Warteliste:", "leave": "Ändern oder von der Warteliste abmelden"},
}


@pytest.mark.parametrize("language", ["en", "de"])
def test_my_signups_sends_a_party_too_big_to_its_page(settings, language):
    """Ruling 5161a: a pending 4+4 and a waiting 5+3 on a session of seven. In both parts of the
    email each says how many places the session has, and its button, «Change the numbers», opens
    its own page: no confirmation link that only redirects, no number on a list it never leaves.
    A party that fits keeps its entry."""
    session = three_left()
    pending = make_signup(session, status=Signup.Status.PENDING, adults=4, children=4)
    waiting = make_signup(session, status=Signup.Status.WAITING, adults=5, children=3)
    fits = make_signup(session, status=Signup.Status.PENDING, adults=2, children=1)
    message = messages.build_my_signups([pending, waiting, fits], 0, language)
    words = MY_SIGNUPS_WORDS[language]
    pages = [settings.SITE_URL + manage_url(party) for party in (pending, waiting)]
    confirm = settings.SITE_URL + reverse("confirm", args=[fits.token])
    buttons = [(button["href"], button["text"].strip()) for button in Tags(message.html).buttons()]
    assert buttons == [(pages[0], words["change"]), (pages[1], words["change"]), (confirm, words["confirm"])]
    for page in pages:
        assert f"{words['sentence']}\n{words['change']}: {page}\n" in message.body
    assert f"{words['not_yet']}\n{words['confirm']}: {confirm}\n" in message.body
    assert message.html.count(f">{words['sentence']}</p>") == 2
    for part in (message.body, message.html):
        assert part.count(words["sentence"]) == 2 and part.count(words["not_yet"]) == 1, language
        assert words["number"] not in part and words["leave"] not in part, language


@pytest.mark.parametrize("status", [Signup.Status.PENDING, Signup.Status.WAITING])
def test_a_party_growing_past_the_whole_session_on_its_page_is_told_how_many_places_there_are(client, status):
    """Ruling 5161d: a pending or waiting 2+1 asking for 5+3 on a session of seven gets the sign-up
    form's sentence, not «not enough places left», and keeps its numbers."""
    party = make_signup(three_left(), status=status, adults=2, children=1)
    before = stored(party)
    response = client.post(manage_url(party), {"action": "update", "adults": 5, "children": 3}, **EN)
    html = response.content.decode()
    assert response.status_code == 200 and html.count(f"<span>{SEVEN}</span>") == 1
    assert "There are not enough places left" not in html
    assert stored(party) == before


def test_a_confirmed_party_growing_past_the_places_left_keeps_todays_words(client):
    """Ruling 5161d: growing past the places left says so, as before. A confirmed party is only ever
    refused for the places left, also past the whole session (Ruling 5162a)."""
    party = make_signup(three_left(), adults=1, children=0)
    for adults, children in ((2, 2), (5, 3)):
        response = client.post(manage_url(party), {"action": "update", "adults": adults, "children": children}, **EN)
        html = response.content.decode()
        assert "<span>There are not enough places left for that many people.</span>" in html, (adults, children)
        assert SEVEN not in html, (adults, children)
