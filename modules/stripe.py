"""Online payment through Stripe Checkout (cards, TWINT, Apple Pay, ...).

Set PAYMENT_BACKEND=modules.stripe.StripeCheckout, STRIPE_SECRET_KEY and
STRIPE_WEBHOOK_SECRET, and point a Stripe webhook for the event
``checkout.session.completed`` at https://<your domain>/payments/webhook/.
In multi-tenant mode each salon's Stripe account id (acct_...) goes into its
"payment account" field; payments then go straight to that account.

Salons that secure bookings with a card use Checkout in setup mode: the card
is saved with a Stripe customer, and a fee for a missed appointment is later
charged to it with an off-session PaymentIntent.
"""
import hashlib
import hmac
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

from modules.payments import PaymentProvider, PaymentProviderError, WebhookResult

BASE = "https://api.stripe.com/v1/"
API = BASE + "checkout/sessions"
TOLERANCE_SECONDS = 300
# Ids from Stripe go into request paths: only ever these shapes.
SETUP_INTENT = re.compile(r"seti_[A-Za-z0-9]{1,200}")


def _minor(amount) -> int:
    return int((amount * 100).to_integral_value())


class CardDeclined(PaymentProviderError):
    """Stripe answered 402: the card was declined, or the bank wants the customer, who is not there."""


def _call(path: str, fields: dict | None, *, account: str = "", key: str = "") -> dict:
    """One request to the Stripe API (POST with fields, GET without)."""
    headers = {"Authorization": f"Bearer {settings.STRIPE_SECRET_KEY}"}
    data = None
    if fields is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = urllib.parse.urlencode(fields).encode()
    if key:
        headers["Idempotency-Key"] = key
    if account:
        headers["Stripe-Account"] = account
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:  # noqa: S310  # nosec B310 - fixed https URL
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 402:  # the card was declined (or needs the customer, who is not there)
            raise CardDeclined() from exc
        raise PaymentProviderError(f"Stripe answered {exc.code}") from exc
    except (OSError, ValueError) as exc:
        raise PaymentProviderError(str(exc)) from exc


def _checkout_address(session) -> str:
    url = session.get("url", "")
    if not url.startswith("https://"):
        raise PaymentProviderError("Unexpected checkout address.")
    return url


class StripeCheckout(PaymentProvider):
    online = True
    card_setup = True

    def checkout_url(self, signup, return_url: str) -> str | None:
        return None  # club sign-ups stay free of charge

    def start(self, payment, return_url: str) -> str:
        tenant = payment.tenant
        label = f"{tenant.name}: {payment.description()}"[:250]
        fields = {
            "mode": "payment",
            "success_url": return_url,
            "cancel_url": return_url,
            "client_reference_id": str(payment.pk),
            # As short as Stripe allows; the time is kept for about as long (salon.booking.CHECKOUT_HOLD).
            "expires_at": str(int(time.time()) + 31 * 60),
            "line_items[0][quantity]": "1",
            "line_items[0][price_data][currency]": payment.currency.lower(),
            "line_items[0][price_data][unit_amount]": str(_minor(payment.amount)),
            "line_items[0][price_data][product_data][name]": label,
        }
        session = _call("checkout/sessions", fields, account=tenant.payment_account, key=f"payment-{payment.pk}")
        payment.provider_ref = session["id"]
        payment.save(update_fields=["provider_ref"])
        return _checkout_address(session)

    def start_card_setup(self, guarantee, return_url: str) -> str:
        tenant = guarantee.tenant
        account = tenant.payment_account
        # A Stripe customer holds the card, so it can be charged later without the customer present.
        # Only a reference to the booking goes to Stripe; the customer types their own card details there.
        customer = _call(
            "customers", {"metadata[booking]": str(guarantee.booking_id)},
            account=account, key=f"card-customer-{guarantee.pk}",
        )
        fields = {
            "mode": "setup",
            "payment_method_types[0]": "card",
            "customer": customer["id"],
            "success_url": return_url,
            "cancel_url": return_url,
            "client_reference_id": f"card-{guarantee.pk}",
            "expires_at": str(int(time.time()) + 31 * 60),
            "setup_intent_data[description]": f"{tenant.name}: {guarantee.booking.service_names()}"[:250],
        }
        session = _call("checkout/sessions", fields, account=account, key=f"card-{guarantee.pk}")
        guarantee.provider_ref, guarantee.customer_ref = session["id"], customer["id"]
        guarantee.save(update_fields=["provider_ref", "customer_ref"])
        return _checkout_address(session)

    def charge_saved_card(self, payment, guarantee) -> bool:
        if not SETUP_INTENT.fullmatch(guarantee.setup_ref or ""):
            return False
        account = payment.tenant.payment_account
        setup = _call(f"setup_intents/{guarantee.setup_ref}", None, account=account)
        method = setup.get("payment_method")
        if isinstance(method, dict):
            method = method.get("id")
        if setup.get("status") != "succeeded" or not method or setup.get("customer") != guarantee.customer_ref:
            return False
        fields = {
            "amount": str(_minor(payment.amount)),
            "currency": payment.currency.lower(),
            "customer": guarantee.customer_ref,
            "payment_method": str(method),
            "off_session": "true",
            "confirm": "true",
            "description": f"{payment.tenant.name}: {payment.description()}"[:250],
        }
        try:
            intent = _call("payment_intents", fields, account=account, key=f"fee-{payment.pk}")
        except CardDeclined:
            return False
        payment.provider_ref = str(intent.get("id", ""))
        payment.save(update_fields=["provider_ref"])
        return (
            intent.get("status") == "succeeded" and intent.get("amount") == _minor(payment.amount)
            and (intent.get("currency") or "").upper() == payment.currency.upper()
        )

    def parse_webhook(self, request) -> WebhookResult | None:
        # One secret per webhook endpoint, comma-separated (the platform's and the connected accounts').
        secrets = [s.strip() for s in settings.STRIPE_WEBHOOK_SECRET.split(",") if s.strip()]
        header = request.headers.get("Stripe-Signature", "")
        if not secrets or not header:
            return None
        parts = {}
        for item in header.split(","):
            key, _, value = item.partition("=")
            parts.setdefault(key.strip(), []).append(value.strip())
        try:
            stamp = int(parts.get("t", ["0"])[0])
        except ValueError:
            return None
        if abs(time.time() - stamp) > TOLERANCE_SECONDS:
            return None
        payload = request.body
        expected = [hmac.new(s.encode(), f"{stamp}.".encode() + payload, hashlib.sha256).hexdigest() for s in secrets]
        if not any(hmac.compare_digest(e, sig) for e in expected for sig in parts.get("v1", [])):
            return None
        try:
            event = json.loads(payload)
            # Card payments complete at once; bank methods report later with async_payment_succeeded.
            if event.get("type") not in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
                return None
            # Test-mode events never count for a live key (and the other way round).
            live_key = settings.STRIPE_SECRET_KEY.startswith(("sk_live_", "rk_live_"))
            if bool(event.get("livemode")) != live_key:
                return None
            obj = event["data"]["object"]
            if obj.get("mode") == "setup":
                setup = obj.get("setup_intent")
                if isinstance(setup, dict):
                    setup = setup.get("id")
                if obj.get("status") != "complete" or not SETUP_INTENT.fullmatch(str(setup or "")):
                    return None
                return WebhookResult(
                    provider_ref=str(obj["id"]), paid=False, setup_ref=str(setup),
                    account=str(event.get("account") or ""),
                )
            return WebhookResult(
                provider_ref=str(obj["id"]),
                paid=obj.get("payment_status") == "paid",
                amount_minor=obj.get("amount_total"),
                currency=(obj.get("currency") or "").upper() or None,
                account=str(event.get("account") or ""),  # set for payments to a salon's own account
            )
        except (ValueError, KeyError, TypeError):
            return None
