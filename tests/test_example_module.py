"""The payment example from docs/modules.md, kept as running code."""
import pytest
from django.urls import reverse

from modules.payments import PaymentProvider
from signups import services
from signups.models import Signup
from tests.factories import make_session

pytestmark = pytest.mark.django_db


class ExampleGateway(PaymentProvider):
    def checkout_url(self, signup, return_url):
        return f"https://pay.example/checkout?ref={signup.token}"


def test_custom_payment_module_gates_confirmation(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_example_module.ExampleGateway"
    s = make_session()
    su, _ = services.request_signup(s, name="A", email="a@example.ch", adults=1, children=1)
    assert client.get(reverse("confirm", args=[su.token])).status_code == 200  # opening the link changes nothing
    r = client.post(reverse("confirm", args=[su.token]))
    assert r.status_code == 302 and r.url.startswith("https://pay.example/checkout")
    su.refresh_from_db()
    assert su.status == Signup.Status.PENDING
    services.confirm_signup(su)  # what the gateway's callback does
    assert s.headcount() == (1, 1)
