"""Create a salon (multi-tenant mode) and its first owner."""
import getpass

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from tenants.models import Domain, Membership, Tenant


class Command(BaseCommand):
    help = "Create a salon with an owner account. Example: create_tenant caeles 'Caeles Beauty' --owner anna"

    def add_arguments(self, parser):
        parser.add_argument("slug")
        parser.add_argument("name")
        parser.add_argument("--owner", required=True, help="User name of the owner (created if missing).")
        parser.add_argument("--email", default="")
        parser.add_argument("--domain", default="", help="The salon's own host name, if any.")

    @transaction.atomic
    def handle(self, slug, name, owner, email, domain, **options):
        tenant = Tenant(slug=slug, name=name, email=email)
        try:
            tenant.full_clean()
        except ValidationError as exc:
            raise CommandError(exc.messages) from exc
        tenant.save()
        if domain:
            d = Domain(tenant=tenant, domain=domain, is_primary=True)
            try:
                d.full_clean()
            except ValidationError as exc:
                raise CommandError(exc.messages) from exc
            d.save()
        User = get_user_model()
        user = User.objects.filter(username=owner).first()
        if user is None:
            password = getpass.getpass("Password for the owner: ")
            user = User(username=owner, email=email, is_staff=True)
            try:
                password_validation.validate_password(password, user)
            except ValidationError as exc:
                raise CommandError(exc.messages) from exc
            user.set_password(password)
            user.save()
        elif not user.is_staff:
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        Membership.objects.create(tenant=tenant, user=user, role=Membership.Role.OWNER)
        self.stdout.write(self.style.SUCCESS(f"Created {tenant.name}: {tenant.base_url}/"))
