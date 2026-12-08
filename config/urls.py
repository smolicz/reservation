from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.static import serve

from salon import payment_views
from salon import views as salon_views
from tenants import views as tenant_views


def root(request):
    """The salon's page on a tenant's host; the salon directory on the platform's host."""
    if request.tenant is None:
        return tenant_views.directory(request)
    return salon_views.home(request)


urlpatterns = [
    path("", root, name="root"),
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("payments/webhook/", payment_views.webhook, name="payment_webhook"),
    path("_internal/tls-check", tenant_views.tls_check, name="tls_check"),
    path("", include("salon.urls")),
    path("", include("signups.urls")),
]

if settings.SERVE_MEDIA:
    # Uploaded pictures are re-encoded JPEG/PNG with random names; see tenants/images.py.
    urlpatterns.append(
        path(f"{settings.MEDIA_URL.strip('/')}/<path:path>", serve, {"document_root": settings.MEDIA_ROOT})
    )
