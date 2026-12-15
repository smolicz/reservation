from django.urls import path

from signups import views

urlpatterns = [
    path("", views.home, name="home"),
    path("s/<str:public_id>/", views.session_detail, name="session_detail"),
    path("s/<str:public_id>/calendar.ics", views.session_calendar, name="session_calendar"),
    path("s/<str:public_id>/sent/", views.signup_sent, name="signup_sent"),
    path("privacy/", views.privacy, name="privacy"),
    path("c/<str:token>/", views.confirm, name="confirm"),
    path("m/<str:token>/", views.manage, name="manage"),
]
