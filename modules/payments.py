"""What must be paid, and how. Built in: nothing online, pay on arrival.

Two uses:

* club sign-ups call ``checkout_url(signup, return_url)``;
* salon bookings and gift vouchers call ``start(payment, return_url)`` and
  receive the provider's confirmation through ``parse_webhook(request)``.
"""
from dataclasses import dataclass


class PaymentProviderError(Exception):
    """The provider could not be reached or answered unexpectedly."""


@dataclass(frozen=True)
class WebhookResult:
    provider_ref: str
    paid: bool
    amount_minor: int | None = None  # amount in cents as reported by the provider
    currency: str | None = None
    # The salon's own account at the provider the payment went to ("" for the platform's own
    # account); None when the provider has no such accounts. Must match the salon's payment account.
    account: str | None = None
    # Set when a checkout saved a card instead of taking a payment: what the card is saved under.
    setup_ref: str | None = None


class PaymentProvider:
    """Base class. Subclass it and name the subclass in PAYMENT_BACKEND."""

    #: True when start() can take payments online.
    online = False
    #: True when cards can be saved to secure a booking and charged a fee later.
    card_setup = False

    def checkout_url(self, signup, return_url: str) -> str | None:
        """Where to send the member to pay, or None when nothing is due now.

        A provider that returns a URL must call
        signups.services.confirm_signup(signup) once the payment has succeeded.
        """
        raise NotImplementedError

    def start(self, payment, return_url: str) -> str:
        """Create a checkout for a salon Payment and return the address to send the customer to.

        Store the provider's reference in ``payment.provider_ref`` (and save).
        """
        raise NotImplementedError

    def start_card_setup(self, guarantee, return_url: str) -> str:
        """Create a checkout that saves a card for a booking (charging nothing); return its address.

        Store the provider's references in ``guarantee.provider_ref`` and ``customer_ref`` (and save).
        The provider's callback then reports ``WebhookResult.setup_ref``.
        """
        raise NotImplementedError

    def charge_saved_card(self, payment, guarantee) -> bool:
        """Charge ``payment.amount`` to the card saved by ``guarantee``, without the customer present.

        Return True once charged, False when the card was declined. Store the provider's reference
        in ``payment.provider_ref``. Raise PaymentProviderError when the provider cannot be reached.
        """
        raise NotImplementedError

    def parse_webhook(self, request) -> WebhookResult | None:
        """Check a callback from the provider. Return None unless it is genuine."""
        return None


class PayOnArrival(PaymentProvider):
    def checkout_url(self, signup, return_url: str) -> str | None:
        return None

    def start(self, payment, return_url: str) -> str:
        raise NotImplementedError("Online payment is not set up.")
