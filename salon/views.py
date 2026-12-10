"""Public pages of a salon: profile, booking, the customer's own bookings, reviews, gift vouchers."""
import copy
import hmac
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.core import signing
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Prefetch, Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseNotAllowed, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.http import url_has_allowed_host_and_scheme, urlencode
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from modules.loader import get_payments
from modules.notifications import NotificationError
from modules.payments import PaymentProviderError
from salon import (
    availability, booking as rules, customer_auth, ics, loyalty, messages, packages, pricing, seo, social, vouchers,
    waitlist,
)
from salon.forms import (
    DetailsForm, LoginForm, PackageBuyForm, ReviewForm, VoucherCheckForm, VoucherForm, WaitlistForm,
)
from salon.models import (
    WEEKDAYS, Booking, Closure, Customer, Employee, GalleryImage, OpeningHours, PackagePass, Review, Service,
    ServiceCategory, Voucher, WaitlistEntry,
)
from salon.templatetags import salon_tags
from tenants.texts import localized
from signups import ratelimit

DAYS_SHOWN = 14
ERRORS = {
    rules.SLOT_TAKEN: gettext_lazy("Sorry, this time has just been taken. Please choose another one."),
    rules.TOO_LATE: gettext_lazy("This booking can no longer be changed online. Please call the salon."),
    rules.CLOSED: gettext_lazy("Online booking is closed at the moment."),
    rules.BAD_PROMO: gettext_lazy("This promo code is not valid."),
    rules.BAD_VOUCHER: gettext_lazy("This gift voucher code is not valid or has no value left."),
    rules.BAD_PACKAGE: gettext_lazy("This package code is not valid, has no sessions left or is for other services."),
    rules.NOT_ALLOWED: gettext_lazy("This is not possible."),
    rules.TOO_MANY: gettext_lazy("There are too many unconfirmed bookings for this email address or connection at the moment. Please try again later."),
    rules.LIMIT: gettext_lazy("You cannot book more appointments online at the moment. Please call the salon."),
    rules.PAY_EXPIRED: gettext_lazy("The time to pay for this booking has run out. Please book again."),
    rules.TOO_OFTEN: gettext_lazy("This booking can no longer be changed online. Please call the salon."),
}


def tenant_required(view):
    def wrapper(request, *args, **kwargs):
        if request.tenant is None:
            raise Http404
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    wrapper.__doc__ = view.__doc__
    return wrapper


def _too_many(request, scope: str, limit: int, window: int = 3600) -> bool:
    return not ratelimit.allow(request, limit=limit, window=window, scope=scope)


def _too_many_for(key: str, limit: int, window: int = 3600) -> bool:
    """A limit per booking or voucher, whatever address the requests come from."""
    return not ratelimit.allow_key(key, limit=limit, window=window)


def _slow_down():
    return HttpResponse(_("Too many attempts. Please try again later."), status=429, content_type="text/plain; charset=utf-8")


def rating_summary(tenant, employee=None):
    """Average stars overall, for the team and the ambience, how many would come again, and stars per level."""
    qs = Review.objects.filter(tenant=tenant, is_published=True)
    if employee is not None:
        qs = qs.filter(employee=employee)
    data = qs.aggregate(
        avg=Avg("rating"), count=Count("pk"), avg_staff=Avg("rating_staff"), avg_ambience=Avg("rating_ambience"),
        answered_return=Count("pk", filter=Q(would_return__isnull=False)),
        would_return=Count("pk", filter=Q(would_return=True)),
        **{f"n{i}": Count("pk", filter=Q(rating=i)) for i in range(1, 6)},
    )
    for key in ("avg", "avg_staff", "avg_ambience"):
        data[key] = round(data[key], 1) if data[key] else None
    count = data["count"] or 0
    levels = [(i, data.pop(f"n{i}")) for i in range(5, 0, -1)]
    data["levels"] = [{"stars": i, "count": n, "percent": round(100 * n / count) if count else 0} for i, n in levels]
    data["return_percent"] = (
        round(100 * data["would_return"] / data["answered_return"]) if data["answered_return"] else None
    )
    return data


def opening_table(tenant):
    hours = OpeningHours.objects.filter(tenant=tenant)
    table = []
    for number, label in WEEKDAYS:
        table.append((number, label, [h for h in hours if h.weekday == number]))
    return table


def open_now(tenant, now=None) -> bool:
    now = timezone.localtime(now or timezone.now(), tenant.zone)
    return any(start <= now < end for start, end in availability.opening_windows(tenant, now.date()))


@require_safe
@tenant_required
def home(request):
    tenant = request.tenant
    services = Service.objects.filter(tenant=tenant, is_active=True)
    categories = ServiceCategory.objects.filter(tenant=tenant).prefetch_related(
        Prefetch("services", queryset=services.order_by("position", "name").prefetch_related("options", "price_rules"))
    )
    bundles: dict = {}
    for bundle in availability.offered_bundles(tenant):
        bundles.setdefault(bundle.category_id, []).append(bundle)
    grouped = [(c, list(c.services.all()), bundles.get(c.pk, [])) for c in categories]
    uncategorised = list(
        services.filter(category__isnull=True).order_by("position", "name").prefetch_related("options", "price_rules")
    )
    known = {c.pk for c in categories}
    loose = [b for key, found in bundles.items() if key not in known for b in found]
    grouped.append((None, uncategorised, loose))
    grouped = [(c, s, b, len(s) + len(b)) for c, s, b in grouped if s or b]
    today = timezone.localdate()
    team = Employee.objects.filter(tenant=tenant, is_active=True).annotate(
        avg=Avg("reviews__rating", filter=Q(reviews__is_published=True)),
        reviews_count=Count("reviews", filter=Q(reviews__is_published=True)),
    )
    context = {
        "grouped": grouped,
        "team": team,
        "gallery": GalleryImage.objects.filter(tenant=tenant)[:12],
        "reviews": Review.objects.filter(tenant=tenant, is_published=True).select_related("employee", "booking")[:5],
        "rating": rating_summary(tenant),
        "opening": opening_table(tenant),
        "today_weekday": today.weekday(),
        "open_now": open_now(tenant),
        "closures": Closure.objects.filter(tenant=tenant, end_date__gte=today)[:5],
        "customer": customer_auth.current(request),
        "payment_online": get_payments().online,
        "offers": list(packages.offered(tenant, online=True)),
    }
    # Under each service, a link to the first package that covers it (as "Sonderangebote ansehen").
    context["offer_for"] = {}
    for offer in context["offers"]:
        context["offer_for"].setdefault(offer.service_id, offer.pk)
    context.update({
        "shown_tagline": localized(tenant, "tagline"), "shown_description": localized(tenant, "description"),
        "shown_info": localized(tenant, "important_info"),
    })
    context["structured_data"] = seo.to_script(seo.salon_data(tenant, context["opening"], context["rating"]))
    address = tenant.absolute(reverse("salon:home"))
    context["canonical"] = f"{address}?lang={translation.get_language()}"
    context["alternates"] = [(code, f"{address}?lang={code}") for code, _name in settings.LANGUAGES]
    context["default_address"] = address
    return render(request, "salon/home.html", context)


LEGAL_PAGES = {
    "imprint": gettext_lazy("Imprint"),
    "privacy": gettext_lazy("Privacy policy"),
    "terms": gettext_lazy("Terms and conditions"),
    "reviews": gettext_lazy("Review rules"),
}


@require_safe
@tenant_required
def legal(request, page):
    """Imprint, privacy policy and terms: the salon's own text, or a default built from its details.
    The review rules have no text of the salon's own: they describe how reviews work here."""
    if page not in LEGAL_PAGES:
        raise Http404
    tenant = request.tenant
    text = {"imprint": tenant.imprint, "privacy": tenant.privacy_policy, "terms": tenant.terms, "reviews": ""}[page]
    return render(request, "salon/legal.html", {
        "page": page, "heading": LEGAL_PAGES[page], "text": text, "payment_online": get_payments().online,
    })


@require_safe
@tenant_required
def reviews(request):
    tenant = request.tenant
    orders = {
        "": ["-is_pinned", "-created_at"],
        "newest": ["-created_at"],
        "best": ["-rating", "-created_at"],
        "worst": ["rating", "-created_at"],
    }
    sort = request.GET.get("sort", "")
    sort = sort if sort in orders else ""
    stars = request.GET.get("stars", "")
    qs = Review.objects.filter(tenant=tenant, is_published=True).select_related("employee", "booking").order_by(*orders[sort])
    if stars in {"1", "2", "3", "4", "5"}:
        qs = qs.filter(rating=int(stars))
    else:
        stars = ""
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    keep = urlencode([(k, v) for k, v in (("sort", sort), ("stars", stars)) if v])
    return render(request, "salon/reviews.html", {
        "page": page, "rating": rating_summary(tenant), "sort": sort, "stars": stars, "keep": keep,
        "sorts": [("", _("Most relevant")), ("newest", _("Newest")), ("best", _("Best rating")), ("worst", _("Lowest rating"))],
    })


# --- Booking -------------------------------------------------------------------------------


def _chosen_services(request, source):
    """The services chosen, each with its variant. A service that has variants needs one chosen."""
    return availability.chosen(request.tenant, source.getlist("s"))


def _parse_day(value, tenant):
    try:
        day = date.fromisoformat(value or "")
    except ValueError:
        return None
    return day


def _parse_start(value, tenant):
    try:
        start = datetime.fromisoformat(value or "")
    except ValueError:
        return None
    if start.tzinfo is None:
        start = start.replace(tzinfo=tenant.zone)
    return start


def _query(services, employee=None, day=None, start=None, members=None) -> str:
    params = [("s", key) for key in availability.keys_of(services)]
    if members is not None:
        params += [("m", m.pk if m else "any") for m in members]
    params.append(("e", employee.pk if employee else "any"))
    if day:
        params.append(("d", day.isoformat()))
    if start:
        params.append(("t", timezone.localtime(start).isoformat(timespec="minutes")))
    return urlencode(params)


@dataclass(frozen=True)
class PricedSlot:
    start: datetime
    employee: object
    price: Decimal | None  # set when it differs from the usual price


def _with_prices(tenant, services, slots, usual) -> list[PricedSlot]:
    """Slots with their price where it differs from the usual one (another team member, quiet hours)."""
    if not slots:
        return []
    members = {s.employee.pk: s.employee for s in slots}
    settings_by_member = pricing.member_settings(services, list(members.values()))
    own = {pk: pricing.for_member(services, m, settings_by_member[pk]) for pk, m in members.items()}
    result = []
    for slot in slots:
        if slot.turns:
            price = pricing.total(pricing.adjusted_turns(services, slot.members(), slot.start, tenant.zone))
        else:
            price = pricing.total(pricing.at_time(own[slot.employee.pk], slot.start, tenant.zone))
        result.append(PricedSlot(slot.start, slot.employee, price if price != usual else None))
    return result


def _members_chosen(values, pools) -> list | None:
    """The team member asked for each service ("m", one per service: an id or "any"), or None if
    none was asked for or the list does not fit the services."""
    if not values or len(values) != len(pools):
        return None
    members = []
    for value, pool in zip(values, pools):
        if value == "any":
            members.append(None)
            continue
        member = next((m for m in pool if str(m.pk) == value), None)
        if member is None:
            return None
        members.append(member)
    return members


def _pool_terms(services, pools) -> list[dict]:
    """For choosing a team member per service: who offers each one, with their own length and price."""
    rows = []
    everyone = list({m.pk: m for pool in pools for m in pool}.values())
    settings = pricing.member_settings(services, everyone)
    for service, pool in zip(services, pools):
        terms = []
        for member in pool:
            own = pricing.for_member([service], member, settings[member.pk])[0]
            terms.append({"member": member, "duration": own.duration_minutes, "price": own.price, "is_from": own.price_is_from})
        rows.append({"service": service, "members": terms})
    return rows


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def book(request):
    """One page, several steps: services → team member → day and time → details."""
    tenant = request.tenant
    source = request.POST if request.method == "POST" else request.GET
    services = _chosen_services(request, source)
    all_services = availability.bookable_services(tenant)
    customer = customer_auth.current(request)
    context = {"services": services, "customer": customer}

    if not tenant.booking_enabled:
        return render(request, "salon/book_closed.html", status=200)
    if not services:
        categories = ServiceCategory.objects.filter(tenant=tenant)
        context.update({
            "all_services": all_services, "categories": categories, "step": "services",
            "bundles": availability.offered_bundles(tenant),
        })
        return render(request, "salon/book.html", context)

    duration, _busy = availability.total_minutes(services)
    context["services_query"] = urlencode([("s", key) for key in availability.keys_of(services)])
    context["duration"] = duration
    context["total"] = sum(s.price for s in services)
    context["from_price"] = any(s.price_is_from for s in services)
    team = list(availability.candidates(tenant, services))
    context["team"] = team
    # With several services, each may have its own team member (they take turns).
    pools = [list(availability.candidates(tenant, [s])) for s in services] if len(services) > 1 else []
    if not team and not (pools and all(pools)):
        context["step"] = "nobody"
        return render(request, "salon/book.html", context)
    members = _members_chosen(source.getlist("m"), pools)
    settings_by_member = pricing.member_settings(services, team)
    for member in team:
        own = pricing.for_member(services, member, settings_by_member[member.pk])
        member.own_duration = availability.total_minutes(own)[0]
        member.own_total = pricing.total(own)
        member.own_terms = (member.own_duration, member.own_total) != (duration, context["total"])

    choice = source.get("e")
    employee = None
    if members is None and choice and choice != "any":
        employee = next((m for m in team if str(m.pk) == choice), None)
    if members is None and (choice is None or (choice != "any" and employee is None)):
        context.update({
            "step": "employee", "base_query": _query(services), "pools": _pool_terms(services, pools),
            "keys": availability.keys_of(services),
        })
        return render(request, "salon/book.html", context)
    context["employee"] = employee
    context["members"] = members
    context["turns_choice"] = list(zip(services, members)) if members is not None else None

    today = timezone.localdate()
    _earliest, last_day = availability.bookable_range(tenant)
    day = _parse_day(source.get("d"), tenant)
    start = _parse_start(source.get("t"), tenant)
    if start is None:
        # Choose a day and time.
        week_start = _parse_day(source.get("from"), tenant) or today
        week_start = min(max(week_start, today), last_day)
        days = availability.days_with_slots(
            tenant, services, week_start, min(7, (last_day - week_start).days + 1), employee, members=members,
        )
        if day is None or not (today <= day <= last_day):
            day = next((d for d, n in days if n), None)
        slots = availability.free_slots(tenant, services, day, employee, members=members) if day else []
        slots = _with_prices(tenant, services, slots, context["total"])
        prev_from = week_start - timedelta(days=7)
        context.update({
            "step": "time",
            "days": days,
            "day": day,
            "slots": slots,
            "waitlist_open": (
                bool(day) and not slots and waitlist.can_wait_for(tenant, day)
                and waitlist.fits_the_day(tenant, services, day)
            ),
            "base_query": _query(services, employee, members=members),
            "prev_from": prev_from if prev_from >= today - timedelta(days=6) and week_start > today else None,
            "next_from": week_start + timedelta(days=7) if week_start + timedelta(days=7) <= last_day else None,
        })
        return render(request, "salon/book.html", context)

    # Details and booking.
    match = next((s for s in availability.free_slots(
        tenant, services, timezone.localtime(start, tenant.zone).date(), employee, members=members,
    ) if s.start == start), None)
    slot_ok = match is not None
    if match is not None:
        # What this time costs with whoever does it, and how long it takes.
        if match.turns:
            priced = []
            for service, member in zip(pricing.adjusted_turns(services, match.members(), start, tenant.zone), match.members()):
                service = copy.copy(service)
                service.member = member
                priced.append(service)
        else:
            priced = pricing.adjusted(services, match.employee, start, tenant.zone)
        context.update({
            "services": priced, "duration": availability.total_minutes(priced)[0], "total": pricing.total(priced),
        })
    context.update({
        "step": "details", "start": start, "query": _query(services, employee, start=start, members=members),
        "providers": social.configured(),
    })
    context["social_next"] = reverse("salon:book") + "?" + context["query"]
    if not slot_ok:
        context["error"] = ERRORS[rules.SLOT_TAKEN]
        context["step_back"] = reverse("salon:book") + "?" + _query(
            services, employee, day=timezone.localtime(start).date(), members=members,
        )
    initial = None
    if customer:
        initial = {"name": customer.name, "email": customer.email, "phone": customer.phone if customer.verified_at else ""}
    points_reward = None
    if customer is not None and loyalty.can_redeem(customer):
        points_reward = salon_tags.price(tenant.loyalty_reward_amount, tenant)
    form = DetailsForm(request.POST if request.method == "POST" else None, initial=initial, points_reward=points_reward)
    status = 200
    if request.method == "POST" and slot_ok:
        if _too_many(request, "book", limit=10):
            form.is_valid()
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            if form.is_bot:
                return redirect("salon:booked_check_email")
            data = form.cleaned_data
            verified = customer is not None and customer.email == data["email"].strip().lower()
            client, client_wide = ratelimit.client_keys(request)
            try:
                made = rules.create_booking(
                    tenant, services, start, employee=employee, members=members,
                    details=rules.CustomerDetails(data["name"], data["email"], data["phone"], data["marketing_ok"]),
                    customer=customer if verified else None, note=data["note"],
                    promo_code=data["promo_code"], voucher_code=data["voucher_code"],
                    package_code=data["package_code"], verified=verified,
                    client=client, client_wide=client_wide, use_points=bool(data.get("use_points")),
                )
            except rules.BookingError as exc:
                field = {"bad_promo": "promo_code", "bad_voucher": "voucher_code", "bad_package": "package_code"}.get(exc.code)
                form.add_error(field, ERRORS[exc.code])
            except NotificationError:
                form.add_error(None, _("We could not send the email. Please try again in a moment."))
            else:
                if made.email_verified_at is None:
                    # The link to the booking goes only to the email address, never to the browser
                    # that typed it in: whoever uses someone else's address learns nothing.
                    return redirect("salon:booked_check_email")
                return redirect("salon:booking", token=made.token)
    context["form"] = form
    return render(request, "salon/book.html", context, status=status)


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def waitlist_join(request):
    """Ask to be told when a time frees up on a fully booked day."""
    tenant = request.tenant
    source = request.POST if request.method == "POST" else request.GET
    services = _chosen_services(request, source)
    day = _parse_day(source.get("d"), tenant)
    team = list(availability.candidates(tenant, services)) if services else []
    choice = source.get("e") or "any"
    employee = next((m for m in team if str(m.pk) == choice), None) if choice != "any" else None
    if (
        not team or day is None or (choice != "any" and employee is None)
        or not waitlist.can_wait_for(tenant, day) or not waitlist.fits_the_day(tenant, services, day)
    ):
        raise Http404
    form = WaitlistForm(request.POST if request.method == "POST" else None)
    status = 200
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        if (
            _too_many(request, "waitlist", limit=10)
            or not ratelimit.allow_wide(request, limit=30, window=3600, scope="waitlist-wide")
            or (email and _too_many_for(f"waitlist-email:{tenant.pk}:{ratelimit.mailbox(email)}", limit=3))
        ):
            form.is_valid()
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            if form.is_bot:
                return redirect("salon:waitlist_sent")
            data = form.cleaned_data
            client, _client_wide = ratelimit.client_keys(request)
            try:
                waitlist.join(
                    tenant, services, day, employee=employee, name=data["name"], email=data["email"],
                    phone=data["phone"], client=client,
                )
            except waitlist.WaitlistError:
                # The same answer as for a new entry: saying more would tell anyone
                # whether an address is on the list.
                return redirect("salon:waitlist_sent")
            except NotificationError:
                form.add_error(None, _("We could not send the email. Please try again in a moment."))
            else:
                # The same answer whether or not the address was on the list already.
                return redirect("salon:waitlist_sent")
    return render(request, "salon/waitlist_join.html", {
        "form": form, "services": services, "employee": employee, "day": day,
        "duration": availability.total_minutes(services)[0],
        "total": sum(s.price for s in services), "from_price": any(s.price_is_from for s in services),
        "query": _query(services, employee, day=day),
    }, status=status)


@require_safe
@tenant_required
def waitlist_sent(request):
    return render(request, "salon/waitlist_sent.html")


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def waitlist_entry(request, token):
    """The link in the emails: confirm the address, or leave the waiting list."""
    entry = WaitlistEntry.objects.filter(tenant=request.tenant, token=token).select_related("employee").first()
    if entry is None:
        return render(request, "salon/waitlist_entry.html", {"gone": True}, status=404)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "confirm":
            waitlist.confirm(entry)
        elif action == "leave":
            entry.delete()
            return render(request, "salon/waitlist_entry.html", {"left": True})
        return redirect("salon:waitlist_entry", token=entry.token)
    return render(request, "salon/waitlist_entry.html", {"entry": entry})


@require_safe
@tenant_required
def booked_check_email(request):
    return render(request, "salon/check_email.html")


def _booking_or_404(request, token) -> Booking:
    return get_object_or_404(
        Booking.objects.select_related("tenant", "customer", "employee").prefetch_related("items"),
        token=token, tenant=request.tenant,
    )


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def confirm(request, token):
    """The link from the email. Opening it shows a button; only pressing it confirms.

    Mail filters open links to check them, so a GET must never confirm anything.
    """
    booking = _booking_or_404(request, token)
    if request.method != "POST":
        if booking.status == Booking.Status.PENDING and booking.starts_at > timezone.now():
            if booking.email_verified_at is not None and booking.payment == Booking.Payment.OPEN:
                return redirect("salon:booking", token=booking.token)
            return render(request, "salon/confirm.html", {"booking": booking})
        outcome = {
            Booking.Status.CANCELLED: "cancelled", Booking.Status.PENDING: "expired",
        }.get(booking.status, "already")
        return render(request, "salon/confirm_result.html", {"booking": booking, "outcome": outcome})
    if _too_many(request, "confirm", limit=30) or _too_many_for(f"confirm:{booking.pk}", limit=10):
        return _slow_down()
    outcome = rules.confirm_booking(booking, news=request.POST.get("news") == "1")
    if outcome == "pay":
        return redirect("salon:booking", token=booking.token)
    booking.refresh_from_db()
    return render(request, "salon/confirm_result.html", {"booking": booking, "outcome": outcome})


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def booking_detail(request, token):
    booking = _booking_or_404(request, token)
    error = None
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "cancel":
                if _too_many(request, "cancel", limit=10):
                    return _slow_down()
                rules.cancel_booking(booking)
                return redirect("salon:booking", token=booking.token)
            if action == "pay" and booking.payment == Booking.Payment.OPEN and booking.status == Booking.Status.PENDING:
                if _too_many(request, "pay", limit=20) or _too_many_for(f"pay:booking:{booking.pk}", limit=5):
                    return _slow_down()
                provider = get_payments()
                if (provider.card_setup if booking.card_guarantee else provider.online) and booking.amount_due > 0:
                    url = rules.start_payment(booking, request.tenant.absolute(reverse("salon:booking", args=[token])))
                    return redirect(url)
            if action == "pay_now" and rules.may_pay_online(booking):
                if _too_many(request, "pay", limit=20) or _too_many_for(f"pay:booking:{booking.pk}", limit=5):
                    return _slow_down()
                url = rules.start_advance_payment(booking, request.tenant.absolute(reverse("salon:booking", args=[token])))
                return redirect(url)
        except rules.BookingError as exc:
            error = ERRORS[exc.code]
        except PaymentProviderError:
            error = _("The payment could not be started. Please try again in a moment.")
        booking.refresh_from_db()
    now = timezone.now()
    context = {
        "booking": booking,
        "may_change": booking.customer_may_change(now),
        "may_move": booking.customer_may_move(now),
        "may_review": booking.status == Booking.Status.COMPLETED and not hasattr(booking, "review"),
        "may_pay_online": rules.may_pay_online(booking, now),
        "error": error,
    }
    return render(request, "salon/booking.html", context)


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def booking_move(request, token):
    booking = _booking_or_404(request, token)
    tenant = request.tenant
    if not booking.customer_may_move():
        return redirect("salon:booking", token=token)
    services = availability.booked_choices(booking)
    if len(services) != booking.items.count():
        return redirect("salon:booking", token=token)
    error = None
    if request.method == "POST":
        start = _parse_start(request.POST.get("t"), tenant)
        keep = request.POST.get("keep_employee") == "1"
        if start is None:
            return HttpResponseBadRequest()
        # Every move tells the salon and the team member; keep that from becoming a flood.
        if _too_many(request, "move", limit=10) or _too_many_for(f"move:{booking.pk}", limit=Booking.MAX_CUSTOMER_MOVES):
            return _slow_down()
        try:
            rules.reschedule_booking(booking, start, employee=booking.employee if keep else None)
            return redirect("salon:booking", token=token)
        except rules.BookingError as exc:
            error = ERRORS[exc.code]
    today = timezone.localdate()
    _earliest, last_day = availability.bookable_range(tenant)
    day = _parse_day(request.GET.get("d"), tenant)
    days = []
    for i in range(DAYS_SHOWN):
        d = today + timedelta(days=i)
        if d > last_day:
            break
        days.append(d)
    if day is None or day not in days:
        day = today
    if booking.split:  # the same team members, each for their services
        members = [item.employee for item in booking.items.all()]
        slots = availability.free_slots(tenant, services, day, exclude_booking=booking, members=members)
    else:
        slots = availability.free_slots(tenant, services, day, booking.employee, exclude_booking=booking)
    return render(request, "salon/move.html", {
        "booking": booking, "days": days, "day": day, "slots": slots, "error": error,
    })


@require_safe
@tenant_required
def booking_ics(request, token):
    booking = _booking_or_404(request, token)
    response = HttpResponse(ics.booking_calendar(booking), content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="booking.ics"'
    return response


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def review(request, token):
    booking = _booking_or_404(request, token)
    if booking.status != Booking.Status.COMPLETED:
        return redirect("salon:booking", token=token)
    existing = Review.objects.filter(booking=booking).first()
    form = ReviewForm(request.POST or None)
    if existing is None and request.method == "POST":
        if _too_many(request, "review", limit=10):
            return _slow_down()
        if form.is_valid():
            from django.db import IntegrityError, transaction

            try:
                with transaction.atomic():
                    existing = Review.objects.create(
                        tenant=booking.tenant, booking=booking, employee=booking.employee,
                        author=booking.customer.public_name, rating=form.cleaned_data["rating"],
                        rating_staff=form.cleaned_data["rating_staff"],
                        rating_ambience=form.cleaned_data["rating_ambience"],
                        would_return=form.cleaned_data["would_return"],
                        comment=form.cleaned_data["comment"].strip(),
                        is_published=not booking.tenant.review_approval,
                    )
            except IntegrityError:
                existing = Review.objects.get(booking=booking)
            else:
                if not existing.is_published:
                    messages.review_to_salon(existing)
            return redirect("salon:review", token=token)
    return render(request, "salon/review.html", {"booking": booking, "review": existing, "form": form})


# --- The customer's own page --------------------------------------------------------------


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def login(request):
    form = LoginForm(request.POST or None)
    sent = False
    status = 200
    if request.method == "POST":
        if _too_many(request, "customer-login", limit=5):
            form.is_valid()
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            per_address = ratelimit.allow_key(
                f"login-email:{request.tenant.pk}:{ratelimit.mailbox(email)}", limit=3, window=3600
            )
            if not form.is_bot and per_address:
                customer_auth.send_link(request.tenant, email)
            sent = True
    return render(request, "salon/login.html", {
        "form": form, "sent": sent, "providers": social.configured(), "next": _safe_next(request, request.GET.get("next")),
    }, status=status)


def _safe_next(request, value) -> str:
    """A page of this salon to go back to after signing in, or ""."""
    value = value or ""
    if value.startswith("/") and url_has_allowed_host_and_scheme(value, allowed_hosts={request.get_host()}):
        return value[:1000]
    return ""


def _social_cookie(request) -> dict | None:
    try:
        saved = json.loads(request.get_signed_cookie(social.STATE_COOKIE, salt="salon.social-state", max_age=social.STATE_AGE))
    except (KeyError, signing.BadSignature, ValueError):
        return None
    if not isinstance(saved, dict) or not all(isinstance(saved.get(k), str) for k in ("p", "s", "u")):
        return None
    return saved


def _social_failed(request, message, status=400):
    response = render(request, "salon/login.html", {
        "form": LoginForm(), "social_error": message, "providers": social.configured(),
    }, status=status)
    response.delete_cookie(social.STATE_COOKIE, path="/me/login/")
    return response


@require_safe
@tenant_required
def social_start(request, provider):
    """Off to Google, Facebook or Apple to sign in."""
    try:
        social.keys(provider)
    except social.SocialError:
        raise Http404 from None
    if _too_many(request, "social", limit=20):
        return _slow_down()
    state = social.new_state()
    back = request.tenant.absolute(reverse("salon:social_back", args=[provider]))
    response = redirect(social.authorize_url(provider, state, back))
    secure = request.is_secure()
    response.set_signed_cookie(
        social.STATE_COOKIE, json.dumps({"p": provider, "s": state, "u": _safe_next(request, request.GET.get("next"))}),
        salt="salon.social-state", max_age=social.STATE_AGE, path="/me/login/", httponly=True, secure=secure,
        # Apple comes back with a form post from its own site: only a SameSite=None cookie comes along.
        samesite="None" if secure else "Lax",
    )
    return response


@csrf_exempt  # the state, bound to this browser by its cookie, does the job of the CSRF token here
@require_http_methods(["GET", "POST"])
@tenant_required
def social_back(request, provider):
    """Back from the provider with a code (Apple: by a form post)."""
    try:
        social.keys(provider)
    except social.SocialError:
        raise Http404 from None
    if request.method != ("POST" if provider == "apple" else "GET"):
        return HttpResponseNotAllowed(["POST" if provider == "apple" else "GET"])
    source = request.POST if provider == "apple" else request.GET
    saved = _social_cookie(request)
    state = source.get("state", "")
    if saved is None or saved["p"] != provider or not hmac.compare_digest(saved["s"].encode(), state.encode()):
        return _social_failed(request, _("The sign-in took too long or was started elsewhere. Please try again."))
    code = source.get("code", "")
    if source.get("error") or not code or len(code) > 2000:
        return _social_failed(request, _("The sign-in was cancelled."), status=200)
    if _too_many(request, "social-back", limit=20):
        return _slow_down()
    back = request.tenant.absolute(reverse("salon:social_back", args=[provider]))
    try:
        found = social.identity(provider, code, saved["s"], back, apple_user=source.get("user", "")[:2000])
    except social.SocialError:
        return _social_failed(request, _("We could not sign you in with %(provider)s. Please use your email address.")
                              % {"provider": social.PROVIDERS[provider]["name"]})
    token = social.done_token(request.tenant, provider, saved["s"], found, saved["u"])
    response = HttpResponseRedirect(reverse("salon:social_done") + "?" + urlencode({"token": token}))
    response.status_code = 303
    return response


@require_safe
@tenant_required
def social_done(request):
    """Signs the customer in to this salon, in the browser that started the sign-in."""
    saved = _social_cookie(request)
    data = social.read_done_token(request.GET.get("token", ""), request.tenant, saved["s"] if saved else "")
    if data is None:
        return _social_failed(request, _("The sign-in took too long or was started elsewhere. Please try again."))
    now = timezone.now()
    customer = Customer.objects.filter(tenant=request.tenant, email=data["e"]).first()
    if customer is None:
        customer = Customer.objects.create(
            tenant=request.tenant, email=data["e"], name=data["n"] or data["e"].split("@")[0], verified_at=now,
        )
    if customer.verified_at is None:
        customer.verified_at = now
    customer.login_at = now
    customer.save(update_fields=["login_at", "verified_at"])
    customer_auth.sign_in(request, customer)
    response = redirect(_safe_next(request, data["u"]) or reverse("salon:me"))
    response.delete_cookie(social.STATE_COOKIE, path="/me/login/")
    return response


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def login_link(request, token):
    """The link from the sign-in email. Opening it shows a button; only pressing it signs in.

    Mail filters open links to check them, which would use up a one-time link.
    """
    if request.method != "POST":
        return render(request, "salon/login_link.html")
    if _too_many(request, "customer-login-link", limit=20):
        return _slow_down()
    customer = customer_auth.use_token(request, token)
    if customer is None:
        return render(request, "salon/login.html", {"form": LoginForm(), "expired": True}, status=400)
    return redirect("salon:me")


@require_POST
@tenant_required
def logout(request):
    customer_auth.sign_out(request)
    return redirect("salon:home")


@require_safe
@tenant_required
def me(request):
    customer = customer_auth.current(request)
    if customer is None:
        return redirect("salon:login")
    now = timezone.now()
    bookings = customer.bookings.prefetch_related("items").select_related("employee").order_by("-starts_at")
    upcoming = [b for b in bookings if b.is_upcoming(now)]
    past = [b for b in bookings if not b.is_upcoming(now)][:50]
    reviewed = set(Review.objects.filter(booking__in=[b.pk for b in past]).values_list("booking_id", flat=True))
    for b in past:
        b.may_review = b.status == Booking.Status.COMPLETED and b.pk not in reviewed
    context = {"customer": customer, "upcoming": upcoming[::-1], "past": past}
    if request.tenant.loyalty_enabled:
        points = loyalty.balance(customer)
        context.update({
            "points": points,
            "points_missing": max(request.tenant.loyalty_reward_points - points, 0),
            "points_history": customer.loyalty_entries.all()[:20],
        })
    return render(request, "salon/me.html", context)


# --- Gift vouchers ------------------------------------------------------------------------


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def voucher_buy(request):
    tenant = request.tenant
    if not tenant.vouchers_enabled:
        raise Http404
    form = VoucherForm(request.POST or None)
    status = 200
    preview = None
    if request.method == "POST" and "preview" in request.POST:
        # Shows the voucher as it will look; nothing is saved, so this does not count as an attempt.
        # The buyer's details are not on the voucher and may still be missing.
        form.is_valid()
        if not form.is_bot and not {"amount", "design", "recipient_name", "message"} & set(form.errors):
            for name in ("buyer_name", "buyer_email"):
                form.errors.pop(name, None)
            data = form.cleaned_data
            preview = Voucher(
                tenant=tenant, amount=data["amount"], recipient_name=data["recipient_name"],
                message=data["message"], design=data["design"],
            )
    elif request.method == "POST":
        if _too_many(request, "voucher", limit=10):
            form.is_valid()
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            if form.is_bot:
                return redirect("salon:home")
            data = form.cleaned_data
            voucher = vouchers.order(
                tenant, amount=data["amount"], buyer_name=data["buyer_name"], buyer_email=data["buyer_email"],
                recipient_name=data["recipient_name"], message=data["message"], design=data["design"],
            )
            return redirect("salon:voucher", token=voucher.token)
    return render(request, "salon/voucher_buy.html", {
        "form": form, "amounts": tenant.voucher_amount_choices, "online": get_payments().online, "preview": preview,
    }, status=status)


@require_safe
@tenant_required
def package_list(request):
    """Special offers: packages of several sessions."""
    offers = list(packages.offered(request.tenant, online=True))
    if not offers:
        raise Http404
    return render(request, "salon/packages.html", {"offers": offers, "online": get_payments().online})


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def package_buy(request, pk):
    package = get_object_or_404(packages.offered(request.tenant, online=True), pk=pk)
    form = PackageBuyForm(request.POST or None)
    status = 200
    if request.method == "POST":
        if _too_many(request, "package", limit=10):
            form.is_valid()
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            if form.is_bot:
                return redirect("salon:home")
            data = form.cleaned_data
            package_pass = packages.order(package, buyer_name=data["buyer_name"], buyer_email=data["buyer_email"])
            return redirect("salon:package_pass", token=package_pass.token)
    return render(request, "salon/package_buy.html", {
        "package": package, "form": form, "online": get_payments().online,
    }, status=status)


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def package_pass(request, token):
    package_pass = get_object_or_404(
        PackagePass.objects.select_related("package__service", "package__option"), token=token, tenant=request.tenant,
    )
    error = None
    if request.method == "POST" and package_pass.status == PackagePass.Status.PENDING and get_payments().online:
        if _too_many(request, "pay", limit=20) or _too_many_for(f"pay:package:{package_pass.pk}", limit=5):
            return _slow_down()
        try:
            url = packages.start_payment(
                package_pass, request.tenant.absolute(reverse("salon:package_pass", args=[token]))
            )
            return redirect(url)
        except packages.OrderExpired:
            error = _("This order has expired or the offer is no longer available. Please order the package again.")
        except PaymentProviderError:
            error = _("The payment could not be started. Please try again in a moment.")
    return render(request, "salon/package_pass.html", {
        "package_pass": package_pass, "online": get_payments().online, "error": error,
    })


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def voucher_detail(request, token):
    voucher = get_object_or_404(Voucher, token=token, tenant=request.tenant)
    error = None
    if request.method == "POST" and voucher.status == Voucher.Status.PENDING and get_payments().online:
        if _too_many(request, "pay", limit=20) or _too_many_for(f"pay:voucher:{voucher.pk}", limit=5):
            return _slow_down()
        try:
            url = vouchers.start_payment(voucher, request.tenant.absolute(reverse("salon:voucher", args=[token])))
            return redirect(url)
        except PaymentProviderError:
            error = _("The payment could not be started. Please try again in a moment.")
    return render(request, "salon/voucher.html", {"voucher": voucher, "online": get_payments().online, "error": error})


@require_http_methods(["GET", "HEAD", "POST"])
@tenant_required
def voucher_check(request):
    form = VoucherCheckForm(request.POST or None)
    result = None
    status = 200
    if request.method == "POST":
        if _too_many(request, "voucher-check", limit=10):
            form.is_valid()
            form.add_error(None, _("Too many attempts. Please try again later."))
            status = 429
        elif form.is_valid():
            try:
                result = rules.find_voucher(request.tenant, form.cleaned_data["code"], timezone.localdate())
            except rules.BookingError:
                form.add_error("code", ERRORS[rules.BAD_VOUCHER])
    return render(request, "salon/voucher_check.html", {"form": form, "result": result}, status=status)
