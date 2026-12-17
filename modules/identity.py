"""How a person proves a sign-up is theirs. Built in: a link sent by email."""
from modules.loader import get_notifier


class IdentityBackend:
    """Base class. Subclass it and name the subclass in IDENTITY_BACKEND."""

    # True only when the token in a sign-up's own page address (/m/<token>/) is the very token
    # `resolve` accepts, so that page may offer to confirm (Rulings 4406, 4427).
    manage_link_confirms = False

    def start(self, signup) -> None:
        """Issue the challenge for a pending sign-up (for example, send a link)."""
        raise NotImplementedError

    def resolve(self, token: str):
        """Return the sign-up this token belongs to, or None."""
        raise NotImplementedError


class EmailLinkIdentity(IdentityBackend):
    manage_link_confirms = True  # `resolve` reads Signup.token, the manage address's token

    def start(self, signup) -> None:
        from signups import messages

        get_notifier().send(signup, messages.build_message(messages.CONFIRM, signup))

    def resolve(self, token: str):
        from signups.models import Signup

        return Signup.objects.select_related("session").filter(token=token).first()
