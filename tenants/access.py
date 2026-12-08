"""Who may do what in a tenant's back office."""
from tenants.models import Membership

OWNER, MANAGER, STAFF = Membership.Role.OWNER, Membership.Role.MANAGER, Membership.Role.STAFF
SUPERUSER = "superuser"
EVERYONE = frozenset({SUPERUSER, OWNER, MANAGER, STAFF})
MANAGERS = frozenset({SUPERUSER, OWNER, MANAGER})
OWNERS = frozenset({SUPERUSER, OWNER})


def role(request) -> str | None:
    """The user's role for request.tenant, or None without access. Cached per request."""
    if hasattr(request, "_tenant_role"):
        return request._tenant_role
    user, tenant = request.user, getattr(request, "tenant", None)
    found = None
    if user.is_authenticated and user.is_active and user.is_staff:
        if user.is_superuser:
            found = SUPERUSER
        elif tenant is not None:
            found = (
                Membership.objects.filter(user=user, tenant=tenant).values_list("role", flat=True).first()
            )
    request._tenant_role = found
    return found


def scoped(queryset, tenant):
    """Limit a queryset of tenant-owned rows to one tenant (empty for no tenant)."""
    path = getattr(queryset.model, "tenant_path", None)
    if path is None:
        return queryset
    if tenant is None:
        return queryset.none()
    return queryset.filter(**{path: tenant})
