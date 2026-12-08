"""Find the tenant a request is for."""
from django.conf import settings
from django.db import IntegrityError, transaction

from tenants.models import Domain, Tenant

PLATFORM = object()  # the request is for the platform itself, not for a tenant


def default_tenant() -> Tenant:
    """The only tenant of a single-tenant installation; created on first use."""
    tenant = Tenant.objects.order_by("pk").first()
    if tenant is None:
        try:
            with transaction.atomic():
                tenant = Tenant.objects.create(slug="default", name=settings.SALON_NAME)
        except IntegrityError:
            tenant = Tenant.objects.order_by("pk").first()
    return tenant


def tenant_for_host(host: str):
    """Return a Tenant, PLATFORM, or None when the host belongs to nobody."""
    if settings.TENANCY_MODE != "multi":
        return default_tenant()
    host = host.lower().rstrip(".")
    platform = settings.PLATFORM_DOMAIN
    if host in (platform, f"www.{platform}"):
        return PLATFORM
    suffix = "." + platform
    if host.endswith(suffix):
        slug = host[: -len(suffix)]
        if "." in slug:
            return None
        return Tenant.objects.filter(slug=slug, is_active=True).first()
    domain = Domain.objects.select_related("tenant").filter(domain=host, tenant__is_active=True).first()
    return domain.tenant if domain else None
