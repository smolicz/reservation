"""Emails: the plain-text part stays as it is; the HTML part wears the club's colours."""
import datetime as dt
import zoneinfo

import pytest

from signups import messages
from signups.models import Session, Signup

pytestmark = pytest.mark.django_db

ZURICH = zoneinfo.ZoneInfo("Europe/Zurich")
KINDS = (
    messages.CONFIRM, messages.MANAGE_LINK, messages.SESSION_CHANGED, messages.SESSION_CANCELLED,
    messages.MOVED_UP, messages.REMINDER, messages.NOTE,
)
# What an organiser writes to the families (round 22); only NOTE reads it.
DEFAULT_NOTE = "Please bring indoor shoes.\nWe meet at the back entrance."


def build(kind, signup):
    return messages.build_message(kind, signup, note=DEFAULT_NOTE)


@pytest.fixture
def english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"  # the golden texts are in Swiss time
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


def fixed_signup(**overrides) -> Signup:
    starts = dt.datetime(2027, 3, 6, 14, 0, tzinfo=ZURICH)
    session = Session.objects.create(
        public_id="golden1", title="Play afternoon", place="Community hall",
        starts_at=starts, ends_at=starts + dt.timedelta(hours=2), fee_text="CHF 5 per family",
    )
    values = {"name": "Anna", "email": "anna@example.ch", "adults": 1, "children": 2,
              "token": "golden-token"}
    values.update(overrides)
    return Signup.objects.create(session=session, **values)


MAPS_SEARCH = "https://www.google.com/maps/search/?api=1&"

FACTS = (
    "Play afternoon\n"
    "When: Saturday, March 6, 2027, 14:00–16:00\n"
    "Where: Community hall\n"
    "Map: https://www.google.com/maps/search/?api=1&query=Community%20hall\n"
    "Admission fee: CHF 5 per family\n"
)
# A cancelled session needs no directions.
CANCELLED_FACTS = FACTS.replace(
    "Map: https://www.google.com/maps/search/?api=1&query=Community%20hall\n", ""
)

GOLDEN = {
    messages.CONFIRM: (
        "Please confirm your sign-up: Play afternoon",
        "Hello Anna,\n"
        "\n"
        "Please confirm your sign-up by opening this link:\n"
        "https://club.example/c/golden-token/\n"
        "\n"
        + FACTS +
        "\n"
        "Your sign-up: 1 adult ·\u00a02 children\n"  # as on the site (Ruling 3603)
        "\n"
        "If your plans change, deregister or change the numbers here:\n"
        "https://club.example/m/golden-token/\n"
        "\n"
        "Please note: deregistering less than 24 hours before the start, "
        "or not turning up, is recorded.\n"
        "\n"
        "If you did not sign up, you can ignore this email.\n"
        "\n"
        "Family Club\n",
    ),
    messages.MANAGE_LINK: (
        "Your sign-up: Play afternoon",
        "Hello Anna,\n"
        "\n"
        "You are already on the list for this session. "
        "View, change or cancel your sign-up here:\n"
        "https://club.example/m/golden-token/\n"
        "\n"
        + FACTS +
        "\n"
        "Family Club\n",
    ),
    messages.SESSION_CHANGED: (
        "Changed: Play afternoon",
        "Hello Anna,\n"
        "\n"
        "The time or place of a session you signed up for has changed. The new details:\n"
        "\n"
        + FACTS +
        "\n"
        "If this no longer suits you, deregister or change the numbers here:\n"
        "https://club.example/m/golden-token/\n"
        "\n"
        "Family Club\n",
    ),
    messages.SESSION_CANCELLED: (
        "Cancelled: Play afternoon",
        "Hello Anna,\n"
        "\n"
        "Unfortunately this session will not take place:\n"
        "\n"
        + CANCELLED_FACTS +
        "\n"
        "You do not need to do anything.\n"
        "\n"
        "Family Club\n",
    ),
    messages.MOVED_UP: (
        "You have a place: Play afternoon",
        "Hello Anna,\n"
        "\n"
        "A place has become free and it is yours: you are now signed up for this session.\n"
        "\n"
        + FACTS +
        "\n"
        "Your sign-up: 1 adult ·\u00a02 children\n"  # as on the site (Ruling 3603)
        "\n"
        "If you cannot come after all, please deregister so the next family can have the place:\n"
        "https://club.example/m/golden-token/\n"
        "\n"
        "Please note: deregistering less than 24 hours before the start, "
        "or not turning up, is recorded.\n"
        "\n"
        "Family Club\n",
    ),
    messages.REMINDER: (
        "Reminder: Play afternoon",
        "Hello Anna,\n"
        "\n"
        "A reminder: you have a place in this session.\n"
        "\n"
        + FACTS +
        "\n"
        "Your sign-up: 1 adult ·\u00a02 children\n"  # as on the site (Ruling 3603)
        "\n"
        "If you cannot come, please deregister by Friday, March 5, 2027, 14:00, "
        "so the next family can have the place:\n"
        "https://club.example/m/golden-token/\n"
        "\n"
        "Please note: deregistering less than 24 hours before the start, "
        "or not turning up, is recorded.\n"
        "\n"
        "Family Club\n",
    ),
    messages.NOTE: (
        "Note about «Play afternoon»",
        "Hello Anna,\n"
        "\n"
        "A note from Family Club about «Play afternoon»:\n"
        "\n"
        "Please bring indoor shoes.\n"
        "We meet at the back entrance.\n"
        "\n"
        + FACTS +
        "\n"
        "Manage my sign-up:\n"
        "https://club.example/m/golden-token/\n"
        "\n"
        "Family Club\n",
    ),
}


@pytest.mark.parametrize("kind", KINDS)
def test_text_part_is_unchanged(english, kind):
    signup = fixed_signup()
    if kind == messages.SESSION_CANCELLED:  # the real flow sets this before sending
        Session.objects.filter(pk=signup.session.pk).update(cancelled_at=dt.datetime.now(dt.UTC))
        signup.refresh_from_db()
    message = build(kind, signup)
    assert (message.subject, message.body) == GOLDEN[kind]


# --- The HTML part -----------------------------------------------------------

from html.parser import HTMLParser  # noqa: E402

from django.core import mail  # noqa: E402

from modules.notifications import EmailNotifier, Message, Notifier  # noqa: E402
from signups.links import signup_urls  # noqa: E402
from theming.models import Appearance  # noqa: E402
from theming.palette import contrast  # noqa: E402
from theming.theme import current_theme  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10
HOSTILE = '<script>alert(1)</script> & "Co"'


class Tags(HTMLParser):
    """Collects tags and their attributes; links also get their text."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tags, self.links, self._link = [], [], None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "a":
            self._link = {**attrs, "text": ""}
            self.links.append(self._link)

    def handle_endtag(self, tag):
        if tag == "a":
            self._link = None

    def handle_data(self, data):
        if self._link is not None:
            self._link["text"] += data

    def all(self, name):
        return [attrs for tag, attrs in self.tags if tag == name]

    def buttons(self):
        """Links styled as the bulletproof button (padded block in the accent cell)."""
        return [link for link in self.links if "display:inline-block" in link.get("style", "")]


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()


def html_of(kind, signup=None):
    return build(kind, signup or fixed_signup()).html


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_has_an_html_document(english, kind):
    html = html_of(kind)
    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="en">' in html
    assert '<meta name="color-scheme" content="light">' in html
    assert "<title>" + GOLDEN[kind][0] + "</title>" in html
    assert len(html.encode()) < 30_000


def test_html_language_follows_the_installation(settings):
    settings.LANGUAGE_CODE = "de"
    assert '<html lang="de">' in html_of(messages.CONFIRM)


@pytest.mark.parametrize("kind", KINDS)
def test_every_table_is_presentational(english, kind):
    tables = Tags(html_of(kind)).all("table")
    assert tables and all(t.get("role") == "presentation" for t in tables)


@pytest.mark.parametrize("kind", KINDS)
def test_links_point_only_at_the_site(english, kind):
    tags = Tags(html_of(kind))
    # The "Open map" link is the one way out: it leads to Google Maps and loads nothing.
    links = [a["href"] for a in tags.all("a") if not a["href"].startswith(MAPS_SEARCH)]
    urls = links + [i["src"] for i in tags.all("img")]
    assert all(url.startswith("https://club.example/") for url in urls)


def test_confirm_button_goes_to_the_confirm_link(english):
    signup = fixed_signup()
    urls = signup_urls(signup)
    html = html_of(messages.CONFIRM, signup)
    assert html.count(f'href="{urls.confirm}"') == 1
    [button] = Tags(html).buttons()
    assert button["href"] == urls.confirm
    assert button["text"].strip() == "Confirm sign-up"
    assert f'href="{urls.manage}"' in html


@pytest.mark.parametrize("kind", [messages.MANAGE_LINK, messages.SESSION_CHANGED, messages.NOTE])
def test_manage_button_goes_to_the_manage_link(english, kind):
    signup = fixed_signup()
    [button] = Tags(html_of(kind, signup)).buttons()
    assert button["href"] == signup_urls(signup).manage
    assert button["text"].strip() == "Manage my sign-up"


def test_moved_up_button_goes_to_the_manage_link(english):
    signup = fixed_signup()
    [button] = Tags(html_of(messages.MOVED_UP, signup)).buttons()
    assert button["href"] == signup_urls(signup).manage
    assert button["text"].strip() == "Change or deregister"


def test_cancelled_email_has_no_button(english):
    html = html_of(messages.SESSION_CANCELLED)
    assert Tags(html).buttons() == []
    assert f"background:{current_theme().light.accent}" not in html  # no accent-filled cell


def test_confirm_html_has_the_same_sentences(english):
    html = html_of(messages.CONFIRM)
    for sentence in (
        "Hello Anna,",
        "Please confirm your sign-up by opening this link:",
        "Play afternoon",
        "Saturday, March 6, 2027, 14:00–16:00",
        "Community hall",
        "CHF 5 per family",
        "1 adult ·\u00a02 children",  # as on the site (Ruling 3603)
        "If your plans change, deregister or change the numbers here:",
        "Change or deregister",
        "Please note: deregistering less than 24 hours before the start, or not turning up, is recorded.",
        "If you did not sign up, you can ignore this email.",
        "Family Club",
        "You are receiving this email because this address was used to sign up for Play afternoon.",
    ):
        assert sentence in html, sentence
    body = html[html.index("</div>"):]  # after the hidden preview line
    order = [body.index(s) for s in (
        "Hello Anna,", "Confirm sign-up", "Community hall", "Change or deregister",
        "Please note:", "You are receiving",
    )]
    assert order == sorted(order)


def test_moved_up_html_has_the_same_sentences(english):
    html = html_of(messages.MOVED_UP)
    for sentence in (
        "Hello Anna,",
        "A place has become free and it is yours: you are now signed up for this session.",
        "Play afternoon",
        "Community hall",
        "1 adult ·\u00a02 children",  # as on the site (Ruling 3603)
        "If you cannot come after all, please deregister so the next family can have the place:",
        "Please note: deregistering less than 24 hours before the start, or not turning up, is recorded.",
        "You are receiving this email because this address was used to sign up for Play afternoon.",
    ):
        assert sentence in html, sentence
    body = html[html.index("</div>"):]  # after the hidden preview line
    order = [body.index(s) for s in (
        "Hello Anna,", "A place has become free", "Community hall", "If you cannot come",
        "Change or deregister", "Please note:", "You are receiving",
    )]
    assert order == sorted(order)


def test_reminder_button_goes_to_the_manage_link(english):
    signup = fixed_signup()
    [button] = Tags(html_of(messages.REMINDER, signup)).buttons()
    assert button["href"] == signup_urls(signup).manage
    assert button["text"].strip() == "Change or deregister"


def test_reminder_html_has_the_same_sentences(english):
    html = html_of(messages.REMINDER)
    for sentence in (
        "Hello Anna,",
        "A reminder: you have a place in this session.",
        "Play afternoon",
        "Community hall",
        "1 adult ·\u00a02 children",  # as on the site (Ruling 3603)
        "If you cannot come, please deregister by Friday, March 5, 2027, 14:00, "
        "so the next family can have the place:",
        "Please note: deregistering less than 24 hours before the start, or not turning up, is recorded.",
        "You are receiving this email because this address was used to sign up for Play afternoon.",
    ):
        assert sentence in html, sentence
    body = html[html.index("</div>"):]  # after the hidden preview line
    order = [body.index(s) for s in (
        "Hello Anna,", "A reminder: you have a place", "Community hall", "If you cannot come",
        "Change or deregister", "Please note:", "You are receiving",
    )]
    assert order == sorted(order)


@pytest.mark.parametrize("kind,phrases", [
    (messages.MANAGE_LINK, [
        "You are already on the list for this session. View, change or cancel your sign-up here:",
    ]),
    (messages.SESSION_CHANGED, [
        "The time or place of a session you signed up for has changed. The new details:",
        "If this no longer suits you, deregister or change the numbers here:",
    ]),
    (messages.SESSION_CANCELLED, [
        "Unfortunately this session will not take place:",
        "You do not need to do anything.",
    ]),
    (messages.NOTE, [
        "A note from Family Club about «Play afternoon»:",
        "Please bring indoor shoes.<br>We meet at the back entrance.",
    ]),
])
def test_other_kinds_have_their_sentences(english, kind, phrases):
    html = html_of(kind)
    for phrase in phrases + ["Hello Anna,", "Community hall", "Family Club", "You are receiving"]:
        assert phrase in html, phrase
    assert "1 adult" not in html  # only the confirmation states the party size


@pytest.mark.parametrize("language, line", [
    ("en", "1 adult ·\u00a02 children"),
    ("de", "1 Erwachsener ·\u00a02 Kinder"),
])
@pytest.mark.parametrize("kind", [messages.CONFIRM, messages.MOVED_UP, messages.REMINDER])
def test_the_party_lines_dot_keeps_with_what_follows(english, kind, language, line):
    """Ruling 2952f: in the HTML part the dot of the party line keeps a no-break space after it
    (Ruling 2930). Since round 81 the line is the site's words in a value row of its own (Ruling
    3603), from signups/_people.html, which carries the no-break character after its dot: the
    text part says the same line (Ruling 3650h), and no filter is needed (Ruling 3653b)."""
    english.LANGUAGE_CODE = language
    message = build(kind, fixed_signup())
    assert message.html.count(">" + line + "</td></tr>") == 1
    assert line + "\n" in message.body


def test_fee_row_only_with_a_fee(english):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session.pk).update(fee_text="")
    signup.refresh_from_db()
    assert "Admission fee" not in html_of(messages.CONFIRM, signup)


@pytest.mark.parametrize("kind", KINDS)
def test_free_text_is_escaped(english, kind):
    set_appearance(club_name=HOSTILE)
    signup = fixed_signup(name=HOSTILE)
    Session.objects.filter(pk=signup.session.pk).update(title=HOSTILE, place=HOSTILE, fee_text=HOSTILE)
    signup.refresh_from_db()
    message = build(kind, signup)
    assert "<script>" not in message.html
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;Co&quot;" in message.html
    assert HOSTILE in message.body  # the text part stays unescaped


def test_club_colour_is_used(english):
    set_appearance(accent="#a23b72")
    html = html_of(messages.CONFIRM)
    light = current_theme().light
    assert "#a23b72" in html
    assert f"background:{light.accent}" in html and f"color:{light.on_accent}" in html
    assert f"color:{light.link}" in html


def test_pale_club_colour_keeps_a_visible_button(english):
    set_appearance(accent="#f8c8dc")
    light = current_theme().light
    html = html_of(messages.CONFIRM)
    assert contrast(light.on_accent, light.accent) >= 4.5
    assert contrast(light.edge, light.card) >= 3
    assert f"background:{light.accent};border:2px solid {light.edge};" in html


def test_no_logo_means_club_name_as_text(english):
    html = html_of(messages.CONFIRM)
    assert "<img" not in html
    assert "Family Club" in html


def test_logo_is_absolute_with_the_club_name_as_alt(english):
    set_appearance(logo=PNG, logo_type="image/png", club_name="Turnverein")
    version = current_theme().version
    [img] = Tags(html_of(messages.CONFIRM)).all("img")
    assert img["src"] == f"https://club.example/brand/logo?v={version}"
    assert img["alt"] == "Turnverein"


def test_email_notifier_sends_both_parts(english):
    signup = fixed_signup()
    message = messages.build_message(messages.CONFIRM, signup)
    EmailNotifier().send(signup, message)
    [sent] = mail.outbox
    assert sent.body == message.body
    assert [(content, mimetype) for content, mimetype in sent.alternatives] == [
        (message.html, "text/html")
    ]


def test_message_without_html_is_sent_as_text_only(english):
    signup = fixed_signup()
    EmailNotifier().send(signup, Message("confirm", "Subject", "Body\n"))
    [sent] = mail.outbox
    assert sent.body == "Body\n" and not getattr(sent, "alternatives", [])


def test_notifiers_written_for_three_fields_still_work(english):
    seen = []

    class OldNotifier(Notifier):
        def send(self, signup, message):
            rebuilt = Message(message.kind, message.subject, message.body)
            seen.append((rebuilt.kind, rebuilt.subject, rebuilt.body, rebuilt.html))

    signup = fixed_signup()
    OldNotifier().send(signup, messages.build_message(messages.CONFIRM, signup))
    assert seen == [("confirm", *GOLDEN[messages.CONFIRM], "")]


WHEN_AND_WHERE = "Saturday, March 6, 2027, 14:00–16:00 · Community hall"


def preheader_of(html):
    start = html.index('<div style="display:none;')
    return html[html.index(">", start) + 1:html.index("</div>", start)]


@pytest.mark.parametrize("kind,expected", [
    (messages.CONFIRM, WHEN_AND_WHERE),
    (messages.MANAGE_LINK, WHEN_AND_WHERE),
    (messages.SESSION_CHANGED, "New details: " + WHEN_AND_WHERE),
    (messages.SESSION_CANCELLED, WHEN_AND_WHERE),
    (messages.MOVED_UP, WHEN_AND_WHERE),
    (messages.REMINDER, WHEN_AND_WHERE),
    # The note says why the family gets this email; the facts follow inside.
    (messages.NOTE, "Please bring indoor shoes. We meet at the back entrance."),
])
def test_preview_line_adds_when_and_where_instead_of_repeating_the_subject(english, kind, expected):
    html = html_of(kind)
    assert preheader_of(html) == expected
    assert "mso-hide:all" in html[:html.index("</div>")]  # hidden in classic Outlook too


def test_preview_line_escapes_the_place(english):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session.pk).update(place=HOSTILE)
    signup.refresh_from_db()
    assert preheader_of(html_of(messages.CONFIRM, signup)).endswith(
        "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;Co&quot;"
    )


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_external_and_no_style_sheets(english, kind):
    html = html_of(kind).lower()
    for banned in ("<style", "<link", "url(", "@import", "<script"):
        assert banned not in html, banned


def test_card_is_capped_at_600_px_also_in_classic_outlook(english):
    html = html_of(messages.CONFIRM)
    assert "max-width:600px" in html
    assert '<!--[if mso]><table role="presentation" width="600" align="center"' in html
    assert html.count("<!--[if mso]>") == 2


def test_button_keeps_its_padding_in_classic_outlook(english):
    assert "mso-padding-alt:12px 22px" in html_of(messages.CONFIRM)


@pytest.mark.parametrize("font,first", [
    ("standard", '"Segoe UI"'), ("rounded", '"Segoe UI"'), ("classic", "Georgia"),
    ("modern", '"Segoe UI"'), ("legible", "Verdana"),
])
def test_email_fonts_name_a_font_classic_outlook_knows_first(english, font, first):
    set_appearance(font=font)
    html = html_of(messages.CONFIRM).replace("&quot;", '"')
    assert f"font-family:{first}," in html
    assert "font-family:system-ui" not in html and "font-family:ui-" not in html


def test_wide_logo_shrinks_to_fit_narrow_screens(english):
    set_appearance(logo=PNG, logo_type="image/png")
    [img] = Tags(html_of(messages.CONFIRM)).all("img")
    assert "max-width:100%" in img["style"]
