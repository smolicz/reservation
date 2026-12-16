"""A note to the families of a session: who gets it, the organiser's page and the record
on the session page (Rulings 198-205)."""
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
from signups.models import Session, Signup, queue_order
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


def names_of(signups) -> str:
    """The families' names in the order given: at most twenty, then how many more."""
    names = ", ".join(signup.name for signup in signups[:MAX_NAMES])
    if len(signups) > MAX_NAMES:
        names += " " + _("and %(n)d more") % {"n": len(signups) - MAX_NAMES}
    return names


def preview_html(session: Session, signup: Signup, text: str) -> str:
    """The email as this family will get it, but with links that go nowhere: no
    family's manage link reaches the organiser's page (as the Appearance preview)."""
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
        _subject, html = render_html_email(NOTE, context, theme, theme.logo_url)
    return html.strip()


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
        messages.warning(request, str(refused))
        return redirect(change_url)
    sent = note.recipients - note.failed
    if sent:
        done = ngettext("Note sent to %(n)d family.", "Note sent to %(n)d families.", sent) % {"n": sent}
        messages.success(request, done)
    else:  # every send failed; the warning below says so on the page
        done = _("The note could not be sent to any family.")
    _warn_failed(request, note.failed)
    admin.site.get_model_admin(Session).log_change(request, session, done)
    return redirect(change_url)


def note_view(request, pk: int):
    """Write a note, preview it as the first family gets it, then send it (Ruling 201).

    Preview and Send are POSTs; Send counts the families again (here, and once more
    under the session lock in send_note) and, when the number differs from the one on
    the preview, shows the preview again instead of sending."""
    if not request.user.has_perm("signups.change_session"):
        raise PermissionDenied
    session = get_object_or_404(Session, pk=pk)
    if not note_allowed(session, timezone.now()):
        raise Http404
    form = NoteForm(request.POST if request.method == "POST" else None)
    previewed = form.is_bound and form.is_valid()
    include_waiting = form.cleaned_data.get("include_waiting", False) if form.is_bound else False
    with_email, without_email = note_recipients(session, include_waiting)
    count = len(with_email)
    context = {
        **admin.site.each_context(request),
        "opts": Session._meta,
        "title": _("Write to the families"),
        "subtitle": str(session),
        "session": session,
        "form": form,
        "goes_to": goes_to(count),
        "without_email": names_of(without_email),
    }
    if previewed:
        text = form.cleaned_data["text"]
        if "send" in request.POST:
            expected = _expected(request.POST.get("expected"))
            changed = expected != count
            if not changed and count:
                try:
                    return _send(request, session, text, include_waiting, expected)
                except services.NoteCountChanged:  # changed meanwhile: counted under the lock
                    changed = True
                    with_email, without_email = note_recipients(session, include_waiting)
                    count = len(with_email)
                    context["goes_to"] = goes_to(count)
                    context["without_email"] = names_of(without_email)
            context["count_changed"] = changed
        first = with_email[0] if with_email else Signup(session=session, name="Anna")
        context.update({
            "preview_html": preview_html(session, first, text),
            "text": text,
            "include_waiting": include_waiting,
            "count": count,
            "send_label": ngettext("Send to %(n)d family", "Send to %(n)d families", count) % {"n": count},
        })
    return TemplateResponse(request, "admin/signups/session/note.html", context)


def notes_context(request, session: Session) -> dict:
    """The Notes panel of a session page: the link, for organisers who may write now,
    and the notes sent, for everyone who sees the page (Ruling 203)."""
    may_write = (
        request.user.has_perm("signups.change_session") and note_allowed(session, timezone.now())
    )
    notes = []
    for note in session.notes.all():
        reached = note.recipients - note.failed
        first_line, _newline, rest = note.text.partition("\n")
        notes.append({
            "sent_at": note.sent_at,
            "families": ngettext("%(n)d family", "%(n)d families", reached) % {"n": reached},
            "sent_by": note.sent_by_name,
            "first_line": first_line,
            "rest": rest.strip(),
        })
    return {
        "note_url": reverse("admin:signups_session_note", args=[session.pk]) if may_write else "",
        "notes": notes,
    }
