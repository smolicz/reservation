"""Gift vouchers: a design to choose, a preview before ordering, and the amounts the salon offers."""
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from salon.models import Voucher
from tenants.models import parse_voucher_amounts
from tests.salon_factories import make_salon

pytestmark = pytest.mark.django_db

ORDER = {"amount": "75", "buyer_name": "Mara", "buyer_email": "mara@example.ch", "recipient_name": "Lena"}


def test_the_buyer_chooses_a_design_and_the_voucher_shows_it(client):
    make_salon()
    r = client.post("/vouchers/", {**ORDER, "design": "love"})
    voucher = Voucher.objects.get()
    assert r.status_code == 302 and voucher.design == Voucher.Design.LOVE
    page = client.get(f"/vouchers/{voucher.token}/").content.decode()
    assert 'class="voucher-card voucher-love"' in page and "Lena" in page


def test_without_a_choice_the_voucher_gets_the_gift_design(client):
    make_salon()
    client.post("/vouchers/", ORDER)
    assert Voucher.objects.get().design == Voucher.Design.GIFT


def test_an_unknown_design_is_refused(client):
    make_salon()
    r = client.post("/vouchers/", {**ORDER, "design": "../../x"})
    assert r.status_code == 200 and not Voucher.objects.exists()
    assert r.context["form"].errors["design"]


def test_the_preview_shows_the_voucher_and_saves_nothing(client):
    make_salon()
    r = client.post("/vouchers/", {
        "amount": "120", "design": "winter", "recipient_name": "Lena", "message": "<b>Alles Gute</b>", "preview": "1",
    })
    page = r.content.decode()
    assert r.status_code == 200 and not Voucher.objects.exists()
    assert 'class="voucher-card voucher-winter"' in page and "Lena" in page
    assert "&lt;b&gt;Alles Gute&lt;/b&gt;" in page and "<b>Alles Gute</b>" not in page
    # The buyer's details are not on the voucher, so the preview does not ask for them yet.
    assert not r.context["form"].errors


def test_the_preview_waits_for_a_valid_amount(client):
    make_salon()
    r = client.post("/vouchers/", {"amount": "5", "design": "gift", "preview": "1"})
    assert r.context["preview"] is None and r.context["form"].errors["amount"]


def test_previews_do_not_use_up_the_order_attempts(client):
    make_salon()
    for _ in range(12):
        assert client.post("/vouchers/", {**ORDER, "preview": "1"}).status_code == 200
    assert client.post("/vouchers/", ORDER).status_code == 302


def test_the_message_is_shown_only_once_the_voucher_is_paid(client):
    make_salon()
    client.post("/vouchers/", {**ORDER, "message": "Viel Freude"})
    voucher = Voucher.objects.get()
    assert "Viel Freude" not in client.get(f"/vouchers/{voucher.token}/").content.decode()
    voucher.status, voucher.balance = Voucher.Status.ACTIVE, voucher.amount
    voucher.save()
    assert "Viel Freude" in client.get(f"/vouchers/{voucher.token}/").content.decode()


def test_the_salon_chooses_the_amounts_offered(client):
    tenant, *_ = make_salon()
    tenant.voucher_amounts = "100, 50, 75"
    tenant.full_clean()
    tenant.save()
    page = client.get("/vouchers/").content.decode()
    assert 'value="75"' in page and 'value="150"' not in page
    assert tenant.voucher_amount_choices == [Decimal("50"), Decimal("75"), Decimal("100")]


@pytest.mark.parametrize("value", ["", "5", "50, 2000", "abc", "50.5", "10,20,30,40,50,60,70", "10, 20, -30"])
def test_amounts_outside_the_rules_are_refused(value):
    with pytest.raises(ValidationError):
        parse_voucher_amounts(value)


def test_other_amounts_can_still_be_entered(client):
    make_salon()
    client.post("/vouchers/", {**ORDER, "amount": "333"})
    assert Voucher.objects.get().amount == Decimal("333")
