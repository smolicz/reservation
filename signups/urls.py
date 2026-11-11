from django.http import Http404
from django.urls import path


def _placeholder(request, token):
    raise Http404


urlpatterns = [
    path("c/<str:token>/", _placeholder, name="confirm"),
    path("m/<str:token>/", _placeholder, name="manage"),
]
