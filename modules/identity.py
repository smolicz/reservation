"""How a person proves a sign-up is theirs. Built in: a link sent by email."""
from modules.loader import get_notifier


class IdentityBackend:
    """Base class. Subclass it and name the subclass in IDENTITY_BACKEND."""

    def start(self, signup) -> None:
        """Issue the challenge for a pending sign-up (for example, send a link)."""
        raise NotImplementedError

    def resolve(self, token: str):
        """Return the sign-up this token belongs to, or None."""
        raise NotImplementedError


class EmailLinkIdentity(IdentityBackend):
    def start(self, signup) -> None:
        from signups import messages

        get_notifier().send(signup, messages.build_message(messages.CONFIRM, signup))

    def resolve(self, token: str):
        from signups.models import Signup

        return Signup.objects.select_related("session").filter(token=token).first()
