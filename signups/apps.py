from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class SignupsConfig(AppConfig):
    name = "signups"
    # «Programm», the name the print page uses: sessions, sign-ups and categories are
    # the club's programme, and the list of sign-ups keeps «Anmeldungen» (Rulings 800, 826).
    verbose_name = _("Programme")
