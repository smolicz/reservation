"""Pages of the platform itself (multi-tenant mode): the salon directory."""
from django.conf import settings
from django.db.models import Avg, Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

from tenants.models import Tenant
from tenants.resolve import tenant_for_host


@require_safe
def directory(request):
    """Find a salon by name, place or service."""
    if request.tenant is not None:
        raise Http404
    query = request.GET.get("q", "").strip()[:100]
    city = request.GET.get("city", "").strip()[:100]
    tenants = Tenant.objects.filter(is_active=True)
    if query:
        tenants = tenants.filter(
            Q(name__icontains=query) | Q(category__icontains=query) | Q(tagline__icontains=query)
            | Q(service__name__icontains=query, service__is_active=True)
        )
    if city:
        tenants = tenants.filter(Q(city__icontains=city) | Q(postal_code__startswith=city))
    tenants = tenants.annotate(
        avg=Avg("review__rating", filter=Q(review__is_published=True)),
        reviews_count=Count("review", filter=Q(review__is_published=True), distinct=True),
    ).order_by("name").distinct()[:100]
    cities = (
        Tenant.objects.filter(is_active=True).exclude(city="").values_list("city", flat=True).distinct().order_by("city")
    )
    return render(request, "tenants/directory.html", {
        "tenants": tenants, "query": query, "city": city, "cities": list(cities)[:50],
        "platform_name": settings.PLATFORM_NAME,
    })


@require_safe
def tls_check(request):
    """Asked by the web server before it requests a certificate for a host name.

    Answers 200 only for host names that belong to an active tenant (or the
    platform), so nobody can make the server fetch certificates for arbitrary names.
    """
    domain = request.GET.get("domain", "").strip().lower()[:253]
    if not domain or settings.TENANCY_MODE != "multi":
        return HttpResponse(status=404)
    found = tenant_for_host(domain)
    return HttpResponse(status=200 if found is not None else 404)


