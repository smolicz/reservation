from django.urls import path

from theming import views

urlpatterns = [
    path("favicon.svg", views.favicon_svg, name="favicon_svg"),
    path("favicon.ico", views.favicon_ico, name="favicon_ico"),
    path("brand/logo", views.brand_logo, name="brand_logo"),
    path("brand/cover/large.jpg", views.brand_cover, {"size": "large"}, name="brand_cover_large"),
    path("brand/cover/small.jpg", views.brand_cover, {"size": "small"}, name="brand_cover_small"),
]
