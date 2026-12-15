from django.conf import settings

from theming.theme import club_name


def club(request):
    return {"club_name": club_name(), "site_url": settings.SITE_URL}
