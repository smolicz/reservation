from django.conf import settings
from django.db import migrations


def give_existing_staff_access(apps, schema_editor):
    """Before tenants existed, every staff user ran the one club. Keep that access on upgrade."""
    if settings.TENANCY_MODE == "multi":
        return
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    Tenant = apps.get_model("tenants", "Tenant")
    Membership = apps.get_model("tenants", "Membership")
    staff = User.objects.filter(is_staff=True, is_superuser=False, is_active=True)
    if not staff.exists():
        return
    tenant = Tenant.objects.order_by("pk").first() or Tenant.objects.create(slug="default", name=settings.SALON_NAME)
    for user in staff:
        Membership.objects.get_or_create(tenant=tenant, user=user, defaults={"role": "manager"})


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0001_initial"),
        ("signups", "0002_session_tenant"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [migrations.RunPython(give_existing_staff_access, migrations.RunPython.noop)]
