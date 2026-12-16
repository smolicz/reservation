"""What must be paid to complete a sign-up. Built in: nothing, pay on arrival."""


class PaymentProvider:
    """Base class. Subclass it and name the subclass in PAYMENT_BACKEND."""

    # True when a sign-up may be confirmed without a payment step, so a freed
    # place goes to the next family on the waiting list by itself. Otherwise the
    # waiting list is a list of names the organisers handle by hand.
    moves_up_waiting_list = False

    def checkout_url(self, signup, return_url: str) -> str | None:
        """Where to send the member to pay, or None when nothing is due now.

        A provider that returns a URL must call
        signups.services.confirm_signup(signup) once the payment has succeeded.
        """
        raise NotImplementedError


class PayOnArrival(PaymentProvider):
    moves_up_waiting_list = True

    def checkout_url(self, signup, return_url: str) -> str | None:
        return None
