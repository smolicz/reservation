"""Online payment through Stripe Checkout (cards, TWINT, Apple Pay, ...).

Set PAYMENT_BACKEND=modules.stripe.StripeCheckout, STRIPE_SECRET_KEY and
STRIPE_WEBHOOK_SECRET, and point a Stripe webhook for the event
``checkout.session.completed`` at https://<your domain>/payments/webhook/.
In multi-tenant mode each salon's Stripe account id (acct_...) goes into its
"payment account" field; payments then go straight to that account.
"""
import hashlib
import hmac
import json
import time
import urllib.parse
import urllib.request

from django.conf import settings

from modules.payments import PaymentProvider, PaymentProviderError, WebhookResult

API = "https://api.stripe.com/v1/checkout/sessions"
TOLERANCE_SECONDS = 300


def _minor(amount) -> int:
    return int((amount * 100).to_integral_value())


class StripeCheckout(PaymentProvider):
    online = True

    def checkout_url(self, signup, return_url: str) -> str | None:
        return None  # club sign-ups stay free of charge

    def start(self, payment, return_url: str) -> str:
        tenant = payment.tenant
        label = (
            f"{tenant.name}: " + (payment.booking.service_names() if payment.booking_id else str(payment.voucher))
        )[:250]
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
        headers = {
            "Authorization": f"Bearer {settings.STRIPE_SECRET_KEY}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Idempotency-Key": f"payment-{payment.pk}",
        }
        if tenant.payment_account:
            headers["Stripe-Account"] = tenant.payment_account
        request = urllib.request.Request(
            API, data=urllib.parse.urlencode(fields).encode(), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:  # noqa: S310  # nosec B310 - fixed https URL
                session = json.load(response)
        except (OSError, ValueError) as exc:
            raise PaymentProviderError(str(exc)) from exc
        payment.provider_ref = session["id"]
        payment.save(update_fields=["provider_ref"])
        url = session.get("url", "")
        if not url.startswith("https://"):
            raise PaymentProviderError("Unexpected checkout address.")
        return url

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
            return WebhookResult(
                provider_ref=str(obj["id"]),
                paid=obj.get("payment_status") == "paid",
                amount_minor=obj.get("amount_total"),
                currency=(obj.get("currency") or "").upper() or None,
                account=str(event.get("account") or ""),  # set for payments to a salon's own account
            )
        except (ValueError, KeyError, TypeError):
            return None
