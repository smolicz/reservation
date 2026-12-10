"""Fill an empty salon with example services, team, opening hours and offers, to try things out."""
from datetime import time
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from salon.models import (
    Bundle, BundleOption, BundlePart, Employee, OpeningHours, Package, Product, Resource, Service, ServiceCategory,
    ServiceOption,
)
from tenants.models import Tenant
from tenants.resolve import default_tenant

CATALOGUE = {
    "Gesichtsbehandlungen": [("Klassische Gesichtsbehandlung", 60, "120"), ("Hydrafacial", 75, "180"), ("Augenbrauen zupfen", 15, "25")],
    "Haarentfernung": [("Oberlippe", 10, "20"), ("Beine komplett", 45, "85"), ("Achseln", 15, "30")],
    "Dauerhafte Haarentfernung mit Diodenlaser": [("Laser Achseln", 20, "100"), ("Laser Beine komplett", 60, "450")],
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
        # One laser: two people can never be booked on it at the same time.
        laser = Resource.objects.create(tenant=tenant, name="Diodenlaser", kind=Resource.Kind.EQUIPMENT)
        for position, (category_name, services) in enumerate(CATALOGUE.items()):
            category = ServiceCategory.objects.create(tenant=tenant, name=category_name, position=position)
            for i, (name, minutes, price) in enumerate(services):
                service = Service.objects.create(
                    tenant=tenant, category=category, name=name, duration_minutes=minutes,
                    price=Decimal(price), price_is_from=minutes >= 90, position=i,
                )
                if category_name.startswith("Dauerhafte"):
                    service.resources.add(laser)
                if category_name == "Massagen":
                    team[2].services.add(service)
                elif category_name == "Hände & Füsse":
                    team[1].services.add(service)
                else:
                    team[0].services.add(service)
                    team[1].services.add(service)
        facial = Service.objects.get(tenant=tenant, name="Klassische Gesichtsbehandlung")
        ServiceOption.objects.create(service=facial, name="Reinigung", duration_minutes=60, price=Decimal("120"), position=1)
        ServiceOption.objects.create(
            service=facial, name="mit Gesichtsmassage", duration_minutes=90, price=Decimal("160"), position=2,
        )
        laser_legs = Service.objects.get(tenant=tenant, name="Laser Beine komplett")
        Package.objects.create(
            tenant=tenant, name="6 × Laser Beine komplett", service=laser_legs, sessions=6, price=Decimal("2250"),
            valid_months=18, description="Sechs Sitzungen zum Preis von fünf.",
        )
        # Two services as one offer: one price, booked together.
        hands = ServiceCategory.objects.get(tenant=tenant, name="Hände & Füsse")
        bundle = Bundle.objects.create(
            tenant=tenant, category=hands, name="Hände & Füsse komplett",
            description="Maniküre und Pediküre in einem Termin.",
            texts={"fr": {"name": "Mains et pieds complet"}, "en": {"name": "Hands and feet complete"}},
        )
        pedicure = Service.objects.get(tenant=tenant, name="Pediküre")
        for position, (option_name, first, price) in enumerate(
            [("mit Lack", "Maniküre mit Lack", "130"), ("mit Gel", "Gel-Nägel Neumodellage", "180")], start=1,
        ):
            option = BundleOption.objects.create(bundle=bundle, name=option_name, price=Decimal(price), position=position)
            BundlePart.objects.create(option=option, service=Service.objects.get(tenant=tenant, name=first), position=1)
            BundlePart.objects.create(option=option, service=pedicure, position=2)
        Product.objects.create(tenant=tenant, name="Feuchtigkeitscreme 50 ml", price=Decimal("48"), stock=12)
        Product.objects.create(tenant=tenant, name="Nagelöl", price=Decimal("18.50"), stock=20)
        Product.objects.create(tenant=tenant, name="Lippenpflege", price=Decimal("12"))
        if not tenant.important_info:
            tenant.important_info = "Bitte erscheinen Sie 5 Minuten vor Ihrem Termin. Parkplatz vor dem Haus."
            tenant.texts = {
                "fr": {"important_info": "Merci d'arriver 5 minutes avant votre rendez-vous. Parking devant la maison."},
                "it": {"important_info": "La preghiamo di arrivare 5 minuti prima dell'appuntamento. Parcheggio davanti alla casa."},
                "en": {"important_info": "Please arrive 5 minutes before your appointment. Parking in front of the house."},
            }
            tenant.save(update_fields=["important_info", "texts"])
        tenant.loyalty_enabled = True
        tenant.save(update_fields=["loyalty_enabled"])
        self.stdout.write(self.style.SUCCESS(f"Filled {tenant.name}."))
