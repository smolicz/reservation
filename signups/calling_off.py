"""Calling a session off: a question first, saying who will hear and who will not, then
a report (round 45, Rulings 659-664 and 701-716). One page asks for one session (from
its page) or for several (the list action)."""
from dataclasses import dataclass

from django import forms
from django.contrib import admin, messages
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext

from signups import services
from signups.models import Session, Signup

MAX_REASON_LENGTH = Session._meta.get_field("cancel_reason").max_length


def can_call_off(session: Session, now=None) -> bool:
    """The one test for the button, the page and the list action (Ruling 702): not called
    off yet, and not over. A session under way still can be, a snow day noticed late."""
    return not session.is_cancelled and not session.has_taken_place(now)


def why_not(session: Session, now=None) -> str:
    """Why the session can no longer be called off, or "" when it can."""
    if session.is_cancelled:
        return _("This session is already called off.")
    if session.has_taken_place(now):
        return _("This session has already taken place.")
    return ""


def when(session: Session) -> str:
    """The day and the time as the attendance list writes them."""
    start, end = timezone.localtime(session.starts_at), timezone.localtime(session.ends_at)
    return (
        f'{date_format(start, "l")}, {date_format(start, "DATE_FORMAT")}, '
        f'{date_format(start, "H:i")}–{date_format(end, "H:i")}'
    )


class ReasonField(forms.CharField):
    """Tidied before it is checked, so the length counts what is stored (Ruling 705)."""

    def to_python(self, value):
        return services.normalise_reason(super().to_python(value))


class CancelForm(forms.Form):
    reason = ReasonField(
        label=gettext_lazy("Reason (optional)"),
        max_length=MAX_REASON_LENGTH,
        required=False,
        help_text=gettext_lazy(
            "Appears in the email and on the session’s page, for example "
            "“No forest afternoon today because of the snow.”"
        ),
        widget=forms.Textarea(attrs={"rows": 3, "class": "vLargeTextField"}),
    )


@dataclass
class Families:
    """One session on the page: who gets an email, and whom the organiser tells."""

    session: Session
    signups: list[Signup]  # services.attending(), read once (Ruling 703)

    @property
    def when(self) -> str:
        return when(self.session)

    @property
    def with_email(self) -> int:
        return sum(1 for signup in self.signups if signup.email)

    @property
    def without_email(self) -> list[str]:
        return [signup.name for signup in self.signups if not signup.email]

    @property
    def gets_email(self) -> str:
        if not self.signups:
            return _("Nobody is signed up. No email is sent.")
        count = self.with_email
        return ngettext(
            "%(n)d family gets an email.", "%(n)d families get an email.", count
        ) % {"n": count}


def families_of(session: Session) -> Families:
    return Families(session, list(services.attending(session)))


def button_label(count: int) -> str:
    """The red button: how many families hear of it (Rulings 659, 713)."""
    if not count:
        return _("Yes, call off")
    return ngettext(
        "Yes, call off and tell %(n)d family", "Yes, call off and tell %(n)d families", count
    ) % {"n": count}


def _page(request, items: list[Families], form: CancelForm, *, session=None, skipped=()):
    """The question, for one session (``session``) or several (the list action's page,
    which posts back to the list as Django's own delete-selected does)."""
    opts = Session._meta
    context = {
        **admin.site.each_context(request),
        "opts": opts,
        "title": _("Call off"),
        "subtitle": session.title if session else None,
        "session": session,
        "items": items,
        "skipped": [(other, when(other)) for other in skipped],
        "form": form,
        "button": button_label(sum(item.with_email for item in items)),
        "back_url": reverse("admin:signups_session_change", args=[session.pk]) if session
        else reverse("admin:signups_session_changelist"),
    }
    return TemplateResponse(request, "admin/signups/session/cancel.html", context)


def report(request, families: list[Signup], failed: int, *, sessions: int | None = None) -> None:
    """What happened (Ruling 663): called off, how many families were told by email, then
    whom the organiser tells, then the failed sends as a count (Ruling 714). ``sessions``
    is the number called off on the list's page; None for one session from its own page."""
    # admin.py imports this module for its views, so these come in here.
    from signups.admin import _warn_failed, _warn_without_email

    told = max(sum(1 for signup in families if signup.email) - failed, 0)
    if sessions is None:
        text = _("Called off.")
    else:
        text = ngettext(
            "%(n)d session called off.", "%(n)d sessions called off.", sessions
        ) % {"n": sessions}
    if told:
        text += " " + ngettext(
            "%(n)d family was told by email.", "%(n)d families were told by email.", told
        ) % {"n": told}
    messages.success(request, text)
    _warn_without_email(request, families)
    _warn_failed(request, failed)


def call_off_one(request, session: Session):
    """The page for one session, reached from its page (Ruling 659). Only POST calls off;
    GET and HEAD only ask (Ruling 716)."""
    change_url = reverse("admin:signups_session_change", args=[session.pk])
    refused = why_not(session)
    if refused:
        messages.info(request, refused)
        return redirect(change_url)
    form = CancelForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        failed = services.cancel_session(session, reason=form.cleaned_data["reason"])
        if not session.is_cancelled:  # another request called it off first
            messages.info(request, _("This session is already called off."))
            return redirect(change_url)
        # Read once, after: nobody can join or leave a session called off (Ruling 703).
        report(request, list(services.attending(session)), failed)
        return redirect(change_url)
    return _page(request, [families_of(session)], form, session=session)


def call_off_several(request, queryset):
    """The list action (Ruling 664): the first POST asks on the same page; its «Yes» posts
    back with ``post=yes`` and calls off what still can be, read again from fresh rows
    (Ruling 713). Returns the page, or None to go back to the list."""
    now = timezone.now()
    selected = list(queryset.order_by("starts_at", "pk"))
    callable_off = [session for session in selected if can_call_off(session, now)]
    if not callable_off:
        messages.warning(request, _("None of the selected sessions can be called off."))
        return None
    confirmed = request.POST.get("post") == "yes"
    form = CancelForm(request.POST if confirmed else None)
    if not (confirmed and form.is_valid()):
        skipped = [session for session in selected if session not in callable_off]
        return _page(request, [families_of(session) for session in callable_off], form, skipped=skipped)
    called_off, families, failed = 0, [], 0
    for session in callable_off:
        failed_here = services.cancel_session(session, now, reason=form.cleaned_data["reason"])
        if session.is_cancelled:  # not another request's
            called_off += 1
            failed += failed_here
            families += services.attending(session)
    if called_off:
        report(request, families, failed, sessions=called_off)
    else:
        messages.warning(request, _("None of the selected sessions can be called off."))
    return None
