from django.urls import path

from theming import views

urlpatterns = [
    path("favicon.svg", views.favicon_svg, name="favicon_svg"),
    path("favicon.ico", views.favicon_ico, name="favicon_ico"),
    path("brand/logo", views.brand_logo, name="brand_logo"),
]
