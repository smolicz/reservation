"""A note to the families of a session: who gets it, the organiser's page and the record
on the session page (Rulings 198-205, 248-257)."""
from dataclasses import dataclass

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext

from signups import services
from signups.links import SignupUrls
from signups.messages import NOTE, render_html_email
from signups.models import Session, SessionNote, Signup, queue_order
from theming.theme import current_theme

MAX_NOTE_LENGTH = 1000
MAX_NAMES = 20  # families without an address named on the page; the rest are counted


def normalise_note(text: str) -> str:
    """One spelling for a note: "\\n" line breaks and no space at either end.

    Browsers send a textarea's line breaks as "\\r\\n"; each counts as one character,
    and a resent note compares equal to the first."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def note_allowed(session: Session, now) -> bool:
    """A note may be written until the session ends: during it, it can still help.

    Decides both the link on the session page and whether the note page exists."""
    return not session.is_cancelled and now < session.ends_at


def note_recipients(session: Session, include_waiting: bool) -> tuple[list[Signup], list[Signup]]:
    """The confirmed sign-ups (and the waiting ones, when asked), confirmed first, each
    part in queue order: (those with an email address, those without one)."""
    statuses = [Signup.Status.CONFIRMED]
    if include_waiting:
        statuses.append(Signup.Status.WAITING)
    signups = sorted(
        session.signups.filter(status__in=statuses).order_by(*queue_order()),
        key=lambda signup: signup.status != Signup.Status.CONFIRMED,  # stable: keeps the queue order
    )
    for signup in signups:
        signup.session = session
    return [s for s in signups if s.email], [s for s in signups if not s.email]


@dataclass
class NoteFamilies:
    """Who a note goes to now: each family gets the same text once (Ruling 251)."""

    to_send: list[Signup]  # with an email address, and not yet reached by this text
    left_out: list[Signup]  # with an email address, reached by this text in the last ten minutes
    without_email: list[Signup]
    earlier: SessionNote | None  # the latest of those notes that reached any of left_out

    def refusal(self) -> "services.NoteAlreadySent | None":
        """With nobody left, why: that send's outcome (a double click), or, when the
        families got it over several sends, how many got it."""
        if self.earlier is None or self.to_send:
            return None
        one_send = {signup.pk for signup in self.left_out} <= set(self.earlier.reached)
        return services.NoteAlreadySent(self.earlier, None if one_send else len(self.left_out))


def note_families(session: Session, text: str, include_waiting: bool, now) -> NoteFamilies:
    """The recipients of ``text`` (normalised) now, without those the same text reached
    within NOTE_REPEAT_WINDOW. While a note's emails go out, it counts as reaching every
    family it is for, so a second request meanwhile leaves them out."""
    with_email, without_email = note_recipients(session, include_waiting)
    candidates = {signup.pk for signup in with_email}
    got_it, earlier = set(), None
    if text:
        for note in session.notes.filter(text=text, sent_at__gte=now - services.NOTE_REPEAT_WINDOW):
            reached = candidates.intersection(note.reached)
            if reached and earlier is None:  # newest first
                earlier = note
            got_it |= reached
    return NoteFamilies(
        to_send=[signup for signup in with_email if signup.pk not in got_it],
        left_out=[signup for signup in with_email if signup.pk in got_it],
        without_email=without_email,
        earlier=earlier,
    )


class NoteField(forms.CharField):
    """Normalised before it is checked, so a line break counts as one character."""

    def to_python(self, value):
        return normalise_note(super().to_python(value))


class NoteForm(forms.Form):
    text = NoteField(
        label=gettext_lazy("Note"), max_length=MAX_NOTE_LENGTH,
        widget=forms.Textarea(attrs={"rows": 8, "class": "vLargeTextField"}),
    )
    include_waiting = forms.BooleanField(label=gettext_lazy("Also the waiting list"), required=False)


def goes_to(count: int) -> str:
    return ngettext("Goes to %(n)d family.", "Goes to %(n)d families.", count) % {"n": count}


def left_out(families: NoteFamilies) -> str:
    """Why the count is smaller than the list: some families already got this text."""
    count = len(families.left_out)
    if not count:
        return ""
    return ngettext(
        "%(n)d family already got this note at %(time)s and is left out.",
        "%(n)d families already got this note at %(time)s and are left out.",
        count,
    ) % {"n": count, "time": f"{timezone.localtime(families.earlier.sent_at):%H:%M}"}


def names_of(signups) -> str:
    """The families' names in the order given: at most twenty, then how many more."""
    names = ", ".join(signup.name for signup in signups[:MAX_NAMES])
    if len(signups) > MAX_NAMES:
        names += " " + _("and %(n)d more") % {"n": len(signups) - MAX_NAMES}
    return names


def preview_email(session: Session, signup: Signup, text: str) -> tuple[str, str]:
    """The subject and HTML of the email as this family will get it, but with links that
    go nowhere: no family's manage link reaches the organiser's page (as the Appearance
    preview)."""
    theme = current_theme()
    context = {
        "signup": signup,
        "session": session,
        "urls": SignupUrls("#", "#", "#"),
        "club_name": theme.club_name,
        "moves_up": services.moves_up_automatically(),  # a waiting family's line (Ruling 249)
        "note": text,
    }
    with translation.override(settings.LANGUAGE_CODE):
        subject, html = render_html_email(NOTE, context, theme, theme.logo_url)
    return subject, html.strip()


def _previewed(data) -> tuple[str, bool]:
    """The note and the waiting-list box as the preview showed them, from its hidden
    copies. They are never sent: Send sends the box, and only while it says the same."""
    return normalise_note(data.get("previewed_text", "")), data.get("previewed_waiting") == "1"


def _expected(value) -> int | None:
    """The count the organiser saw on the preview, or None when it is not a count."""
    try:
        count = int(value)
    except (TypeError, ValueError):
        return None
    return count if count >= 0 else None


def _send(request, session: Session, text: str, include_waiting: bool, expected: int):
    """Send the note and go back to the session page. NoteCountChanged passes through."""
    # admin.py imports this module for its views, so this comes in here.
    from signups.admin import _warn_failed

    change_url = reverse("admin:signups_session_change", args=[session.pk])
    try:
        note = services.send_note(session, text, include_waiting, request.user, expected=expected)
    except services.NoteAlreadySent as refused:
        # Often the second click of a double click, whose answer is the one the browser
        # shows: it repeats what the first did, failures included (Ruling 251).
        messages.warning(request, str(refused))
        _warn_failed(request, refused.failed)
        return redirect(change_url)
    sent = note.recipients - note.failed
    if sent:
        messages.success(request, _note_sent(sent))
    _warn_failed(request, note.failed)  # when every send failed, this alone says so
    # The history is the club's, in the installation's language (Ruling 256).
    with translation.override(settings.LANGUAGE_CODE):
        history = _note_sent(sent) if sent else _("The note could not be sent to any family.")
    admin.site.get_model_admin(Session).log_change(request, session, history)
    return redirect(change_url)


def _note_sent(count: int) -> str:
    return ngettext("Note sent to %(n)d family.", "Note sent to %(n)d families.", count) % {"n": count}


def note_view(request, pk: int):
    """Write a note, preview it as the first family gets it, then send it (Ruling 201).

    Preview and Send are POSTs; Send counts the families again under the session lock
    (send_note) and, when the number differs from the one on the preview, shows the
    preview again instead of sending. Families that already got the same text are left
    out and counted apart (Ruling 251)."""
    if not request.user.has_perm("signups.change_session"):
        raise PermissionDenied
    session = get_object_or_404(Session, pk=pk)
    if not note_allowed(session, timezone.now()):
        raise Http404
    form = NoteForm(request.POST if request.method == "POST" else None)
    previewed = form.is_bound and form.is_valid()
    text = form.cleaned_data["text"] if previewed else ""
    include_waiting = form.cleaned_data.get("include_waiting", False) if form.is_bound else False
    families = note_families(session, text, include_waiting, timezone.now())
    context = {
        **admin.site.each_context(request),
        "opts": Session._meta,
        "title": _("Write to the families"),
        "subtitle": str(session),
        "session": session,
        "form": form,
    }
    if previewed and "send" in request.POST:
        if _previewed(request.POST) != (text, include_waiting):
            # Edited below the preview: show what would go out now (Ruling 248).
            context["note_changed"] = True
        else:
            expected = _expected(request.POST.get("expected"))
            changed = expected is None
            if not changed and (families.to_send or families.refusal()):
                try:
                    return _send(request, session, text, include_waiting, expected)
                except services.NoteCountChanged:  # changed meanwhile: counted under the lock
                    changed = True
                    families = note_families(session, text, include_waiting, timezone.now())
            elif not changed:
                changed = expected != 0  # nobody to write to, and the page said so
            context["count_changed"] = changed
    count = len(families.to_send)
    context.update({
        "goes_to": goes_to(count),
        "without_email": names_of(families.without_email),
    })
    if previewed:
        first = families.to_send[0] if families.to_send else Signup(session=session, name="Anna")
        refusal = families.refusal()  # nobody left
        subject, html = preview_email(session, first, text)
        context.update({
            "subject": subject,  # above the email, as a mail app shows it (Ruling 255)
            "preview_html": html,
            "text": text,
            "include_waiting": include_waiting,
            "count": count,
            "send_label": ngettext("Send to %(n)d family", "Send to %(n)d families", count) % {"n": count},
            # With nobody left, what the earlier send did; else who it leaves out.
            "already_sent": str(refusal) if refusal else "",
            "left_out": "" if refusal else left_out(families),
        })
    return TemplateResponse(request, "admin/signups/session/note.html", context)


def outcome(note: SessionNote) -> str:
    """How many families a sent note reached: "4 families" or "2 of 4 families" (Ruling 252)."""
    if note.failed:
        return ngettext(
            "%(reached)d of %(n)d family", "%(reached)d of %(n)d families", note.recipients
        ) % {"reached": note.recipients - note.failed, "n": note.recipients}
    return ngettext("%(n)d family", "%(n)d families", note.recipients) % {"n": note.recipients}


def notes_context(request, session: Session) -> dict:
    """The Notes panel of a session page: the link, for organisers who may write now,
    and the notes sent, for everyone who sees the page (Ruling 203), each with its
    outcome and the families it did not reach (Ruling 252: their names only here)."""
    may_write = (
        request.user.has_perm("signups.change_session") and note_allowed(session, timezone.now())
    )
    sent = list(session.notes.all())
    signups = Signup.objects.in_bulk([pk for note in sent for pk in note.not_reached])
    notes = []
    for note in sent:
        first_line, _newline, rest = note.text.partition("\n")
        not_reached = [signups[pk] for pk in note.not_reached if pk in signups]
        notes.append({
            "sent_at": note.sent_at,
            "families": outcome(note),
            "not_reached": names_of(not_reached),
            "include_waiting": note.include_waiting,
            "sent_by": note.sent_by_name,
            "first_line": first_line,
            "rest": rest.strip(),
        })
    return {
        "note_url": reverse("admin:signups_session_note", args=[session.pk]) if may_write else "",
        "notes": notes,
    }
