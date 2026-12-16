from django.urls import path, re_path

from theming import views

urlpatterns = [
    path("favicon.svg", views.favicon_svg, name="favicon_svg"),
    path("favicon.ico", views.favicon_ico, name="favicon_ico"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
    # Older iOS asks for the precomposed name without a link.
    path("apple-touch-icon.png", views.app_icon, {"name": "apple"}, name="apple_touch_icon"),
    path("apple-touch-icon-precomposed.png", views.app_icon, {"name": "apple"}),
    re_path(r"^icons/(?P<name>icon-192|icon-512|maskable-512)\.png$", views.app_icon, name="app_icon"),
    path("brand/logo", views.brand_logo, name="brand_logo"),
    path("brand/cover/large.jpg", views.brand_cover, {"size": "large"}, name="brand_cover_large"),
    path("brand/cover/small.jpg", views.brand_cover, {"size": "small"}, name="brand_cover_small"),
]
