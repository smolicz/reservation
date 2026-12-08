from django.conf import settings


def club(request):
    tenant = getattr(request, "tenant", None)
    return {
        "club_name": tenant.name if tenant is not None else settings.PLATFORM_NAME,
        "tenant": tenant,
        "platform_domain": settings.PLATFORM_DOMAIN if settings.TENANCY_MODE == "multi" else "",
    }
