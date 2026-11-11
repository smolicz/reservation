"""What must be paid to complete a sign-up. Built in: nothing, pay on arrival."""


class PaymentProvider:
    """Base class. Subclass it and name the subclass in PAYMENT_BACKEND."""

    def checkout_url(self, signup, return_url: str) -> str | None:
        """Where to send the member to pay, or None when nothing is due now.

        A provider that returns a URL must call
        signups.services.confirm_signup(signup) once the payment has succeeded.
        """
        raise NotImplementedError


class PayOnArrival(PaymentProvider):
    def checkout_url(self, signup, return_url: str) -> str | None:
        return None
