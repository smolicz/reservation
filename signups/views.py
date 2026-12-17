import re
from datetime import timedelta
from email.utils import parseaddr

from django.conf import settings
from django.db.models import F, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, HttpResponseNotModified, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.cache import patch_cache_control
from django.utils.formats import date_format
from django.utils.http import parse_etags, url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _, pgettext
from django.views.decorators.http import require_http_methods, require_safe

from modules.loader import get_identity, get_payments
from modules.notifications import NotificationError
from signups import dates, link_card, mine, ratelimit, services
from signups.forms import ManageForm, MySignupsForm, NumbersForm, SignupForm, too_many
from signups.calendar import club_ics, session_ics
from signups.categories import any_mark, category_for_feed, drawn_labels, home_filter
from signups.links import club_calendar_links, signup_urls
from signups.pictures import card_url, card_version, picture_url, picture_version
from signups.models import Session, SessionPicture, Signup
from signups.month import month_overview
from signups.spotlight import pick_spotlight
from signups.templatetags.daywords import time_range_plain
from theming.models import Appearance
from theming.theme import club_name, current_theme


def _session_state(session, now) -> str:
    if session.is_cancelled:
        return "cancelled"
    if session.ends_at <= now:  # it has taken place (Ruling 277)
        return "over"
    if session.has_started(now):
        return "closed"
    if session.places_left() == 0:
        return "full"
    return "open"


def _capacity(session) -> dict:
    """Places taken by confirmed sign-ups and how full the bar is (0–100).

    Both are None when the session has no maximum. Organisers can add people
    beyond the maximum, so the bar is capped at 100.
    """
    if session.max_people is None:
        return {"places_taken": None, "capacity_percent": None}
    taken = sum(session.headcount())
    return {
        "places_taken": taken,
        "capacity_percent": min(100, taken * 100 // session.max_people),
    }


def upcoming_sessions(now, limit=None):
    """The home page's list: ``(session, places_left)`` for upcoming sessions, in one query
    plus one for their categories.

    With ``limit`` the database returns only that many (the editor's preview shows three)."""
    # The confirmed headcount is summed in the database.
    sessions = (
        Session.objects.filter(ends_at__gte=now, cancelled_at__isnull=True)
        .annotate(
            confirmed_people=Coalesce(
                Sum(
                    F("signups__adults") + F("signups__children"),
                    filter=Q(signups__status=Signup.Status.CONFIRMED),
                ),
                0,
            ),
            # Picture facts only, never the bytes.
            pic_at=F("picture__updated_at"),
            pic_w=F("picture__small_width"),
            pic_h=F("picture__small_height"),
            pic_focus=F("picture__focus"),
            pic_large_w=F("picture__width"),  # for picture cards' srcset
            pic_large_h=F("picture__height"),  # the spotlight's large picture (Ruling 475)
        )
        .order_by("starts_at", "pk")  # the same start: the order they were made (Ruling 578)
        .prefetch_related("categories")  # runs after the slice below
    )
    if limit is not None:
        sessions = sessions[:limit]
    for session in sessions:
        session.month = timezone.localtime(session.starts_at).date().replace(day=1)
        if session.pic_at:
            session.pic_url = picture_url(session.public_id, "small", session.pic_at)
            session.pic_large_url = picture_url(session.public_id, "large", session.pic_at)
            session.pic_position = SessionPicture.position_of(session.pic_focus)
    # Places left only while sign-up is open: none for a session under way.
    return [
        (
            session,
            None
            if session.has_started(now) or session.max_people is None
            else max(session.max_people - session.confirmed_people, 0),
        )
        for session in sessions
    ]


def more_sessions(session, now, limit=3, categories=None, rows=None, leave_out=()):
    """Up to ``limit`` other sessions for the end of ``session``'s page (Rulings 495, 496, 519).

    Upcoming and not started yet, never the page's own; those sharing a category with it
    first, then the rest, each by start. Chosen in Python from the home page's list (one
    query plus one for the categories): a club has tens of upcoming sessions, not
    thousands. ``categories`` are the page's own when it has them loaded already.

    ``rows`` are that list when the page has fetched it already, and ``leave_out`` the
    sessions it offers elsewhere: every date of its kind when it shows «Other dates» (Ruling
    1961). Of any kind of three dates or more, only one (Ruling 1905, amending Rulings 495 and
    496): the first with a place left, else the first, placed by its own start (Ruling 3552a)."""
    if categories is None:
        categories = session.categories.all()
    if rows is None:
        rows = upcoming_sessions(now)
    own = {category.pk for category in categories}
    skip = {session.pk, *(other.pk for other in leave_out)}
    candidates = [row for row in rows if row[0].pk not in skip and not row[0].has_started(now)]
    others = [other for other, _places_left in dates.firsts_with_room(candidates)]
    # A stable sort: the same start keeps the list's order.
    others.sort(key=lambda other: (
        not any(category.pk in own for category in other.categories.all()), other.starts_at
    ))
    return others[:limit]


def home_cards(rows, now) -> tuple:
    """``(spotlight, cards)`` for the home page's ``rows``: the row in the spotlight, or None,
    and the rows that keep a card in the list below it. The editor's tip about cards without a
    picture counts these (Ruling 3352b), so the two never count differently.

    A card with further dates also gets ``all_count``, the N of its «All N dates»: what the page
    that chip leads to counts, the next date's when the card's is under way, else the card's
    own. It is counted from the rows *before* the spotlight is split off (Ruling 4661a): with the
    spotlight on a series' first date the card is the second date's, and its page counts the
    first among its other dates."""
    every = rows
    spotlight, rows = pick_spotlight(rows, now)
    # Dates of a kind share one card, formed from what the list keeps (Rulings 1902, 1904).
    cards = dates.gather(rows)
    for card, _left in cards:
        if hasattr(card, "more_dates"):
            target = card.more_dates[0][0] if card.has_started(now) else card
            card.all_count = len(dates.other_dates(target, every, now)[1])
    return spotlight, cards


@require_safe
def home(request):
    now = timezone.now()
    shown = home_filter(upcoming_sessions(now), request.GET.get("category", ""))
    # From the rows before the spotlight, so the spotlight's day leads somewhere too (Ruling
    # 912). The tick from the cached row: a plan never changes it (Ruling 900).
    overview = None
    if Appearance.load().month_overview:
        overview = month_overview(shown["sessions"], timezone.localtime(now).date())
    spotlight, shown["sessions"] = home_cards(shown["sessions"], now)
    chosen = shown["chosen_category"]
    return render(
        request,
        "signups/home.html",
        {
            **shown,
            "spotlight": spotlight,
            "overview": overview,
            "any_more_dates": any(hasattr(session, "more_dates") for session, _left in shown["sessions"]),
            "calendar_links": club_calendar_links(),
            "category_calendar_links": club_calendar_links(chosen) if chosen else None,
            # The row's chips and the labels the listed sessions draw (Rulings 2024, 2062, 2068).
            "has_signs": any_mark(shown["categories"], *(drawn_labels(row[0].categories.all(), card=True)
                                                         for row in shown["sessions"])),
        },
    )


@require_safe
def privacy(request):
    # Whom to write to (Ruling 2928): the address set for it, else the club's Email for
    # questions, else the sender, never empty.
    contact = settings.PRIVACY_CONTACT or current_theme().contact_email or settings.DEFAULT_FROM_EMAIL
    # "Club Office <office@example.ch>" links to the address and shows it all.
    address = parseaddr(contact)[1]
    return render(
        request,
        "signups/privacy.html",
        {
            "retention_days": settings.SIGNUP_RETENTION_DAYS,
            "privacy_contact": contact,
            "privacy_address": address if "@" in address else "",
        },
    )


@require_http_methods(["GET", "HEAD", "POST"])
def session_detail(request, public_id):
    session = get_object_or_404(Session, public_id=public_id)
    now = timezone.now()
    form = SignupForm(session=session)
    send_error = None
    status = 200

    if request.method == "POST" and session.is_open(now):  # open or full: both take sign-ups
        form = SignupForm(request.POST, session=session)
        if not ratelimit.allow(request):
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            sent_url = reverse("signup_sent", args=[session.public_id])
            query = []
            if form.cleaned_data.get("answer"):
                # The page says where an answer is changed, to everyone who gave one, and only
                # that one was given, never the answer: it looks the same whether or not the
                # address was signed up already (Rulings 1624, 1666).
                query.append("answered=1")
            size = form.cleaned_data["adults"] + form.cleaned_data["children"]
            if services.party_would_wait(session, size):
                # The party typed would go on the waiting list: its size, from what was typed and
                # the places left only, so the redirect is the same for a known address, a new
                # one and the honeypot; the sent page works it out again (Rulings 4401, 4422).
                query.append(f"wait={size}")
            if query:
                sent_url += "?" + "&".join(query)
            if form.cleaned_data["website"]:
                return redirect(sent_url)
            try:
                services.request_signup(
                    session,
                    name=form.cleaned_data["name"],
                    email=form.cleaned_data["email"],
                    adults=form.cleaned_data["adults"],
                    children=form.cleaned_data["children"],
                    answer=form.cleaned_data.get("answer"),  # None without a question
                )
            except NotificationError:
                send_error = _("We could not send the email. Please try again in a moment.")
            except services.SignupClosed:
                pass
            else:
                return redirect(sent_url)

    picture = SessionPicture.objects.filter(session=session).defer("large", "small").first()
    if picture:
        context_picture = {
            "picture": picture,
            "picture_small_url": picture_url(session.public_id, "small", picture.updated_at),
            "picture_large_url": picture_url(session.public_id, "large", picture.updated_at),
        }
    # The link card stands in for a picture (Ruling 178) when it can draw the title (Ruling 258).
    elif not session.is_cancelled and link_card.card_can_show(session, current_theme()):
        context_picture = _card_meta(session)
    else:
        context_picture = {}
    categories = list(session.categories.all())  # for the facts and the choice (Ruling 520)
    state = _session_state(session, timezone.now())
    rows = upcoming_sessions(now)  # once, for «Other dates» and «More sessions» (Ruling 1905)
    others, every = dates.other_dates(session, rows, now)
    # The whole kind, not only the four shown (Rulings 1961, 3423).
    more = more_sessions(session, now, categories=categories, rows=rows, leave_out=[other for other, _left in every])
    places = {other.pk: left for other, left in rows}
    context = {
        **context_picture,
        "session": session,
        "session_categories": categories,
        "other_dates": others,
        # With more than four, every one behind «All N dates» (Ruling 1963), open where the home
        # card's «+N more» asks for them all (Ruling 3452d); any other value is ignored.
        "all_other_dates": every if len(every) > len(others) else [],
        "all_dates_open": request.GET.get("dates") == "all",
        "more_sessions": more,
        # Each with its places left from the rows above, for its chips: no query (Ruling 3523).
        "more_rows": [(other, places[other.pk]) for other in more],
        "state": state,
        # The sign-up bar and its sheet: only where there is a form (Rulings 627, 630, 721).
        # The editor's preview renders the template without this view, so never there.
        "show_signup_bar": state in ("open", "full"),
        "places_left": session.places_left(),
        "moves_up": services.moves_up_automatically(),
        **_capacity(session),
        "form": form,
        "send_error": send_error,
    }
    # The facts' labels and those that «More sessions» draw, three a row (Rulings 2024, 2062, 2068).
    context["has_signs"] = any_mark(categories, *(drawn_labels(other.categories.all(), card=True)
                                                  for other in context["more_sessions"]))
    response = render(request, "signups/session_detail.html", context, status=status)
    if form.is_bound and "answer" in form.fields and (form.data.get("answer") or "").strip():
        keep_answer_from_caches(response)  # sent back with the answer in its box
    return response


def keep_answer_from_caches(response) -> None:
    """A family page that holds an answer is kept by no cache, the browser's own included,
    as the organisers' pages are (Ruling 1650g)."""
    patch_cache_control(response, private=True, no_store=True)


def _card_meta(session) -> dict:
    """The link card's address and its description for the head tags (§8.12, §8.13), in
    the installation's language as the card is: what the card shows, with "Example:"
    first for an example session (Ruling 261). Text, not pixels: not cleaned for a font."""
    start, end = timezone.localtime(session.starts_at), timezone.localtime(session.ends_at)
    with translation.override(settings.LANGUAGE_CODE):
        values = {
            "title": session.title,
            "weekday": date_format(start, "l"),
            "date": date_format(start, "DATE_FORMAT"),
            "times": time_range_plain(start, end),
            "place": session.place.strip(),
        }
        if values["place"]:
            # Translators: the description of a session's link preview picture. %(times)s is the start and the
            # end, e.g. "14:00–16:30", or "23:00–Sun 01:00" for a session that ends the next day.
            alt = pgettext("link card", "%(title)s – %(weekday)s, %(date)s, %(times)s, %(place)s")
        else:
            # Translators: the description of a session's link preview picture, without a place. %(times)s is
            # the start and the end, e.g. "14:00–16:30", or "23:00–Sun 01:00" for a session that ends the next day.
            alt = pgettext("link card", "%(title)s – %(weekday)s, %(date)s, %(times)s")
        alt %= values
        if session.is_example:
            # Translators: the description of an example session's link preview picture.
            alt = pgettext("link card", "Example: %(description)s") % {"description": alt}
    return {"card_url": card_url(session, current_theme()), "card_alt": alt}


@require_safe
def session_calendar(request, public_id):
    session = get_object_or_404(Session, public_id=public_id)
    response = HttpResponse(session_ics(session), content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{session.public_id}.ics"'
    return response


@require_safe
def club_calendar(request):
    now = timezone.now()
    newest = Session.objects.filter(ends_at__gte=now - timedelta(days=60))
    name = club_name()
    slug = request.GET.get("category", "")
    if slug:
        # One category's calendar (Rulings 380-383); an unknown one is not found, so
        # calendar apps keep what they have instead of showing nothing or everything.
        category = category_for_feed(slug)
        if category is None:
            raise Http404
        newest = newest.filter(categories=category)
        name = f"{name} – {category.name}"
    sessions = list(newest.order_by("-starts_at", "-pk")[:500])[::-1]
    with translation.override(settings.LANGUAGE_CODE):
        body = club_ics(sessions, name, now=now)
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = 'inline; filename="calendar.ics"'
    response["Cache-Control"] = "public, max-age=900"
    response["Content-Language"] = settings.LANGUAGE_CODE
    # The feed is the same in every language; drop the Vary that LocaleMiddleware adds.
    response.drop_vary = True
    return response


# The sent page's ?wait=: a party's size, up to three ASCII digits (Ruling 4422).
PARTY_SIZE = re.compile(r"[0-9]{1,3}")


@require_safe
def signup_sent(request, public_id):
    session = get_object_or_404(Session, public_id=public_id)
    answered = request.GET.get("answered") == "1"  # the form sent held an answer (Ruling 1666)
    # The flag is never trusted: the party it names must still wait now, on a session that takes
    # sign-ups. A forged one changes words for the one who typed it, never a link (Ruling 4422).
    size = request.GET.get("wait", "")
    left = (
        services.places_left_if_waiting(session, int(size))
        if PARTY_SIZE.fullmatch(size) and session.is_open()
        else None
    )
    waiting = left is not None
    context = {"session": session, "answered": answered, "waiting": waiting}
    if waiting:
        context["moves_up"] = services.moves_up_automatically()
        # The session's own chip, as its page shows it: violet only when it is full (Ruling 4561a).
        context["places_left"] = left
    return render(request, "signups/signup_sent.html", context)


def _see_my_sent() -> HttpResponseRedirect:
    """The one answer to a sent «My sign-ups»: a 303, built by hand since redirect() gives a 302."""
    response = HttpResponseRedirect(reverse("my_sent"))
    response.status_code = 303
    return response


@require_http_methods(["GET", "HEAD", "POST"])
def my_signups(request):
    """«My sign-ups» (Rulings 1202, 1220): one email with the address's sign-ups to come.

    Checked in this order: the device, the form, the honeypot, the address, then the query
    and the email. Only an invalid address comes back; everything else, known or not, the
    honeypot and either limit, is the same 303 (Ruling 1203), so the page tells nothing."""
    form = MySignupsForm()
    if request.method == "POST":
        form = MySignupsForm(request.POST)
        # 10 an hour, as the sign-up form: school and shared addresses are common (Ruling 1221).
        if not ratelimit.allow(request, limit=10, window=ratelimit.SIGNUP_WINDOW, scope="my"):
            return _see_my_sent()
        if form.is_valid():
            address = form.cleaned_data["email"]
            if not form.cleaned_data["website"] and ratelimit.allow_key(
                f"ratelimit:my-address:{mine.address_key(address)}", 3, ratelimit.SIGNUP_WINDOW
            ):
                mine.send_coming(address, timezone.now(), translation.get_language())
            return _see_my_sent()
    return render(request, "signups/my_signups.html", {"form": form})


@require_safe
def my_sent(request):
    return render(request, "signups/my_sent.html")


# How long after the place was given the same link still celebrates (Ruling 2802).
CELEBRATE_WITHIN = timedelta(minutes=10)


@require_safe
def confirm(request, token):
    signup = get_identity().resolve(token)
    if signup is None:
        raise Http404
    manage_path = reverse("manage", args=[signup.token])
    if signup.status == Signup.Status.CANCELLED:
        return redirect(manage_path)
    session = signup.session
    # Payment comes first, and only for a party that gets a place right now.
    waiting_or_pending = signup.status in (Signup.Status.PENDING, Signup.Status.WAITING)
    fits = waiting_or_pending and session.is_open() and services.fits_now(signup)
    if fits:
        checkout = get_payments().checkout_url(signup, return_url=signup_urls(signup).manage)
        if checkout:
            return redirect(checkout)
    # A place is given here only after the module said nothing is due, or when
    # payment is on arrival: a place freed since the check above is not skipped past it.
    outcome = services.confirm_signup(
        signup, waiting_list=True, give_place=fits or services.moves_up_automatically()
    )
    if outcome == services.ConfirmOutcome.FULL:
        # With the waiting list, only a party bigger than the whole session: nothing was stored,
        # and its own page says how many places there are and lets it change the numbers
        # (Rulings 5103, 5128).
        return redirect(manage_path)
    # The moment itself (Rulings 2802, 2821): this visit gave the place, or one a moment ago did
    # (a mail scanner may have opened the link first). A later visit stays quiet.
    just_now = outcome == services.ConfirmOutcome.CONFIRMED or (
        outcome == services.ConfirmOutcome.ALREADY_CONFIRMED
        and signup.confirmed_at is not None
        and signup.confirmed_at > timezone.now() - CELEBRATE_WITHIN
    )
    context = {
        "signup": signup,
        "session": session,
        "ok": outcome
        in (services.ConfirmOutcome.CONFIRMED, services.ConfirmOutcome.ALREADY_CONFIRMED),
        "outcome": "confirmed" if signup.status == Signup.Status.CONFIRMED else outcome.value,
        "manage_path": manage_path,
        "position": signup.position(),
        "moves_up": services.moves_up_automatically(),
        "celebrate": just_now and current_theme().celebrate,
    }
    return render(request, "signups/confirm_result.html", context)


def _confirms_here(signup, now=None) -> bool:
    """The manage page may confirm a pending sign-up (Rulings 4406, 4427): the session is open,
    the identity backend says its manage address carries the confirmation token, and no payment
    module asks for a checkout, which would return to this very page before it confirmed. Never
    a party bigger than the whole session, which confirm_signup answers with «full» (Ruling 4461a)."""
    return (
        signup.status == Signup.Status.PENDING
        and signup.session.is_open(now)
        and getattr(get_identity(), "manage_link_confirms", False)
        and services.moves_up_automatically()
        and not services.too_big(signup.session, signup.party_size)
    )


def _would_be_late(signup, now) -> bool:
    return bool(
        signup.status == Signup.Status.CONFIRMED
        and signup.confirmed_at
        and signup.confirmed_at < signup.session.cutoff_at <= now
    )


@require_http_methods(["GET", "HEAD", "POST"])
def manage(request, token):
    signup = get_object_or_404(Signup.objects.select_related("session"), token=token)
    session = signup.session
    error = None
    numbers = None
    confirming = False
    action = None

    if request.method == "POST" and session.is_open():
        action = request.POST.get("action")
        try:
            if action == "cancel":
                # Asked once first: without confirm=1 the page comes back with the question
                # (Rulings 603, 617). A sign-up already cancelled has nothing to ask.
                if request.POST.get("confirm") == "1" or signup.status == Signup.Status.CANCELLED:
                    services.cancel_signup(signup)
                else:
                    confirming = True
            elif action == "rejoin":
                # The form to sign up again sends the numbers (and the answer); a post without
                # them, from an old tab, keeps the sign-up's own (Ruling 2921). A sign-up no
                # longer cancelled takes it as such a bare post, which does nothing: an old tab's
                # numbers are not checked (Ruling 2952e).
                given = {}
                if signup.status == Signup.Status.CANCELLED and (
                    "adults" in request.POST or "children" in request.POST
                ):
                    numbers = ManageForm(request.POST, session=session)
                    if numbers.is_valid():
                        given = {
                            "adults": numbers.cleaned_data["adults"],
                            "children": numbers.cleaned_data["children"],
                            "answer": numbers.cleaned_data.get("answer"),  # None without a question
                        }
                if numbers is None or numbers.is_valid():
                    rejoined = services.rejoin_signup(signup, **given)
                    if rejoined == Signup.Status.PENDING:  # never had a place: the link asks for payment
                        return redirect(reverse("confirm", args=[signup.token]))
                    if rejoined == Signup.Status.WAITING:
                        return redirect(reverse("manage", args=[signup.token]) + "?waiting=1")
            elif action == "confirm" and _confirms_here(signup):
                # Only by a POST with the page's token; on to the one confirmation path, which
                # checks everything again: the checkout, the waiting list, the moment (Ruling 4428).
                response = HttpResponseRedirect(reverse("confirm", args=[signup.token]))
                response.status_code = 303
                return response
            elif action == "update" and signup.status != Signup.Status.CANCELLED:
                # A cancelled sign-up has no form to change: an old tab's post is stale, and
                # writes nothing (Ruling 1665).
                numbers = ManageForm(request.POST, session=session)
                if numbers.is_valid():
                    adults, children = numbers.cleaned_data["adults"], numbers.cleaned_data["children"]
                    answer = numbers.cleaned_data.get("answer")  # None without a question: kept
                    if answer is not None and (adults, children) == (signup.adults, signup.children):
                        # Only the answer: nobody moves up and nobody is emailed (Ruling 1626).
                        services.change_answer(signup, answer)
                    else:
                        services.change_numbers(signup, adults, children, answer=answer)
                    # Only a change of numbers comes back «Saved» (Rulings 606, 623), at the
                    # notice: without a fragment of its own the redirect would keep the
                    # form's #numbers, below it (Ruling 626m).
                    return redirect(reverse("manage", args=[signup.token]) + "?saved=1#saved")
            if not confirming and (numbers is None or numbers.is_valid()):
                return redirect(reverse("manage", args=[signup.token]))
        except services.NotEnoughPlaces:
            # A pending or waiting party asking for more than the whole session is told how many
            # places it has, as the sign-up form tells it (Ruling 5161d). Past the places left, the
            # words stay.
            if (
                action == "update"
                and signup.status in (Signup.Status.PENDING, Signup.Status.WAITING)
                and services.too_big(session, numbers.cleaned_data["adults"] + numbers.cleaned_data["children"])
            ):
                error = too_many(session.max_people)
            else:
                error = _("There are not enough places left for that many people.")
        except services.SignupClosed:
            error = _("This session can no longer be changed.")
        signup.refresh_from_db()

    now = timezone.now()
    moves_up = services.moves_up_automatically()
    editable = session.is_open(now)
    cancelled = signup.status == Signup.Status.CANCELLED
    # The box while the page can be changed, also to sign up again, with the earlier answer
    # (Ruling 2921); after that the answer as text until it expires, but not for a cancelled
    # sign-up; neither once the question is removed (Rulings 1626, 1627, 1634).
    answer_box = editable and bool(session.question)
    answer_text = (
        signup.answer
        if not editable and not cancelled and session.question and not session.answers_expired(now)
        else ""
    )
    pending = editable and signup.status == Signup.Status.PENDING
    # Confirming would put the party on the waiting list: the page says so (Rulings 4405, 4428),
    # and that the session is full only when no place is left (Ruling 4561a). One SUM, as before.
    waiting_left = (
        services.places_left_if_waiting(session, signup.party_size, exclude=signup) if pending else None
    )
    would_wait = waiting_left is not None
    # A party bigger than the whole session never gets a place: its page says how many there are
    # (Rulings 5103, 5128).
    too_big = (
        too_many(session.max_people)
        if editable
        and signup.status in (Signup.Status.PENDING, Signup.Status.WAITING)
        and services.too_big(session, signup.party_size)
        else ""
    )
    initial = {"adults": signup.adults, "children": signup.children, "answer": signup.answer}
    if cancelled and numbers is None:
        # The numbers the family just typed, from the link in the email, when the form would
        # take them (Rulings 2901b, 2922). Only read: nothing is written until it is sent.
        typed = NumbersForm(request.GET)
        if typed.is_valid():
            initial.update(adults=typed.cleaned_data["adults"], children=typed.cleaned_data["children"])
    numbers = numbers or ManageForm(initial=initial, session=session)
    # Never on a page that comes back from a POST (the question, an error), whose
    # address still carries ?saved=1 from the page it was sent from (Ruling 626g).
    saved = (
        request.method != "POST"
        and request.GET.get("saved") == "1"
        and signup.status in (Signup.Status.CONFIRMED, Signup.Status.WAITING)
    )
    context = {
        "signup": signup,
        "session": session,
        "saved_people": render_to_string("signups/_people.html", {"signup": signup}) if saved else "",
        "confirming": confirming,
        # The question's sentence: the places go on only to a family who gets them by itself.
        "places_go_on": confirming
        and signup.status == Signup.Status.CONFIRMED
        and moves_up
        and services.has_waiting(session),
        "editable": editable,
        "would_wait": would_wait,
        "full_now": waiting_left == 0,
        "too_big": too_big,
        # Never beside the question before deregistering: two opposite actions (Ruling 4428).
        "confirm_here": pending and not confirming and _confirms_here(signup, now),
        "late_warning": _would_be_late(signup, now),
        "error": error,
        # A failed change shows its error in the numbers form, where the page lands (Ruling
        # 626i); a failed «Sign up again» in its own form (Ruling 2921).
        "error_at_numbers": bool(error) and editable and (
            (action == "update" and not cancelled) or (action == "rejoin" and cancelled)
        ),
        "position": signup.position(),
        "moves_up": moves_up,
        "joined_waiting_list": bool(request.GET.get("waiting"))
        and signup.status == Signup.Status.WAITING,
        "numbers": numbers,
        "answer_box": answer_box,
        "answer_text": answer_text,
    }
    response = render(request, "signups/manage.html", context)
    if answer_text or (answer_box and (numbers["answer"].value() or "").strip()):
        keep_answer_from_caches(response)
    return response


@require_safe
def session_picture(request, public_id, size):
    if size not in ("small", "large"):
        raise Http404
    # Only the requested column, in one query.
    row = SessionPicture.objects.filter(session__public_id=public_id).values_list(size, "updated_at").first()
    if row is None:
        raise Http404
    data, updated_at = row
    response = HttpResponse(bytes(data), content_type="image/jpeg")
    if request.GET.get("v") == picture_version(updated_at):
        response["Cache-Control"] = "public, max-age=31536000, immutable"
    else:  # an old or missing version: never keep it for good
        response["Cache-Control"] = "no-cache"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'"
    return response


def _etag_matches(request, etag: str) -> bool:
    tags = parse_etags(request.headers.get("If-None-Match", ""))
    return "*" in tags or any(tag.removeprefix("W/") == etag for tag in tags)


@require_safe
def session_card(request, public_id, version):
    """The link card (Rulings 178–183): always the current card. Its own version is kept
    for good; any other only briefly, so a chat app that kept an old address catches up."""
    session = get_object_or_404(Session, public_id=public_id, cancelled_at__isnull=True)
    theme = current_theme()  # one look for the version and the drawing
    current = card_version(session, theme)
    etag = f'"{current}"'
    if version == current and _etag_matches(request, etag):
        response = HttpResponseNotModified()
    else:
        response = HttpResponse(link_card.card_bytes(session, theme, current), content_type="image/jpeg")
    if version == current:
        response["Cache-Control"] = "public, max-age=31536000, immutable"
        response["ETag"] = etag
    else:
        response["Cache-Control"] = "public, max-age=300"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'"
    response["Content-Language"] = settings.LANGUAGE_CODE
    response.drop_vary = True  # the installation's language, whatever the browser asks for
    return response


def _reopen_url(request) -> str:
    """Where "Open the page again" leads after a form has expired.

    Usually the page itself. Two forms post to addresses that cannot be opened:
    the language switch (opened, it redirects to the page named in the Referer,
    which is itself, again and again) and the admin logout (POST only).
    """
    match = request.resolver_match
    name = match.view_name if match else ""
    if name == "set_language":
        try:  # the failure page must never fail
            target = request.POST.get("next", "")
        except Exception:
            target = ""
        if url_has_allowed_host_and_scheme(
            target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return target
        return reverse("home")
    if name == "admin:logout":
        return reverse("admin:index")
    return request.get_full_path()


def csrf_failure(request, reason=""):
    # `reason` can carry the Origin header: it is never shown. Of the posted
    # data only the language form's `next` is read; sign-up data never is.
    return render(
        request, "signups/csrf_failure.html", {"reopen_url": _reopen_url(request)}, status=403
    )
