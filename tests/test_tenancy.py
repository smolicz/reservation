"""One installation, many salons: nobody sees or changes another salon's data."""
import io
import re

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.forms import modelform_factory
from django.test import Client, override_settings

from salon import booking as rules
from salon.models import Booking, Employee, Service
from signups.models import Session
from tenants.models import Domain, Membership
from tests.factories import make_session
from tests.salon_factories import make_member, make_salon, make_tenant, tomorrow_at

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("multi"),
]


@pytest.fixture
def multi():
    cache.clear()
    with override_settings(TENANCY_MODE="multi", PLATFORM_DOMAIN="example.test", ALLOWED_HOSTS=["*"], PLATFORM_SCHEME="https"):
        yield


@pytest.fixture
def two():
    a = make_salon(make_tenant(slug="alpha", name="Alpha Hair"))
    b = make_salon(make_tenant(slug="beta", name="Beta Nails"))
    return a, b


def host(slug):
    return Client(HTTP_HOST=f"{slug}.example.test", secure=True)


def test_each_host_shows_its_own_salon(two):
    assert "Alpha Hair" in host("alpha").get("/").content.decode()
    assert "Beta Nails" in host("beta").get("/").content.decode()
    assert host("gamma").get("/").status_code == 404
    assert Client(HTTP_HOST="evil.example.com").get("/").status_code == 404
    assert Client(HTTP_HOST="x.alpha.example.test").get("/").status_code == 404


def test_custom_domain_and_inactive_tenant(two):
    (a, *_), (b, *_) = two
    Domain.objects.create(tenant=a, domain="www.alpha-hair.ch", is_primary=True)
    assert "Alpha Hair" in Client(HTTP_HOST="www.alpha-hair.ch").get("/").content.decode()
    assert a.base_url == "https://www.alpha-hair.ch"
    b.is_active = False
    b.save()
    assert host("beta").get("/").status_code == 404


def test_platform_directory_lists_and_searches(two):
    c = Client(HTTP_HOST="example.test")
    html = c.get("/").content.decode()
    assert "Alpha Hair" in html and "Beta Nails" in html and "https://alpha.example.test/" in html
    html = c.get("/", {"q": "Beta"}).content.decode()
    assert "Beta Nails" in html and "Alpha Hair" not in html
    assert c.get("/book/").status_code == 404  # salon pages need a salon


def test_tokens_only_work_on_their_own_host(two):
    (a, cut_a, *_), (b, *_) = two
    booking = rules.create_booking(a, [cut_a], tomorrow_at(a, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    assert host("alpha").get(f"/b/{booking.token}/").status_code == 200
    assert host("beta").get(f"/b/{booking.token}/").status_code == 404
    assert host("beta").get(f"/b/{booking.token}/confirm/").status_code == 404
    assert host("beta").post(f"/b/{booking.token}/", {"action": "cancel"}).status_code == 404
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING
    session = make_session(tenant=a)
    assert host("alpha").get(f"/s/{session.public_id}/").status_code == 200
    assert host("beta").get(f"/s/{session.public_id}/").status_code == 404


def test_services_of_another_salon_cannot_be_booked(two):
    (a, *_), (b, cut_b, *_) = two
    r = host("alpha").get("/book/", {"s": cut_b.pk, "e": "any"})
    assert "Haircut" not in r.content.decode().split("<h1>")[1] or r.context["services"] == []


def test_email_links_use_the_salon_address_not_the_request_host(two):
    (a, cut_a, *_), _b = two
    Client(HTTP_HOST="alpha.example.test").post("/book/", {
        "s": cut_a.pk, "e": "any", "t": tomorrow_at(a, 10).strftime("%Y-%m-%dT%H:%M"),
        "name": "E", "email": "e@example.ch", "accept": "on",
    })
    assert re.search(r"https://alpha\.example\.test/b/\S+/confirm/", mail.outbox[-1].body)


def test_customer_sign_in_does_not_carry_over(two):
    (a, cut_a, *_), (b, *_) = two
    rules.create_booking(a, [cut_a], tomorrow_at(a, 10), details=rules.CustomerDetails("E", "e@example.ch"), verified=True)
    c = host("alpha")
    c.post("/me/login/", {"email": "e@example.ch"})
    path = re.search(r"https://alpha\.example\.test(/me/login/\S+/)", mail.outbox[-1].body).group(1)
    assert host("beta").post(path).status_code == 400  # a link of one salon is worthless at another
    assert c.post(path).status_code == 302
    c.defaults["HTTP_HOST"] = "beta.example.test"
    assert c.get("/me/").status_code == 302  # not signed in at beta


def test_back_office_is_limited_to_the_users_salon(two):
    (a, *_), (b, cut_b, *_) = two
    owner = make_member(a)
    c = host("alpha")
    c.force_login(owner)
    r = c.get("/admin/salon/service/")
    assert r.status_code == 200
    assert r.context["cl"].result_count == 2
    assert c.get(f"/admin/salon/service/{cut_b.pk}/change/").status_code in (302, 404)
    # The same user at another salon's address has no access at all.
    c.defaults["HTTP_HOST"] = "beta.example.test"
    assert c.get("/admin/").status_code == 302
    assert c.get("/admin/salon/service/").status_code == 302


def test_related_choices_and_posts_stay_inside_the_salon(two):
    (a, cut_a, colour_a, anna, ben), (b, cut_b, *_) = two
    owner = make_member(a)
    c = host("alpha")
    c.force_login(owner)
    r = c.get("/admin/salon/booking/new/")
    form = r.context["form"]
    assert set(form.fields["employee"].queryset) == {anna, ben}
    offered = {key for key, _label in form.fields["services"].choices}
    assert str(cut_a.pk) in offered and str(cut_b.pk) not in offered
    r = c.post("/admin/salon/booking/new/", {
        "name": "X", "services": [cut_b.pk], "employee": anna.pk,
        "day": tomorrow_at(a, 10).date().isoformat(), "start": "10:00",
    })
    assert not Booking.objects.exists()
    r = c.post(f"/admin/salon/employee/{anna.pk}/change/", {
        "name": "Anna", "services": [cut_b.pk], "is_active": "on", "color": "#123456", "position": 0,
        "working_hours-TOTAL_FORMS": 0, "working_hours-INITIAL_FORMS": 0,
        "absences-TOTAL_FORMS": 0, "absences-INITIAL_FORMS": 0,
    })
    assert cut_b not in Employee.objects.get(pk=anna.pk).services.all()


def test_new_rows_belong_to_the_current_salon(two):
    (a, *_), (b, *_) = two
    owner = make_member(a)
    c = host("alpha")
    c.force_login(owner)
    c.post("/admin/salon/service/add/", {
        "name": "Beard trim", "duration_minutes": 20, "buffer_minutes": 0,
        "preparation_minutes": 0, "standby_minutes": 0, "standby_after_minutes": 0, "workers_needed": 1,
        "price": "25", "online_bookable": "on",
        "is_active": "on", "position": 0, "options-TOTAL_FORMS": 0, "options-INITIAL_FORMS": 0,
        "weekdays": list("0123456"), "price_rules-TOTAL_FORMS": 0, "price_rules-INITIAL_FORMS": 0,
        "member_settings-TOTAL_FORMS": 0, "member_settings-INITIAL_FORMS": 0,
    })
    assert Service.objects.get(name="Beard trim").tenant == a


def test_staff_role_sees_bookings_but_not_settings(two):
    (a, *_), _b = two
    staff = make_member(a, role=Membership.Role.STAFF)
    c = host("alpha")
    c.force_login(staff)
    assert c.get("/admin/salon/booking/").status_code == 200
    assert c.get("/admin/salon/booking/calendar/").status_code == 200
    assert c.get("/admin/salon/service/").status_code == 403
    assert c.get("/admin/tenants/membership/").status_code == 403
    assert c.get("/admin/auth/user/").status_code == 403


def test_owner_adds_team_access_without_seeing_other_users(two):
    (a, *_), (b, *_) = two
    owner = make_member(a)
    outsider = make_member(b, username="outsider")
    c = host("alpha")
    c.force_login(owner)
    r = c.get("/admin/tenants/membership/")
    assert "outsider" not in r.content.decode()
    c.post("/admin/tenants/membership/add/", {"username": "lena", "email": "", "password": "Very-long-pass-42", "role": "staff"})
    m = Membership.objects.get(user__username="lena")
    assert m.tenant == a and m.user.is_staff and not m.user.is_superuser
    # Cannot take over the account of somebody from another salon.
    r = c.post("/admin/tenants/membership/add/", {"username": "outsider", "password": "Very-long-pass-42", "role": "owner"})
    assert not Membership.objects.filter(tenant=a, user=outsider).exists()
    # Cannot open another salon's membership.
    other = Membership.objects.get(user=outsider)
    assert c.get(f"/admin/tenants/membership/{other.pk}/change/").status_code in (302, 404)


def test_team_signs_in_only_at_its_own_salon(two):
    (a, *_), (b, *_) = two
    owner = make_member(a)
    form = {"username": owner.username, "password": "a-Long-pass-123", "next": "/admin/"}
    other = host("beta")
    r = other.post("/admin/login/", form)
    assert r.status_code == 200 and "_auth_user_id" not in other.session
    wrong = host("beta").post("/admin/login/", {**form, "password": "wrong-Pass-999"})
    # The same answer as for a wrong password.
    assert r.context["form"].errors == wrong.context["form"].errors
    own = host("alpha")
    assert own.post("/admin/login/", form).status_code == 302 and "_auth_user_id" in own.session


def test_owner_sees_own_access_read_only(two):
    (a, *_), _b = two
    owner = make_member(a)
    own = Membership.objects.get(user=owner)
    c = host("alpha")
    c.force_login(owner)
    r = c.get(f"/admin/tenants/membership/{own.pk}/change/")
    assert r.status_code == 200
    page = r.content.decode()
    assert 'name="role"' not in page and 'name="new_password"' not in page
    r = c.post(f"/admin/tenants/membership/{own.pk}/change/", {"role": "staff"})
    assert r.status_code == 403
    own.refresh_from_db()
    assert own.role == Membership.Role.OWNER


def test_owner_edits_only_own_profile(two):
    (a, *_), (b, *_) = two
    owner = make_member(a)
    c = host("alpha")
    c.force_login(owner)
    assert c.get(f"/admin/tenants/tenant/{a.pk}/change/").status_code == 200
    assert c.get(f"/admin/tenants/tenant/{b.pk}/change/").status_code in (302, 404)
    assert c.get("/admin/tenants/tenant/add/").status_code == 403


def test_platform_admin_is_for_superusers(two):
    superuser = get_user_model().objects.create_superuser("root", "root@example.test", "Very-long-pass-42")
    c = Client(HTTP_HOST="example.test", secure=True)
    c.force_login(superuser)
    assert c.get("/admin/tenants/tenant/").context["cl"].result_count == 2
    owner = make_member(two[0][0])
    c2 = Client(HTTP_HOST="example.test", secure=True)
    c2.force_login(owner)
    assert c2.get("/admin/").status_code == 302


def test_tls_check_only_for_known_hosts(two):
    (a, *_), _b = two
    Domain.objects.create(tenant=a, domain="booking.alpha.ch")
    c = Client(HTTP_HOST="app:8000")
    assert c.get("/_internal/tls-check", {"domain": "booking.alpha.ch"}).status_code == 200
    assert c.get("/_internal/tls-check", {"domain": "alpha.example.test"}).status_code == 200
    assert c.get("/_internal/tls-check", {"domain": "random.example.org"}).status_code == 404


def test_sessions_of_other_salons_hidden_in_admin(two):
    (a, *_), (b, *_) = two
    make_session(tenant=a, title="Alpha workshop")
    make_session(tenant=b, title="Beta workshop")
    owner = make_member(a)
    c = host("alpha")
    c.force_login(owner)
    html = c.get("/admin/signups/session/").content.decode()
    assert "Alpha workshop" in html and "Beta workshop" not in html
    assert Session.objects.count() == 2


def test_a_custom_domain_passes_the_checks(two):
    (a, *_), _ = two
    form_class = modelform_factory(Domain, fields=["domain", "is_primary"])
    own = form_class({"domain": "salon-alpha.ch"}, instance=Domain(tenant=a))
    assert own.is_valid(), own.errors
    platform = form_class({"domain": "beta.example.test"}, instance=Domain(tenant=a))
    assert not platform.is_valid() and "domain" in platform.errors


def test_create_tenant_with_its_own_domain():
    owner = make_member(make_tenant())  # an existing user: the command does not ask for a password
    call_command("create_tenant", "gamma", "Gamma", "--owner", owner.username, "--domain", "booking.salon-gamma.ch", stdout=io.StringIO())
    domain = Domain.objects.get(domain="booking.salon-gamma.ch")
    assert domain.is_primary and domain.tenant.slug == "gamma"
    assert Membership.objects.get(tenant=domain.tenant).user == owner
