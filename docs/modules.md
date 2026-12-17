# Writing a module

Three parts of the system can be swapped without touching the core. Each is a
small Python class. You write a subclass, install it next to the application,
and name it in the settings.

| Part | Setting (environment variable) | Built-in default |
|---|---|---|
| Identity: how a person proves a sign-up is theirs | `IDENTITY_BACKEND` | `modules.identity.EmailLinkIdentity` |
| Notifications: how a message reaches a person | `NOTIFIER_BACKEND` | `modules.notifications.EmailNotifier` |
| Payments: what must be paid to complete a sign-up | `PAYMENT_BACKEND` | `modules.payments.PayOnArrival` |

Each setting holds the dotted path of a class, for example
`PAYMENT_BACKEND=clubpay.gateway.ClubGateway`. The class is created without
arguments each time it is needed.

## Payments

```python
from modules.payments import PaymentProvider

class PaymentProvider:
    def checkout_url(self, signup, return_url: str) -> str | None: ...
```

`checkout_url` is called when a member opens their confirmation link, the
sign-up is unconfirmed or on the waiting list, and the party fits into the
places left. Someone who does not fit is put on the waiting list and pays
nothing. Return `None` when nothing has to be paid now; the sign-up is then
confirmed straight away. Return a URL to send the member to a checkout page
instead; the sign-up stays as it is. When your provider reports that the
payment succeeded, call:

```python
from signups import services
services.confirm_signup(signup)
```

It also confirms a sign-up on the waiting list. It returns
`ConfirmOutcome.FULL` or `ConfirmOutcome.CLOSED` if the session filled up or
started in the meantime, in which case you should refund, and
`ConfirmOutcome.WAITING` if the sign-up was on the waiting list and still does
not fit. A `WAITING` outcome after a payment means the place went to someone
else while the family was paying: refund it like `FULL`. The family stays on
the waiting list, and an organiser can give them a place by hand. The
confirmation page itself calls `confirm_signup(signup, waiting_list=True)`,
which puts a party that does not fit on the waiting list instead of returning
`FULL`. A party bigger than the whole session still gets `FULL`, and the page
then opens the sign-up's own page.

When a place becomes free, the families on the waiting list move up on their
own, in the order they joined, the first one who fits first, and get an email.
That confirms them without a payment step, so it only happens when your class
says so:

```python
class PayOnArrival(PaymentProvider):
    moves_up_waiting_list = True
```

The default is `False`: with an online payment, the waiting list stays a list
of names that the organisers handle by hand, and the pages tell families that
the club will contact them. To give a waiting family a free place, an
organiser can ask them to open their confirmation link again; they are then
sent to your checkout like a new sign-up.
`return_url` is the member's own page for the sign-up; send them back there
after the checkout.

Example (also kept as a running test in `tests/test_example_module.py`):

```python
class ExampleGateway(PaymentProvider):
    def checkout_url(self, signup, return_url):
        return f"https://pay.example/checkout?ref={signup.token}"
```

A real gateway also needs a callback URL for the provider. Put it in your own
Django app with its own `urls.py`, and add that app to the project.

## Notifications

```python
from modules.notifications import Notifier, Message, NotificationError

class Notifier:
    def send(self, signup, message: Message) -> None: ...
```

`Message` has `kind`, `subject`, `body` (plain text), `html`, an HTML
version of the body in the club's colours (an empty string when there is
none), and `reply_to`, the club's **Email for questions** from the Appearance
page (an empty string when none is set). `html` and `reply_to` come last and
have defaults, so `Message(kind, subject, body)` still works, and a notifier
that only sends text can ignore them; the built-in email notifier sends both
parts and puts `reply_to` in the `Reply-To` header. The kinds are
`confirm`, `manage_link`, `session_changed`, `session_cancelled`, `moved_up` (a place became free and
the family on the waiting list has it) and `reminder` (the day before the deadline for deregistering). Raise
`NotificationError` when the message cannot be handed over; the member or the
organiser is then told that sending failed. A sign-up entered by an organiser
may have no email address, so skip sign-ups you cannot reach.

Example, sending text messages through an imaginary SMS service:

```python
class SmsNotifier(Notifier):
    def send(self, signup, message):
        if not signup.email:      # use whatever field holds the contact detail
            return
        try:
            sms_service.send(to=signup.email, text=message.body)
        except sms_service.Error as exc:
            raise NotificationError(str(exc)) from exc
```

## Identity

```python
from modules.identity import IdentityBackend

class IdentityBackend:
    def start(self, signup) -> None: ...
    def resolve(self, token: str): ...
```

`start` is called for a new, unconfirmed sign-up and must issue the challenge;
the built-in backend sends an email containing the confirmation link.
`resolve` receives the token from a confirmation link and returns the sign-up
it belongs to, or `None`.

`manage_link_confirms` is a class attribute, `False` unless your class says
otherwise. It tells whether the token in a sign-up's own page address
(`/m/<token>/`) is the very token `resolve` accepts. The built-in
`EmailLinkIdentity` sets it to `True`: both addresses carry the sign-up's token
and reach only the same mailbox, so the page of a sign-up not yet confirmed
offers a button that confirms it (a form, never a link), while the session
takes sign-ups and no payment module asks for a checkout. Subclasses inherit
it: a subclass that overrides `resolve` to accept another token must set it
back to `False`. A backend without the attribute counts as `False`; its page
then asks the family to use the challenge that `start` issued.

Example, a backend that confirms members who are on a known list without
sending anything:

```python
from signups import services
from modules.identity import EmailLinkIdentity

class TrustedMembers(EmailLinkIdentity):
    def start(self, signup):
        if signup.email in KNOWN_MEMBER_EMAILS:
            services.confirm_signup(signup)
        else:
            super().start(signup)
```

A profiles module would follow the same pattern: resolve the logged-in member
in `start` and confirm directly.

## What a module may rely on

- `signups.models.Session` and `signups.models.Signup`, and their fields.
- The functions in `signups.services`. Change a sign-up's status only through
  them, never by writing the field directly, so that the capacity and
  late-cancellation rules keep holding.
- `signups.links.signup_urls(signup)` for the absolute confirm and manage links.
