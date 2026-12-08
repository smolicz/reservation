"""Fill an empty salon with example services, team and opening hours, to try things out."""
from datetime import time
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from salon.models import Employee, OpeningHours, Service, ServiceCategory
from tenants.models import Tenant
from tenants.resolve import default_tenant

CATALOGUE = {
    "Gesichtsbehandlungen": [("Klassische Gesichtsbehandlung", 60, "120"), ("Hydrafacial", 75, "180"), ("Augenbrauen zupfen", 15, "25")],
    "Haarentfernung": [("Oberlippe", 10, "20"), ("Beine komplett", 45, "85"), ("Achseln", 15, "30")],
    "Hände & Füsse": [("Maniküre mit Lack", 45, "65"), ("Pediküre", 60, "80"), ("Gel-Nägel Neumodellage", 90, "120")],
    "Massagen": [("Rückenmassage", 30, "70"), ("Ganzkörpermassage", 60, "130"), ("Aromaölmassage", 90, "180")],
    "Wimpern": [("Wimpernlifting", 60, "95"), ("Wimpern färben", 20, "30")],
}


class Command(BaseCommand):
    help = "Add example services, team and opening hours to a salon without services."

    def add_arguments(self, parser):
        parser.add_argument("--slug", help="Salon to fill (multi-tenant mode). Default: the only salon.")

    @transaction.atomic
    def handle(self, slug=None, **options):
        tenant = Tenant.objects.get(slug=slug) if slug else default_tenant()
        if Service.objects.filter(tenant=tenant).exists():
            raise CommandError("This salon already has services.")
        for weekday in range(5):
            OpeningHours.objects.create(tenant=tenant, weekday=weekday, opens=time(9), closes=time(18, 30))
        OpeningHours.objects.create(tenant=tenant, weekday=5, opens=time(9), closes=time(16))
        team = [
            Employee.objects.create(tenant=tenant, name="Lea", title="Kosmetikerin EFZ", position=1),
            Employee.objects.create(tenant=tenant, name="Mia", title="Nageldesignerin", position=2),
            Employee.objects.create(tenant=tenant, name="Noah", title="Masseur", position=3),
        ]
        for position, (category_name, services) in enumerate(CATALOGUE.items()):
            category = ServiceCategory.objects.create(tenant=tenant, name=category_name, position=position)
            for i, (name, minutes, price) in enumerate(services):
                service = Service.objects.create(
                    tenant=tenant, category=category, name=name, duration_minutes=minutes,
                    price=Decimal(price), price_is_from=minutes >= 90, position=i,
                )
                if category_name == "Massagen":
                    team[2].services.add(service)
                elif category_name == "Hände & Füsse":
                    team[1].services.add(service)
                else:
                    team[0].services.add(service)
                    team[1].services.add(service)
        self.stdout.write(self.style.SUCCESS(f"Filled {tenant.name}."))
