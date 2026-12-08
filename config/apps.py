from django.contrib.admin.apps import AdminConfig


class ReservationAdminConfig(AdminConfig):
    default_site = "tenants.admin_base.ReservationAdminSite"
