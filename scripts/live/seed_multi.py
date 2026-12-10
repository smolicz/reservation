# Test data per salon, with names that show which salon they belong to.
import json
import os
from datetime import timedelta, datetime, time
from decimal import Decimal
from django.utils import timezone
from tenants.models import Tenant
from salon.models import Service, Employee, Booking, Review, Product, Voucher
from salon import booking as rules, till

out = {}
SALONS = (("beauty", "Beautykundin"), ("nails", "Nailkundin"), ("lash", "Lashkundin"))
if os.environ.get("LIVE_SLUG"):  # one-salon deployment: only its salon
    SALONS = ((os.environ["LIVE_SLUG"], "Beautykundin"),)
for slug, tag in SALONS:
    t = Tenant.objects.get(slug=slug)
    zone = t.zone
    today = timezone.localdate()
    def at(day, h, m=0):
        return timezone.make_aware(datetime.combine(day, time(h, m)), zone)
    lea = Employee.objects.get(tenant=t, name="Lea")
    mia = Employee.objects.get(tenant=t, name="Mia")
    svc = {s.name: s for s in Service.objects.filter(tenant=t)}
    tokens = []
    existing = list(Booking.objects.filter(tenant=t, customer__name__startswith=tag, status=Booking.Status.CONFIRMED).order_by("starts_at"))
    if existing:
        tokens = [b.token for b in existing]
    for i, (d, h, s, emp) in enumerate([(0, 9, "Hydrafacial", lea), (1, 10, "Pediküre", mia), (2, 11, "Wimpernlifting", lea)]):
        if existing:
            break
        b = rules.create_booking(t, [svc[s]], at(today + timedelta(days=d), h), employee=emp, by_staff=True,
                                 details=rules.CustomerDetails(f"{tag} {i}", f"{slug}{i}@example.ch"))
        tokens.append(b.token)
    if not Review.objects.filter(tenant=t).exists():
        b = rules.create_booking(t, [svc["Maniküre mit Lack"]], at(today + timedelta(days=30), 10), employee=mia, by_staff=True,
                                 details=rules.CustomerDetails(f"{tag} Review", f"{slug}r@example.ch"))
        past = at(today - timedelta(days=5), 10)
        Booking.objects.filter(pk=b.pk).update(starts_at=past, ends_at=past + timedelta(minutes=45), blocked_until=past + timedelta(minutes=45),
                                               busy_from=past, status=Booking.Status.COMPLETED)
        Review.objects.create(tenant=t, booking_id=b.pk, employee=mia, author=f"{tag} R.", rating=5, rating_staff=5,
                              rating_ambience=5, would_return=True, comment=f"Kommentar von {tag}")
    v = Voucher.objects.filter(tenant=t).first()
    if v is None:
        v = Voucher.objects.create(tenant=t, amount=Decimal("75"), balance=Decimal("75"), status=Voucher.Status.ACTIVE,
                                   recipient_name=f"{tag} Gutschein", valid_until=today + timedelta(days=365))
        till.sell(t, items=[till.Item("Nagelöl", Decimal("18.50"), 1, Product.objects.get(tenant=t, name="Nagelöl"))],
                  method="cash", cash_given=Decimal("20"))
    out[slug] = {"tag": tag, "booking_tokens": tokens, "voucher_code": getattr(v, "code", ""), "voucher_token": getattr(v, "token", "")}
print("JSON" + json.dumps(out))
