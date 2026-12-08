"""Builds a small salon for tests: opening hours, two services, two team members."""
import itertools
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone

from salon.models import Customer, Employee, OpeningHours, Service, ServiceCategory
from tenants.models import Membership, Tenant
from tenants.resolve import default_tenant

_n = itertools.count(1)


def make_tenant(**overrides) -> Tenant:
    n = next(_n)
    values = {"slug": f"salon{n}", "name": f"Salon {n}"}
    values.update(overrides)
    return Tenant.objects.create(**values)


def open_all_week(tenant, opens=time(9, 0), closes=time(18, 0)):
    for weekday in range(7):
        OpeningHours.objects.create(tenant=tenant, weekday=weekday, opens=opens, closes=closes)


def make_salon(tenant=None, **tenant_fields):
    """Returns (tenant, cut, colour, anna, ben). Anna does both services, Ben only cuts."""
    tenant = tenant or default_tenant()
    for key, value in {"min_notice_minutes": 0, "slot_minutes": 30, **tenant_fields}.items():
        setattr(tenant, key, value)
    tenant.save()
    open_all_week(tenant)
    hair = ServiceCategory.objects.create(tenant=tenant, name="Hair")
    cut = Service.objects.create(tenant=tenant, category=hair, name="Haircut", duration_minutes=60, price=Decimal("80"))
    colour = Service.objects.create(
        tenant=tenant, category=hair, name="Colour", duration_minutes=90, buffer_minutes=30,
        price=Decimal("120"), price_is_from=True,
    )
    anna = Employee.objects.create(tenant=tenant, name="Anna", email="anna@salon.example")
    anna.services.set([cut, colour])
    ben = Employee.objects.create(tenant=tenant, name="Ben")
    ben.services.set([cut])
    return tenant, cut, colour, anna, ben


def tomorrow_at(tenant, hour, minute=0) -> datetime:
    """A time three days ahead: far enough for cancellation deadlines, near enough to book."""
    day = timezone.localtime(timezone.now(), tenant.zone).date() + timedelta(days=3)
    return datetime.combine(day, time(hour, minute), tzinfo=tenant.zone)


def day_after_tomorrow(tenant) -> date:
    return timezone.localtime(timezone.now(), tenant.zone).date() + timedelta(days=2)


def make_customer(tenant, **overrides) -> Customer:
    n = next(_n)
    values = {"name": f"Customer {n}", "email": f"c{n}@example.ch"}
    values.update(overrides)
    return Customer.objects.create(tenant=tenant, **values)


def make_member(tenant, role=Membership.Role.OWNER, username=None):
    user = get_user_model().objects.create_user(
        username=username or f"user{next(_n)}", password="a-Long-pass-123", is_staff=True
    )
    Membership.objects.create(tenant=tenant, user=user, role=role)
    return user
