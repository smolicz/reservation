"""Packages of several sessions: selling them, and using them for bookings."""
from datetime import timedelta

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from modules.loader import get_payments
from salon import messages
from salon.models import PackagePass, PackageUse, Payment


def offered(tenant, online=False):
    """The packages the salon offers (online: only those sold online)."""
    from salon.models import Package

    qs = Package.objects.filter(tenant=tenant, is_active=True, service__is_active=True).select_related("service", "option")
    if online:
        qs = qs.filter(sold_online=True)
    return qs


def valid_until_for(package, now):
    """The last valid day, counted in whole months from today."""
    today = timezone.localtime(now, package.tenant.zone).date()
    return today + timedelta(days=round(30.44 * package.valid_months))


def order(package, *, buyer_name: str, buyer_email: str, now=None) -> PackagePass:
    """A package bought online: waits for its payment."""
    now = now or timezone.now()
    return PackagePass.objects.create(
        tenant=package.tenant, package=package, sessions=package.sessions, remaining=0, price=package.price,
        buyer_name=buyer_name, buyer_email=buyer_email.strip().lower(), valid_until=valid_until_for(package, now),
        sold_online=True,
    )


def sell_at_salon(package, *, buyer_name: str = "", buyer_email: str = "", now=None) -> PackagePass:
    """A package paid at the counter: valid at once."""
    now = now or timezone.now()
    return PackagePass.objects.create(
        tenant=package.tenant, package=package, sessions=package.sessions, remaining=package.sessions,
        price=package.price, buyer_name=buyer_name, buyer_email=buyer_email.strip().lower(),
        valid_until=valid_until_for(package, now), status=PackagePass.Status.ACTIVE, paid_at=now,
    )


ORDER_VALID = timedelta(hours=24)  # an order placed online can be paid for this long


class OrderExpired(Exception):
    """The order is too old, or the offer is withdrawn: it cannot be paid any more."""


def start_payment(package_pass, return_url: str, now=None) -> str:
    """Open a checkout for an order placed online, at what the offer costs today.

    An order fixes nothing: the offer must still be sold online, and the price
    and the number of sessions are those of the offer when the payment starts.
    """
    now = now or timezone.now()
    with transaction.atomic():
        locked = PackagePass.objects.select_for_update().get(pk=package_pass.pk)
        package = offered(locked.tenant, online=True).filter(pk=locked.package_id).first()
        if locked.status != PackagePass.Status.PENDING or package is None or now - locked.created_at > ORDER_VALID:
            raise OrderExpired
        if (locked.price, locked.sessions) != (package.price, package.sessions):
            locked.price, locked.sessions = package.price, package.sessions
            locked.save(update_fields=["price", "sessions"])
        payment = Payment.objects.create(
            tenant=locked.tenant, package_pass=locked, amount=locked.price, currency=locked.tenant.currency,
        )
    package_pass.refresh_from_db()
    return get_payments().start(payment, return_url)


def activate(package_pass, now=None, *, notify: bool = True) -> bool:
    """The package was paid: make it valid and send the code. Returns True when it changed."""
    now = now or timezone.now()
    with transaction.atomic():
        locked = PackagePass.objects.select_for_update().get(pk=package_pass.pk)
        if locked.status != PackagePass.Status.PENDING:
            return False
        locked.status = PackagePass.Status.ACTIVE
        locked.remaining = locked.sessions
        locked.paid_at = now
        # The validity starts with the payment.
        locked.valid_until = valid_until_for(locked.package, now)
        locked.save(update_fields=["status", "remaining", "paid_at", "valid_until"])
    package_pass.refresh_from_db()
    if notify:
        send_code(package_pass)
    return True


def send_code(package_pass) -> None:
    """Email the code to the buyer."""
    if package_pass.buyer_email:
        url = package_pass.tenant.absolute(reverse("salon:package_pass", args=[package_pass.token]))
        messages.send(
            messages.Recipient(package_pass.buyer_email), messages.PACKAGE_ISSUED, package_pass.tenant, quiet=True,
            package_pass=package_pass, url=url,
        )


def normalise_code(code: str) -> str:
    code = (code or "").strip().upper().replace(" ", "")
    if "-" not in code and len(code) == 16:
        code = "-".join(code[i : i + 4] for i in range(0, 16, 4))
    return code


def find(tenant, code: str, day, lock=False) -> PackagePass | None:
    """The package pass with this code, if it can pay for a visit on this day; None if no code was given.

    Raises LookupError when a code was given but cannot be used.
    """
    code = normalise_code(code)
    if not code:
        return None
    qs = PackagePass.objects.filter(tenant=tenant, code=code).select_related("package")
    if lock:
        qs = qs.select_for_update()
    package_pass = qs.first()
    if package_pass is None or not package_pass.usable(day):
        raise LookupError(code)
    return package_pass


def use(package_pass, booking, items) -> list:
    """Let the package pay for the matching services of a booking (one session each, as many as are left).

    Call inside the transaction that holds the pass row lock. Returns the items covered.
    """
    covered = []
    for item in items:
        if len(covered) >= package_pass.remaining:
            break
        if package_pass.package.covers(item.service, item.option):
            covered.append(item)
    if covered:
        for item in covered:
            item.package_pass = package_pass
            item.save(update_fields=["package_pass"])
        package_pass.remaining -= len(covered)
        package_pass.save(update_fields=["remaining"])
        PackageUse.objects.create(package_pass=package_pass, booking=booking, sessions=len(covered))
    return covered


def release(booking, note: str) -> None:
    """Give back the sessions a cancelled booking used (uses are never deleted; a counter-entry is added)."""
    taken = {}
    for entry in booking.package_uses.all():
        taken[entry.package_pass_id] = taken.get(entry.package_pass_id, 0) + entry.sessions
    for pass_id, sessions in taken.items():
        if sessions <= 0:
            continue
        package_pass = PackagePass.objects.select_for_update().get(pk=pass_id)
        package_pass.remaining = min(package_pass.remaining + sessions, package_pass.sessions)
        package_pass.save(update_fields=["remaining"])
        PackageUse.objects.create(package_pass=package_pass, booking=booking, sessions=-sessions, note=note)
