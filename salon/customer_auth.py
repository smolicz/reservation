"""Customers sign in with a link sent to their email address; there are no passwords.

A link works once, for 30 minutes, and only for the salon that sent it.
"""
from django.core import signing
from django.urls import reverse
from django.utils import timezone

from salon import messages
from salon.models import Customer

SALT = "salon.customer-login"
MAX_AGE = 30 * 60


def _session_key(tenant) -> str:
    return f"customer:{tenant.pk}"


def _stamp(customer) -> str:
    return customer.login_at.isoformat() if customer.login_at else ""


def make_token(customer) -> str:
    return signing.dumps({"c": customer.pk, "t": customer.tenant_id, "s": _stamp(customer)}, salt=SALT)


def send_link(tenant, email: str) -> None:
    """Send a sign-in link if a customer with this address exists. Says nothing either way."""
    email = email.strip().lower()
    customer = Customer.objects.filter(tenant=tenant, email=email).first() if email else None
    if customer is None:
        return
    url = tenant.absolute(reverse("salon:login_link", args=[make_token(customer)]))
    messages.send(customer, messages.LOGIN_LINK, tenant, quiet=True, customer=customer, url=url)


def use_token(request, token: str) -> Customer | None:
    try:
        data = signing.loads(token, salt=SALT, max_age=MAX_AGE)
    except signing.BadSignature:
        return None
    tenant = request.tenant
    if not isinstance(data, dict) or data.get("t") != tenant.pk:
        return None
    customer = Customer.objects.filter(pk=data.get("c"), tenant=tenant).first()
    if customer is None or data.get("s") != _stamp(customer):
        return None  # already used
    customer.login_at = timezone.now()
    customer.save(update_fields=["login_at"])
    sign_in(request, customer)
    return customer


def sign_in(request, customer) -> None:
    request.session.cycle_key()
    request.session[_session_key(customer.tenant)] = customer.pk


def sign_out(request) -> None:
    request.session.pop(_session_key(request.tenant), None)


def current(request) -> Customer | None:
    tenant = getattr(request, "tenant", None)
    if tenant is None:
        return None
    pk = request.session.get(_session_key(tenant))
    if pk is None:
        return None
    # An anonymised customer has no email address left: browsers signed in to it are signed out.
    return Customer.objects.filter(pk=pk, tenant=tenant).exclude(email="").first()
