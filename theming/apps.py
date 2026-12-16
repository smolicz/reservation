from django.apps import AppConfig
from django.db.models.signals import post_delete, post_save
from django.utils.translation import gettext_lazy as _


class ThemingConfig(AppConfig):
    name = "theming"
    verbose_name = _("Website")

    def ready(self):
        from theming.models import PlannedLook
        from theming.plans import forget_plans_once_committed

        # The cached list of plans goes once a plan is saved or removed (Ruling 831).
        post_save.connect(forget_plans_once_committed, sender=PlannedLook, dispatch_uid="plans-saved")
        post_delete.connect(forget_plans_once_committed, sender=PlannedLook, dispatch_uid="plans-removed")
