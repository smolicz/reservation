import io
import os
from datetime import time
from decimal import Decimal
from django.core.files.base import ContentFile
from PIL import Image
from tenants.models import Tenant
from salon.models import GalleryImage, PromoCode, Service, PriceRule
t = Tenant.objects.get(slug=os.environ.get("LIVE_SLUG", "beauty"))
t.tagline = "Kosmetik, Nägel und Massagen"
t.description = "Wir verwöhnen Sie seit 2015 mit Gesichtsbehandlungen, Laser-Haarentfernung und Massagen."
t.category = "Kosmetikstudio"
t.street, t.postal_code, t.city = "Seefeldstrasse 10", "8008", "Zürich"
t.latitude, t.longitude = Decimal("47.358000"), Decimal("8.553000")
t.phone, t.whatsapp = "+41 44 111 22 33", "+41 79 111 22 33"
t.website, t.instagram, t.facebook = "https://www.example.ch/", "https://www.instagram.com/example", "https://www.facebook.com/example"
t.voucher_amounts = "50,75,100"
t.save()
buf = io.BytesIO(); Image.new("RGB", (800, 600), (200, 170, 150)).save(buf, "JPEG")
GalleryImage.objects.create(tenant=t, image=ContentFile(buf.getvalue(), "studio.jpg"), caption="Unser Behandlungsraum")
PromoCode.objects.create(tenant=t, code="WINTER10", description="10 % im Winter", percent_off=10)
brows = Service.objects.get(tenant=t, name="Augenbrauen zupfen"); brows.online_bookable = False; brows.save()
massage = Service.objects.get(tenant=t, name="Rückenmassage")
PriceRule.objects.create(service=massage, weekdays="5", starts=time(9), ends=time(16), percent=20)
print("setup done")
