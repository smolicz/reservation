from django.http import HttpResponseNotFound
from django.http.request import split_domain_port
from django.utils import timezone, translation

from tenants.resolve import PLATFORM, tenant_for_host


class TenantMiddleware:
    """Sets request.tenant (None on the platform's own host) and its time zone.

    Requests for a host that belongs to no active tenant end here, so nothing
    downstream ever works with an unknown host name.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/_internal/tls-check":
            request.tenant = None  # asked by the web server, under its own host name
            return self.get_response(request)
        host, _port = split_domain_port(request.get_host())
        found = tenant_for_host(host)
        if found is None:
            return HttpResponseNotFound(
                translation.gettext("Unknown address."), content_type="text/plain; charset=utf-8"
            )
        request.tenant = None if found is PLATFORM else found
        if request.tenant is not None:
            timezone.activate(request.tenant.zone)
        try:
            return self.get_response(request)
        finally:
            timezone.deactivate()
