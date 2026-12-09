from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_safe

from modules.loader import get_identity, get_payments
from modules.notifications import NotificationError
from signups import ratelimit, services
from signups.forms import NumbersForm, SignupForm
from signups.links import signup_urls
from signups.models import Session, Signup


def _session_state(session, now) -> str:
    if session.is_cancelled:
        return "cancelled"
    if session.has_started(now):
        return "closed"
    if session.places_left() == 0:
        return "full"
    return "open"


def tenant_required(view):
    def wrapper(request, *args, **kwargs):
        if request.tenant is None:
            raise Http404
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    return wrapper


@require_safe
@tenant_required
def home(request):
    sessions = Session.objects.filter(
        tenant=request.tenant, ends_at__gte=timezone.now(), cancelled_at__isnull=True
    ).order_by("starts_at")
    return render(request, "signups/home.html", {"sessions": sessions})


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def session_detail(request, public_id):
    session = get_object_or_404(Session, public_id=public_id, tenant=request.tenant)
    now = timezone.now()
    form = SignupForm()
    send_error = None
    status = 200

    if request.method == "POST" and session.is_open(now):
        form = SignupForm(request.POST)
        if not ratelimit.allow(request) or not ratelimit.allow_wide(request, limit=30, window=3600, scope="signup-wide"):
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            sent_url = reverse("signup_sent", args=[session.public_id])
            if form.cleaned_data["website"]:
                return redirect(sent_url)
            mailbox = ratelimit.mailbox(form.cleaned_data["email"])
            if not ratelimit.allow_key(f"signup-email:{request.tenant.pk}:{mailbox}", limit=3, window=3600):
                return redirect(sent_url)  # same answer; no more emails to this address for now
            try:
                services.request_signup(
                    session,
                    name=form.cleaned_data["name"],
                    email=form.cleaned_data["email"],
                    adults=form.cleaned_data["adults"],
                    children=form.cleaned_data["children"],
                )
            except NotificationError:
                send_error = _("We could not send the email. Please try again in a moment.")
            except services.SignupClosed:
                pass
            else:
                return redirect(sent_url)

    context = {
        "session": session,
        "state": _session_state(session, timezone.now()),
        "places_left": session.places_left(),
        "form": form,
        "send_error": send_error,
    }
    return render(request, "signups/session_detail.html", context, status=status)


@require_safe
@tenant_required
def signup_sent(request, public_id):
    session = get_object_or_404(Session, public_id=public_id, tenant=request.tenant)
    return render(request, "signups/signup_sent.html", {"session": session})


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def confirm(request, token):
    """The link from the email. Opening it shows the sign-up and a button; only pressing it confirms.

    Mail filters open links to check them, so a GET must never confirm anything.
    """
    signup = get_identity().resolve(token)
    if signup is None or signup.session.tenant_id != request.tenant.pk:
        raise Http404
    manage_path = reverse("manage", args=[signup.token])
    if signup.status == Signup.Status.CANCELLED:
        return redirect(manage_path)
    if request.method != "POST" and signup.status == Signup.Status.PENDING and signup.session.is_open():
        return render(request, "signups/confirm.html", {"signup": signup, "session": signup.session})
    if request.method == "POST" and not ratelimit.allow(request, limit=30, scope="confirm"):
        return HttpResponse(_("Too many attempts. Please try again later."), status=429, content_type="text/plain; charset=utf-8")
    if request.method == "POST" and signup.status == Signup.Status.PENDING and signup.session.is_open():
        checkout = get_payments().checkout_url(signup, return_url=signup_urls(signup).manage)
        if checkout:
            return redirect(checkout)
    outcome = services.confirm_signup(signup)
    context = {
        "signup": signup,
        "session": signup.session,
        "ok": outcome
        in (services.ConfirmOutcome.CONFIRMED, services.ConfirmOutcome.ALREADY_CONFIRMED),
        "outcome": "confirmed" if signup.status == Signup.Status.CONFIRMED else outcome.value,
        "manage_path": manage_path,
    }
    return render(request, "signups/confirm_result.html", context)


def _would_be_late(signup, now) -> bool:
    return bool(
        signup.status == Signup.Status.CONFIRMED
        and signup.confirmed_at
        and signup.confirmed_at < signup.session.cutoff_at <= now
    )


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def manage(request, token):
    signup = get_object_or_404(
        Signup.objects.select_related("session"), token=token, session__tenant=request.tenant
    )
    session = signup.session
    error = None
    numbers = None

    if request.method == "POST" and session.is_open():
        action = request.POST.get("action")
        try:
            if action == "cancel":
                services.cancel_signup(signup)
            elif action == "rejoin":
                services.rejoin_signup(signup)
            elif action == "update":
                numbers = NumbersForm(request.POST)
                if numbers.is_valid():
                    services.change_numbers(
                        signup, numbers.cleaned_data["adults"], numbers.cleaned_data["children"]
                    )
            if numbers is None or numbers.is_valid():
                return redirect(reverse("manage", args=[signup.token]))
        except services.NotEnoughPlaces:
            error = _("There are not enough places left for that many people.")
        except services.SignupClosed:
            error = _("This session can no longer be changed.")
        signup.refresh_from_db()

    now = timezone.now()
    context = {
        "signup": signup,
        "session": session,
        "editable": session.is_open(now),
        "late_warning": _would_be_late(signup, now),
        "error": error,
        "numbers": numbers
        or NumbersForm(initial={"adults": signup.adults, "children": signup.children}),
    }
    return render(request, "signups/manage.html", context)
