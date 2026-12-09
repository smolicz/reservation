# Writing a module

Four parts of the system can be swapped without touching the core. Each is a
small Python class. You write a subclass, install it next to the application,
and name it in the settings.

| Part | Setting (environment variable) | Built-in default |
|---|---|---|
| Identity: how a person proves a sign-up is theirs | `IDENTITY_BACKEND` | `modules.identity.EmailLinkIdentity` |
| Notifications: how a message reaches a person | `NOTIFIER_BACKEND` | `modules.notifications.EmailNotifier` |
| Payments: what must be paid, and how | `PAYMENT_BACKEND` | `modules.payments.PayOnArrival` (also: `modules.stripe.StripeCheckout`) |
| SMS: text messages to customers | `SMS_BACKEND` | `modules.sms.NoSms` (also: `modules.sms.TwilioSms`) |

Each setting holds the dotted path of a class, for example
`PAYMENT_BACKEND=clubpay.gateway.ClubGateway`. The class is created without
arguments each time it is needed.

## Payments

```python
from modules.payments import PaymentProvider

class PaymentProvider:
    def checkout_url(self, signup, return_url: str) -> str | None: ...
```

`checkout_url` is called when a member opens their confirmation link and the
sign-up is still unconfirmed. Return `None` when nothing has to be paid now;
the sign-up is then confirmed straight away. Return a URL to send the member
to a checkout page instead; the sign-up stays unconfirmed. When your provider
reports that the payment succeeded, call:

```python
from signups import services
services.confirm_signup(signup)
```

It returns `ConfirmOutcome.FULL` or `ConfirmOutcome.CLOSED` if the session
filled up or started in the meantime, in which case you should refund.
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

`Message` has `kind`, `subject` and `body` (plain text). The kinds are
`confirm`, `manage_link`, `session_changed` and `session_cancelled`. Raise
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

## Salon payments

Bookings that must be paid in advance and gift vouchers bought online use two
more methods of the same payment class:

```python
class PaymentProvider:
    online = True                      # this provider takes payments online

    def start(self, payment, return_url: str) -> str: ...
    def parse_webhook(self, request) -> WebhookResult | None: ...
```

`start` receives a `salon.models.Payment` (amount, currency, the booking or
voucher, the tenant). Create a checkout at the provider, store its reference in
`payment.provider_ref` and return the address to send the customer to. Raise
`modules.payments.PaymentProviderError` when the provider cannot be reached.

`parse_webhook` is called for every POST to `/payments/webhook/`. Check the
provider's signature and return `WebhookResult(provider_ref, paid, amount_minor,
currency, account)` only for a genuine, paid event; return `None` for anything
else. `account` is the salon's own account at the provider that received the
payment (`""` for the platform's account), or `None` if the provider has no such
accounts. The booking or voucher is then confirmed, provided the amount, the
currency and the account match.
`modules.stripe.StripeCheckout` is a complete example.

## SMS

```python
from modules.sms import SmsSender

class SmsSender:
    def send(self, phone: str, text: str) -> None: ...
```

Name the class in `SMS_BACKEND`. `phone` is in international form
(`+41791234567`) and already checked against `SMS_COUNTRY_CODES`. Failures
should be logged, not raised: the email has already gone out.
`modules.sms.TwilioSms` is a complete example.
